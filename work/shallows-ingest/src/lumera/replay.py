"""Physical, incremental weekly replay. No gold/reference access at runtime.

Only arrival metadata is planned ahead. Chat facts are extracted from a growing
prefix, not from the finished export. Archive objects are lossless and verified.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import csv
import gzip
import json
import logging
import re

from .adapters import chat
from .contracts import day, require, week, Refusal
from .pipeline import route, MAX_BYTES
from .query import QueryEngine
from .resolve import POSTING
from .store import EvidenceStore, BASES, digest, iso

LOG = logging.getLogger(__name__)
CONFLICTS = {'conflict','authority_conflict','historical_dispute','reported_dispute','posting_conflict'}


def hash_bytes(b):
    return sha256(b).hexdigest()


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True)+'\n', encoding='utf-8')


@dataclass(frozen=True)
class Arrival:
    source: str
    path: Path
    on: str
    basis: str
    clock: str = '24:00'
    index: int = 0
    start: int = 0
    end: int = 0
    is_message: bool = False


def chat_arrivals(path, source, entry):
    """Split bytes at event lines; preserve headers, continuation and blank lines."""
    raw = path.read_bytes()
    require(len(raw)<=MAX_BYTES, 'FILE_SIZE_LIMIT')
    starts=[]; offset=0
    for n,line in enumerate(raw.splitlines(keepends=True),1):
        txt=line.decode('utf-8-sig' if n==1 else 'utf-8').rstrip('\r\n')
        if m:=chat.EVENT.match(txt):
            clock=m[2].zfill(5)
            require(re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',clock), 'INVALID_CHAT_CLOCK')
            starts.append((offset,day(m[1]),clock))
        elif txt.strip() and (not starts and not re.match(r'^Chat export:',txt,re.I) or starts and re.match(r'^\d',txt)):
            raise Refusal('UNKNOWN_CHAT_FORMAT')
        offset+=len(line)
    require(bool(starts),'EMPTY_CHAT')
    require([(d,c) for _,d,c in starts]==sorted((d,c) for _,d,c in starts),'CHAT_NOT_CHRONOLOGICAL')
    require(starts[-1][1]<=entry['available_on'],'STATEMENT_AFTER_SNAPSHOT')
    return [Arrival(source,path,d,entry['basis'],clock,i,0 if i==0 else pos,
                    starts[i+1][0] if i+1<len(starts) else len(raw),True)
            for i,(pos,d,clock) in enumerate(starts)]


def plan(root, schedule):
    root=Path(root).resolve()
    require(root.is_dir(),'INPUT_NOT_DIRECTORY')
    require(not any(p.is_symlink() for p in root.rglob('*')),'SYMLINK_IN_INPUT')
    paths={p.relative_to(root).as_posix():p for p in root.rglob('*') if p.is_file()}
    require(paths and set(paths)==set(schedule),'SCHEDULE_MUST_MATCH_INPUT_FILES')
    events=[]
    for source,p in sorted(paths.items()):
        e=schedule[source]
        require(set(e)<={'available_on','basis','per_statement'} and {'available_on','basis'}<=set(e),'INVALID_SCHEDULE_ENTRY')
        iso(e['available_on']); require(e['basis'] in BASES,'INVALID_AVAILABILITY_BASIS')
        require(type(e.get('per_statement',False)) is bool,'INVALID_STATEMENT_MODE')
        if e.get('per_statement'):
            require(p.suffix.lower()=='.txt' and e['basis']=='statement_proxy','INVALID_STATEMENT_MODE')
            events.extend(chat_arrivals(p,source,e))
        else:
            events.append(Arrival(source,p,e['available_on'],e['basis']))
    return sorted(events,key=lambda e:(e.on,e.clock,e.source,e.index))


class Archive:
    """Content-addressed raw evidence; gzip only when smaller, verified on write.
    Index is append-only. Chunks reconstruct the original chat byte-for-byte.
    """
    def __init__(self, path, mode):
        require(mode in {'compact','raw'},'UNKNOWN_ARCHIVE_MODE')
        self.path=path; self.mode=mode; self.objects=path/'objects'; self.objects.mkdir(parents=True)
        self.index=path/'index.jsonl'; self.index.touch()
        self.entries=[]; self.sizes={}
    def get(self,h):
        p=self.objects/h
        if p.exists(): data=p.read_bytes()
        else: data=gzip.decompress((self.objects/(h+'.gz')).read_bytes())
        require(hash_bytes(data)==h,'ARCHIVE_HASH_MISMATCH'); return data
    def add(self,event,raw,version_hash,disposition,fact_count,reason=''):
        h=hash_bytes(raw)
        if h not in self.sizes:
            compressed=gzip.compress(raw,compresslevel=6,mtime=0) if self.mode=='compact' else raw
            use_gzip=self.mode=='compact' and len(compressed)<len(raw)
            p=self.objects/(h+'.gz' if use_gzip else h)
            p.write_bytes(compressed if use_gzip else raw)
            self.sizes[h]=len(raw)
        require(self.get(h)==raw,'ARCHIVE_ROUNDTRIP_FAILURE')
        row={'source':event.source,'date':event.on,'clock':event.clock,'basis':event.basis,
             'kind':'message' if event.is_message else 'file','ordinal':event.index,
             'chunk_sha256':h,'version_sha256':version_hash,'raw_bytes':len(raw),
             'disposition':disposition,'facts':fact_count,'reason':reason}
        with self.index.open('a',encoding='utf-8') as f: f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+'\n')
        self.entries.append(row)
    def sizes_now(self):
        return {'raw_unique_bytes':sum(self.sizes.values()),
                'archive_object_bytes':sum(p.stat().st_size for p in self.objects.iterdir()),
                'archive_index_bytes':self.index.stat().st_size}
    def reconstruct(self,source):
        return b''.join(self.get(x['chunk_sha256']) for x in self.entries if x['source']==source)


def parse_prefix(path, source, prefix, previous):
    """Reparse only arrived prefix to retain conversational context/line numbers."""
    path.write_bytes(prefix)
    try:
        facts=chat.parse(path,source,causal=True)
    except Refusal as e:
        if str(e)=='NO_OPERATIONAL_CHAT_FACTS': facts=[]
        else: raise
    current=[f.row() for f in facts]
    require(current[:len(previous)]==previous,'NON_CAUSAL_CHAT_REWRITE')
    return facts[len(previous):], current


def brief_answer(r):
    return {k:r[k] for k in ('decision','value','unit','message')} | {
        'evidence_ids':[e['id'] for e in r['evidence']],
        **{k:r[k] for k in ('stale','observation_date','ask','logical_records','occurrences','input_assertion_ids') if k in r}}


def memory_snapshot(store, cutoff):
    q=QueryEngine(store); rows=store.visible(cutoff)
    require(len(rows)==store.stats()['assertions'],'FUTURE_ASSERTION_IN_PHYSICAL_STORE')
    graph=q.graph(cutoff)
    queries={
        'october_bill':q.bill('2026-10-01','2026-10-31',cutoff),
        'november_bill':q.bill('2026-11-01','2026-11-30',cutoff),
        'november_packed':q.packed('2026-11-01','2026-11-30',cutoff),
        'glass_policy':q.domain('glass_policy',cutoff,cutoff),
        'glass_october_history':q.domain('glass_policy','2026-10-20',cutoff),
        'ro_last_known':q.domain('ro_flow',cutoff,cutoff),
        'ro_current':q.fact('equipment.ro.permeate_flow.observed',cutoff,cutoff),
        'ro_repaired':q.domain('ro_repaired',cutoff,cutoff),
        'blending_capacity':q.domain('blending_capacity',cutoff,cutoff),
        'cooling_savings':q.domain('cooling_savings',cutoff,cutoff),
        'sunday_heating':q.domain('sunday_heating',cutoff,cutoff),
        'december_can_price':q.fact('procurement.halvorsen.can-330-b.unit_price','2026-12-01',cutoff),
        'annual_energy':q.domain('annual_energy',cutoff,cutoff),
    }
    require(all(e['known_on']<=cutoff for r in queries.values() for e in r['evidence']),'QUERY_LEAKAGE')
    # No destructive TTL. Flag past plans for confirmation (not a proof of failure).
    # Only safety/operational topics with visible evidence become follow-up prompts.
    prompts=[]
    for topic in ('ro_repaired','blending_capacity','cooling_savings','sunday_heating','annual_energy'):
        r=queries[topic]
        if r['decision']=='abstain' and r['evidence']:
            prompts.append({'topic':topic,'reason':r['message'],'ask':r.get('ask','Responsible owner'),'evidence_ids':[e['id'] for e in r['evidence']]})
    ro=queries['ro_last_known']
    if ro.get('stale'):
        prompts.append({'topic':'ro_current','ask':'Maintenance','reason':'Last observation is stale for a current-flow question. Request a fresh measurement.','evidence_ids':[e['id'] for e in ro['evidence']]})
    for e in rows:
        f=e.fact
        if f.fact=='equipment.ro.membrane_delivery_due' and f.period_end and f.period_end<=cutoff:
            prompts.append({'topic':'membrane_delivery','ask':'Maintenance','reason':'Delivery due date reached; confirm receipt, installation and measured flow.','evidence_ids':[e.id]})
    price=queries['december_can_price']
    if any(e['status']=='unapproved_update' for e in price['evidence']):
        prompts.append({'topic':'price_approval','ask':'Finance','reason':'Obtain approved amendment before using the announced price.','evidence_ids':[e['id'] for e in price['evidence']]})
    glass=queries['glass_october_history']
    if glass['decision']=='abstain' and any(e['fact']=='inventory.glass.cover_target_history_claim' for e in glass['evidence']):
        prompts.append({'topic':'glass_policy_history','ask':'Production planner','reason':'Resolve the historical policy dispute; preserve both statements.','evidence_ids':[e['id'] for e in glass['evidence']]})
    # Repeated reports of one action yield one follow-up, with all evidence.
    merged={}
    for item in prompts:
        k=(item['topic'],item['ask'],item['reason'])
        if k not in merged: merged[k]=dict(item)
        else: merged[k]['evidence_ids']=sorted(set(merged[k]['evidence_ids'])|set(item['evidence_ids']))
    prompts=list(merged.values())
    # Materialized audit view of weekly ERP aggregates, not authoritative replacement.
    buckets=set()
    for e in rows:
        m=POSTING.fullmatch(e.fact.fact)
        if m and e.fact.period_start: buckets.add((*week(e.fact.period_start),m[1],m[2]))
    weekly=[{'week_start':a,'week_end':b,'line':line,'sku':sku,**brief_answer(q.packed(a,b,cutoff,line=line,sku=sku))} for a,b,line,sku in sorted(buckets)]
    facts=[{k:v for k,v in e.as_dict().items() if k!='recorded_at'} for e in rows]
    return {'cutoff':cutoff,'facts':facts,'memory_digest':digest(facts),
            'status_counts':dict(Counter(e.fact.status for e in rows)),
            'relations':graph['relations'],'relation_counts':dict(Counter(r['kind'] for r in graph['relations'])),
            'queries':{k:brief_answer(r) for k,r in queries.items()},'followups':prompts,
            'weekly_packed':weekly,'store':store.stats()}


def physical_db_bytes(db):
    return sum(p.stat().st_size for p in (db,Path(str(db)+'-wal'),Path(str(db)+'-shm'),Path(str(db)+'-journal')) if p.exists())


def replay(root, schedule, out, *, mode='compact', scenario='baseline', start=None, end=None):
    tplan=perf_counter(); root=Path(root).resolve(); out=Path(out).resolve()
    require(not out.is_relative_to(root),'OUTPUT_INSIDE_INPUT')
    require(not out.exists() or (out.is_dir() and not any(out.iterdir())),'OUTPUT_NOT_EMPTY')
    events=plan(root,schedule)
    start=start or week(events[0].on)[0]; end=end or week(max(e['available_on'] for e in schedule.values()))[1]
    require(week(iso(start))[0]==start and week(iso(end))[1]==end and start<=events[0].on<=events[-1].on<=end,'INVALID_REPLAY_RANGE')
    out.mkdir(parents=True,exist_ok=True); snapshots=out/'weeks'; snapshots.mkdir()
    archive=Archive(out/'archive',mode); db=out/'memory.sqlite'; prefix=defaultdict(bytes); previous=defaultdict(list)
    rows=[]; cursor=0; d=date.fromisoformat(start); finish=date.fromisoformat(end)
    planning_ms=(perf_counter()-tplan)*1000
    with EvidenceStore(db) as store:
        initial_db_bytes=physical_db_bytes(db)
        while d<=finish:
            t=perf_counter(); ws=d.isoformat(); we=(d+timedelta(days=6)).isoformat()
            before=store.stats()['assertions']; counts=Counter(); new_events=[]
            while cursor<len(events) and events[cursor].on<=we:
                ev=events[cursor]; require(ev.on>=ws,'EVENT_OUT_OF_ORDER'); cursor+=1
                counts['messages' if ev.is_message else 'files']+=1
                reason=''; facts=[]; disposition='read'
                # Scratch is scoped to one arrival, including OCR adapter scratch.
                with TemporaryDirectory(prefix='lumera-replay-') as tmp:
                    p=Path(tmp)/Path(ev.source).name
                    if ev.is_message:
                        with ev.path.open('rb') as f:
                            f.seek(ev.start); raw=f.read(ev.end-ev.start)
                        require(len(raw)==ev.end-ev.start,'SOURCE_CHANGED_DURING_READ')
                        prefix[ev.source]+=raw; version=hash_bytes(prefix[ev.source])
                        # A failure here aborts the experiment, never hides earlier facts.
                        facts,previous[ev.source]=parse_prefix(p,ev.source,prefix[ev.source],previous[ev.source])
                        if not facts: disposition='no_operational_fact'; counts['ignored_messages']+=1
                    else:
                        require(ev.path.stat().st_size<=MAX_BYTES,'FILE_SIZE_LIMIT')
                        raw=ev.path.read_bytes(); version=hash_bytes(raw); p.write_bytes(raw)
                        try:
                            facts=route(p,ev.source); require(bool(facts),'NO_FACTS'); [f.validate() for f in facts]
                            require(all(not f.stated_on or f.stated_on<=ev.on for f in facts),'AVAILABILITY_BEFORE_STATEMENT')
                        except Exception as e:
                            reason=' '.join(str(e).split())[:500] or type(e).__name__; facts=[]; disposition='refused'; counts['refused']+=1
                    if facts or reason:
                        counts['inserted']+=store.add_document(ev.source,version,facts,ev.on,ev.basis,reason=reason)
                    archive.add(ev,raw,version,disposition,len(facts),reason)
                    new_events.append(archive.entries[-1])
            ingest_ms=(perf_counter()-t)*1000
            snap=memory_snapshot(store,we); snap['arrivals']=new_events; snap['week_start']=ws
            require(store.conn.execute('PRAGMA integrity_check').fetchone()[0]=='ok','SQLITE_INTEGRITY')
            require(not store.conn.execute('PRAGMA foreign_key_check').fetchall(),'FOREIGN_KEY_INTEGRITY')
            store.conn.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            sizes=archive.sizes_now(); db_bytes=physical_db_bytes(db)
            snap['archive']=sizes; snap['db_bytes']=db_bytes
            write_json(snapshots/(ws+'.json'),snap)
            packed=snap['queries']['november_packed']; price=snap['queries']['december_can_price']; ro=snap['queries']['ro_last_known']
            row={'week_start':ws,'week_end':we,'scenario':scenario,'archive_mode':mode,
                 'documents_received':counts['files'],'messages_received':counts['messages'],'messages_without_facts':counts['ignored_messages'],
                 'refused_files':counts['refused'],'assertions_added':store.stats()['assertions']-before,'assertions_total':store.stats()['assertions'],
                 'document_versions':store.stats()['documents'],'distinct_fact_keys':len({f['fact'] for f in snap['facts']}),
                 'duplicate_occurrences':snap['status_counts'].get('duplicate',0),'logical_erp_records':packed.get('logical_records',0),
                 'november_packed_litres':packed['value'] or '', 'erp_occurrences':packed.get('occurrences',0),
                 'unresolved_conflict_edges':sum(snap['relation_counts'].get(k,0) for k in CONFLICTS),
                 'pending_update_assertions':snap['status_counts'].get('unapproved_update',0),'followup_count':len(snap['followups']),
                 'ro_last_known_m3h':ro['value'] or '', 'ro_stale':ro.get('stale',False),
                 'december_can_price':price['value'] or '', 'price_decision':price['decision'],
                 'db_bytes':db_bytes,**sizes,'retained_source_bytes':sizes['archive_object_bytes']+sizes['archive_index_bytes'],
                 'cache_bytes':0,'storage_total_bytes':db_bytes+sizes['archive_object_bytes']+sizes['archive_index_bytes'],
                 'memory_digest':snap['memory_digest'],'snapshot':f'weeks/{ws}.json',
                 'ingestion_ms':round(ingest_ms,3),'runtime_ms':round((perf_counter()-t)*1000,3),
                 'generative_model_calls':0,'input_tokens':0,'output_tokens':0,'model_api_cost_usd':0}
            rows.append(row); LOG.info('%s %s: %s assertions, %.2fs',scenario,ws,row['assertions_total'],row['runtime_ms']/1000)
            d+=timedelta(days=7)
        require(cursor==len(events),'UNPROCESSED_EVENTS')
    tverify=perf_counter()
    for source in sorted(schedule):
        require(archive.reconstruct(source)==(root/source).read_bytes(),'FINAL_SOURCE_RECONSTRUCTION_MISMATCH')
    verify_ms=(perf_counter()-tverify)*1000
    with (out/'replay-log.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n'); w.writeheader(); w.writerows(rows)
    meta={'scenario':scenario,'archive_mode':mode,'schedule':schedule,'weeks':len(rows),'arrivals':len(events),
          'initial_db_bytes':initial_db_bytes,'planning_ms':round(planning_ms,3),'final_verification_ms':round(verify_ms,3),
          'source_reconstruction_verified':len(schedule),'runtime_ms':round(sum(r['runtime_ms'] for r in rows),3),
          'final':rows[-1]}
    write_json(out/'run.json',meta); return rows,meta
