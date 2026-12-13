"""Atomic, isolated file processing and reproducible export."""
import csv, logging, os, tempfile, re
from pathlib import Path
from collections import defaultdict
from decimal import Decimal
from .contracts import FIELDS, Fact, Refusal, require
from .adapters import bills, maintenance, packing, prices, chat
from .adapters.ocr import pdf_pages
LOG=logging.getLogger(__name__)
MAX_BYTES=50*1024*1024

def route(path,source):
    require(path.stat().st_size<=MAX_BYTES,'FILE_SIZE_LIMIT')
    with path.open('rb') as f: magic=f.read(8)
    if magic.startswith(b'%PDF-'):
        pages=pdf_pages(path)
        if pages and 'electricity bill' in pages[0].lower():
            require(len(pages)==1,'MULTIPAGE_BILL_UNSUPPORTED'); return bills.parse_text(pages[0],source)
        return maintenance.parse_pages(pages,source)
    if magic.startswith((b'\xff\xd8\xff',b'\x89PNG\r\n\x1a\n',b'II*\x00',b'MM\x00*')): return bills.parse(path,source)
    if magic.startswith(b'PK\x03\x04'):
        require(path.suffix.lower()=='.xlsx','UNSUPPORTED_ZIP_CONTAINER'); return prices.parse(path,source)
    if path.suffix.lower() in ('.csv','.tsv'): return packing.parse(path,source)
    if path.suffix.lower()=='.txt': return chat.parse(path,source)
    raise Refusal('UNSUPPORTED_FORMAT: '+(path.suffix or 'no extension'))

def resolve_basic(facts):
    """Only high-specificity projections; complete temporal resolution belongs to Phase 4."""
    groups=defaultdict(list)
    for f in facts: groups[f.fact].append(f)
    for k,fs in groups.items():
        if k.endswith('.bottleneck_claim'):
            bydate=defaultdict(list)
            for f in fs: bydate[(f.period_start,f.period_end)].append(f)
            for g in bydate.values():
                if len({x.value for x in g})>1:
                    for f in g: f.status='conflicted'
        if k=='inventory.glass.cover_target_history_claim' and any(f.value not in ('none','') for f in groups.get('inventory.glass.cover_target',[])):
            for f in fs: f.status='conflicted'
            for f in groups['inventory.glass.cover_target']:
                if f.value!='none': f.status='conflicted'
        if k=='equipment.hot_water_tank.sunday_heating_claim' and any('no more heating' in f.value for f in fs) and any('according to security' in f.value for f in fs):
            for f in fs: f.status='conflicted'
    # Overlapping exports are common: preserve occurrences but do not double count.
    postings=defaultdict(list)
    for f in facts:
        m=re.fullmatch(r'production\.line\.[^.]+\.sku\.[^.]+\.order\.([^.]+)\.batch\.([^.]+)\.packed_quantity', f.fact)
        if m: postings[m.groups()].append(f)
    for occurrences in postings.values():
        if len({f.source_file for f in occurrences})<2: continue
        signatures={(f.fact,Decimal(f.value),f.unit,f.period_start,f.period_end,f.stated_by) for f in occurrences}
        if len(signatures)!=1 or any(f.status not in {'documented','duplicate'} for f in occurrences):
            for f in occurrences:
                if f.status!='duplicate': f.status='conflicted'
        else:
            first=next((f for f in occurrences if f.status=='documented'),None)
            if first is not None:
                for f in occurrences:
                    if f is not first and f.status=='documented':
                        f.status='duplicate'; f.source_place+='; overlapping export '+first.source_file
    candidates=[f for f in facts if re.fullmatch(r'electricity\.meter\.[^.]+\.bill\.[^.]+\.total_due',f.fact) and f.status=='documented']
    for f in groups.get('electricity.bill.total_due',[]):
        matches=[b for b in candidates if b.period_start==f.period_start and b.period_end==f.period_end and Decimal(b.value)==Decimal(f.value)]
        if len(matches)==1:
            f.fact=matches[0].fact; f.source_place+='; unique matching invoice '+matches[0].source_file
    return facts

def discover(root,output):
    for p in sorted(root.rglob('*'),key=lambda p:p.relative_to(root).as_posix()):
        if p.is_symlink() or any(parent.is_symlink() for parent in p.parents if parent!=root): continue
        if p.is_file() and p.resolve()!=output.resolve(): yield p

def ingest(root,output):
    root=Path(root).resolve(); output=Path(output).resolve(); require(root.is_dir(),'INPUT_NOT_DIRECTORY')
    paths=list(discover(root,output)); facts=[]; summaries=[]
    for p in paths:
        source=p.relative_to(root).as_posix()
        try:
            rows=route(p,source); require(bool(rows),'NO_FACTS'); [r.validate() for r in rows]
            require(all(r.source_file==source for r in rows),'SOURCE_MISMATCH')
        except Exception as e:
            if isinstance(e,Refusal): reason=str(e)
            else: reason='PROCESSING_ERROR: '+type(e).__name__+': '+str(e); LOG.debug('parser exception',exc_info=True)
            reason=' '.join(reason.split())[:500]; LOG.warning('%s refused: %s',source,reason)
            summaries.append(Fact('file','0',status='refused',source_file=source,source_place=reason)); continue
        facts.extend(rows)
        fallback=sum(f.fact=='chat.unparsed_assertion' for f in rows)
        coverage=f'{fallback} verbatim unverified fallback(s); not normalized' if fallback else ''
        summaries.append(Fact('file',str(len(rows)),status='read',source_file=source,source_place=coverage)); LOG.info('%s: %d facts',source,len(rows))
    resolve_basic(facts)
    output.parent.mkdir(parents=True,exist_ok=True)
    tmp=None
    try:
        with tempfile.NamedTemporaryFile('w',encoding='utf-8',newline='',dir=output.parent,delete=False) as f:
            tmp=Path(f.name); w=csv.DictWriter(f,fieldnames=FIELDS,lineterminator='\n'); w.writeheader(); w.writerows(x.row() for x in facts+summaries)
        os.replace(tmp,output)
    finally:
        if tmp is not None and tmp.exists(): tmp.unlink()
    return facts,summaries
