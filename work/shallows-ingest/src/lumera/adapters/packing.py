"""Header-driven production export, not tied to filename or column positions."""
import csv, io, re
from ..contracts import Emitter, require, Refusal, day, number, key
ALIASES={
 'order':('prod order','production order','order','order id'), 'sku':('material','sku','product code'),
 'desc':('material description','description','product description'), 'line':('line','production line','packing line'),
 'date':('posting date','posted date','posting_date'), 'qty':('qty','quantity','packed quantity','packed litres'),
 'unit':('uom','unit','unit of measure'), 'batch':('plant batch','batch','batch id'), 'actor':('entered by','operator','posted by')}
def norm(s): return re.sub(r'[^a-z0-9]+',' ',s.lower()).strip()
def parse(path,source):
    raw=path.read_text(encoding='utf-8-sig'); require(bool(raw.strip()),'EMPTY_CSV')
    matches=[]
    for delim in (';',',','\t','|'):
        reader=csv.reader(io.StringIO(raw),delimiter=delim,strict=True)
        try: header=next(reader)
        except (StopIteration,csv.Error): continue
        h=[norm(x) for x in header]; mapping={}
        for field,aliases in ALIASES.items():
            ix=[i for i,x in enumerate(h) if x in {norm(a) for a in aliases}]
            if len(ix)==1: mapping[field]=ix[0]
        if set(mapping)==set(ALIASES) and len(h)==len(mapping): matches.append((reader,mapping,len(h)))
    require(len(matches)==1,'UNKNOWN_OR_AMBIGUOUS_PACKING_HEADER')
    reader,m,n=matches[0]; out=Emitter(source); seen={}; identities={}; descriptions={}
    for vals in reader:
        row=reader.line_num
        if not any(vals): continue
        require(len(vals)==n and all(v.strip() for v in vals),'MALFORMED_OR_MISSING_CSV_FIELD: row '+str(row))
        r={k:vals[i].strip() for k,i in m.items()}; d=day(r['date']); q=number(r['qty']); require(q>=0,'NEGATIVE_PACKED_QUANTITY')
        require(r['unit'].lower() in ('l','litre','litres','liter','liters'),'UNSUPPORTED_PACKING_UNIT')
        ident=tuple(key(r[k]) for k in ('line','sku','order','batch')); line,sku,order,batch=ident
        k=f'production.line.{line}.sku.{sku}.order.{order}.batch.{batch}.packed_quantity'
        sig=(ident,d,q,r['actor'],r['desc'],'L'); loc=f"row {row}; Posting date {r['date']}; Qty {r['qty']}"
        st='documented'
        if sig in seen: st='duplicate'; loc+=f'; repeat of row {seen[sig]}'
        elif (order,batch) in identities:
            st='conflicted'
            for old in identities[(order,batch)]:
                if old.status!='duplicate': old.status='conflicted'
        f=out.add(k,q,'L',d,d,st,loc,r['actor']); seen.setdefault(sig,row); identities.setdefault((order,batch),[]).append(f)
        if sku not in descriptions or descriptions[sku].value!=r['desc']:
            prev=descriptions.get(sku); st='conflicted' if prev else 'documented'
            if prev: prev.status='conflicted'
            descriptions[sku]=out.add(f'production.sku.{sku}.description',r['desc'],st=st,loc=f'row {row}; Material / Material description',by=r['actor'])
    require(bool(out.facts),'EMPTY_PACKING_EXPORT'); return out.facts
