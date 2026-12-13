#!/usr/bin/env python3
"""Independent experiment checks for the three supplied-set replay runs."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import gzip
from datetime import date,timedelta
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from lumera.store import EvidenceStore, digest


def validate(runs, original, snapshot_db):
    outputs={}; checks={}; logs={}; final={}
    for name in ('baseline','raw','sensitivity'):
        folder=runs/name
        meta=json.loads((folder/'run.json').read_text()); rows=list(csv.DictReader((folder/'replay-log.csv').open(encoding='utf-8',newline=''))); logs[name]=rows
        idx=[json.loads(line) for line in (folder/'archive/index.jsonl').read_text().splitlines()]
        prefix=defaultdict(bytes)
        for entry in idx:
            h=entry['chunk_sha256']; p=folder/'archive/objects'/h
            b=p.read_bytes() if p.exists() else gzip.decompress(p.with_suffix('.gz').read_bytes())
            assert sha256(b).hexdigest()==h and len(b)==entry['raw_bytes']
            prefix[entry['source']]+=b
            assert sha256(prefix[entry['source']]).hexdigest()==entry['version_sha256']
        checks[name+'_source_and_prefix_hashes']=set(prefix)==set(meta['schedule']) and all(b==(original/s).read_bytes() for s,b in prefix.items())
        checks[name+'_arrival_order']=[(e['date'],e['clock'],e['source'],e['ordinal']) for e in idx]==sorted((e['date'],e['clock'],e['source'],e['ordinal']) for e in idx)
        snapshots=[]; last_count=0; seen=[]
        with EvidenceStore(folder/'memory.sqlite') as s:
            for i,r in enumerate(rows):
                snap=json.loads((folder/r['snapshot']).read_text()); snapshots.append(snap)
                cutoff=r['week_end']; facts=snap['facts']; ids={e['id'] for e in facts}
                actual=[{k:v for k,v in e.as_dict().items() if k!='recorded_at'} for e in s.visible(cutoff)]
                assert actual==facts and digest(facts)==r['memory_digest']==snap['memory_digest']
                assert all(e['known_on']<=cutoff for e in facts)
                assert len(facts)-last_count==int(r['assertions_added']) and len(facts)==int(r['assertions_total']); last_count=len(facts)
                for item in list(snap['queries'].values())+snap['followups']+snap['weekly_packed']:
                    assert set(item['evidence_ids'])<=ids
                    assert set(item.get('input_assertion_ids',[]))<=ids
                assert all({g['from_id'],g['to_id']}<=ids for g in snap['relations'])
                assert all(r['week_start']<=e['date']<=cutoff for e in snap['arrivals'])
                assert len(snap['arrivals'])==int(r['documents_received'])+int(r['messages_received'])
                assert int(r['storage_total_bytes'])==int(r['db_bytes'])+int(r['retained_source_bytes'])+int(r['cache_bytes'])
                if i: assert date.fromisoformat(r['week_start'])==date.fromisoformat(rows[i-1]['week_start'])+timedelta(days=7)
                seen.extend(snap['arrivals'])
            checks[name+'_weekly_cutoffs_and_lineage']=len(seen)==len(idx) and seen==idx and len(rows)==10
            final[name]=Counter(json.dumps(e.fact.row(),sort_keys=True) for e in s.visible(rows[-1]['week_end']))
            checks[name+'_db_integrity']=s.conn.execute('PRAGMA integrity_check').fetchone()[0]=='ok' and not s.conn.execute('PRAGMA foreign_key_check').fetchall()
        checks[name+'_coverage']=sum(int(r['messages_received']) for r in rows)==51 and sum(int(r['documents_received']) for r in rows)==5 and sum(int(r['refused_files']) for r in rows)==0 and len(snapshots[-1]['facts'])==396
        checks[name+'_final_erp']=rows[-1]['logical_erp_records']=='107' and rows[-1]['november_packed_litres']=='1521652.0' and rows[-1]['duplicate_occurrences']=='5'
        outputs[name]={'runtime_ms':meta['runtime_ms'],'planning_ms':meta['planning_ms'],'final_verification_ms':meta['final_verification_ms'],'snapshot_bytes':sum(p.stat().st_size for p in (folder/'weeks').glob('*.json')),'final':rows[-1]}
    with EvidenceStore(snapshot_db) as s:
        original_facts=Counter(json.dumps(e.fact.row(),sort_keys=True) for e in s.visible('2026-12-13'))
    checks['all_final_fact_payloads_match_phase4']=all(f==original_facts for f in final.values())
    checks['compression_identical_weekly_digests']=[r['memory_digest'] for r in logs['baseline']]==[r['memory_digest'] for r in logs['raw']]
    checks['compression_saves_bytes']=int(logs['baseline'][-1]['archive_object_bytes'])<int(logs['raw'][-1]['archive_object_bytes'])
    b,s=logs['baseline'],logs['sensitivity']
    checks['earlier_schedule_changes_visibility']=b[5]['price_decision']=='abstain' and s[5]['december_can_price']=='96.4' and b[8]['november_packed_litres']=='' and s[8]['november_packed_litres']=='1521652.0'
    checks['sensitivity_empty_week_keeps_memory']=s[9]['assertions_added']=='0' and s[9]['memory_digest']==s[8]['memory_digest']
    return {'checks':checks,'passed':sum(bool(v) for v in checks.values()),'total':len(checks),'runs':outputs}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('runs',type=Path); p.add_argument('original_data',type=Path); p.add_argument('--snapshot-db',required=True,type=Path); p.add_argument('--output',required=True,type=Path); a=p.parse_args()
    r=validate(a.runs,a.original_data,a.snapshot_db); a.output.write_text(json.dumps(r,indent=2)+'\n'); print(f"{r['passed']}/{r['total']} replay checks passed"); sys.exit(r['passed']!=r['total'])
