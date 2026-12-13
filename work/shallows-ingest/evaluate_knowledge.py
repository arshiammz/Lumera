#!/usr/bin/env python3
"""Supplied-set query regression, separate from runtime inference. No gold in engine."""
import argparse
import csv
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
from statistics import median
from time import perf_counter
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from lumera.store import EvidenceStore
from lumera.query import QueryEngine

def evaluate(db, aggregates):
    z='2026-12-08'; oct1='2026-10-01'; oct31='2026-10-31'; nov1='2026-11-01'; nov30='2026-11-30'
    with EvidenceStore(db) as s:
        q=QueryEngine(s); cases=[]; times=[]
        def check(name,call,decision,value=None,extra=None):
            t=perf_counter(); r=call(); times.append((perf_counter()-t)*1000)
            ok=r['decision']==decision and r['value']==value and (extra is None or extra(r))
            cases.append({'case':name,'expected_decision':decision,'expected_value':value,'passed':bool(ok),'result':r})
        check('invoice_before_issue',lambda:q.bill(oct1,oct31,oct31),'abstain')
        check('invoice_after_issue',lambda:q.bill(oct1,oct31,'2026-11-05'),'supported','56238.89')
        check('invoice_not_payment',lambda:q.bill(oct1,oct31,z,payment=True),'abstain')
        check('estimated_invoice',lambda:q.bill(nov1,nov30,z),'qualified','54956.00',lambda r:any(e['status']=='estimated' for e in r['evidence']))
        check('november_invoice_not_yet_visible',lambda:q.bill(nov1,nov30,nov30),'abstain')
        check('erp_not_yet_visible',lambda:q.packed(nov1,nov30,nov30),'abstain')
        check('erp_total',lambda:q.packed(nov1,nov30,z),'qualified','1521652.0',lambda r:r['logical_records']==107 and r['occurrences']==112)
        k='inventory.glass.cover_target'; p='procurement.halvorsen.can-330-b.unit_price'
        check('glass_before_dispute',lambda:q.fact(k,'2026-10-20','2026-10-20'),'qualified','2')
        check('glass_retrospective_dispute',lambda:q.fact(k,'2026-10-20',z),'abstain')
        check('glass_prospective_instruction',lambda:q.fact(k,z,z),'qualified','none')
        check('price_not_yet_visible',lambda:q.fact(p,'2026-12-01','2026-12-01'),'abstain')
        check('price_pending_update',lambda:q.fact(p,z,z),'qualified','96.4',lambda r:any(e['value']=='106.04' and e['status']=='unapproved_update' for e in r['evidence']))
        check('price_expired',lambda:q.fact(p,'2027-04-01',z),'abstain')
        check('ro_last_known',lambda:q.domain('ro_flow',z,z),'qualified','2.3',lambda r:r['observation_date']=='2026-11-23' and r['stale'])
        check('ro_current_unknown',lambda:q.fact('equipment.ro.permeate_flow.observed',z,z),'abstain')
        check('ro_before_second_observation',lambda:q.domain('ro_flow','2026-11-18','2026-11-18'),'qualified','2.5')
        check('filler_a_scope',lambda:q.fact('equipment.filler.a.speed','2026-11-02','2026-11-02'),'qualified','60')
        check('filler_b_scope',lambda:q.fact('equipment.filler.b.speed','2026-11-02','2026-11-02'),'qualified','60')
        check('bottleneck_dispute',lambda:q.fact('production.line.a.bottleneck_claim','2026-10-05','2026-10-05'),'abstain')
        for topic in ('ro_repaired','blending_capacity','cooling_savings','sunday_heating','quality_delay','line_b_changeover','annual_energy'):
            check(topic,lambda t=topic:q.domain(t,z,z),'abstain')
        weekly=[]
        with open(aggregates,newline='',encoding='utf-8') as file:
            for row in csv.DictReader(file):
                r=q.packed(row['week_start'],row['week_end'],z,line=row['line'],sku=row['sku']); ok=r['value'] is not None and Decimal(r['value'])==Decimal(row['posted_litres'])
                weekly.append({'week_start':row['week_start'],'line':row['line'],'sku':row['sku'],'expected':row['posted_litres'],'actual':r['value'],'passed':ok})
        graph=q.graph(z); early=q.graph('2026-10-20'); checks={'no_future_glass_dispute':not any(r['kind']=='historical_dispute' for r in early['relations']), 'shared_pilot_lineage':any(r['kind']=='shared_lineage' and all(next(e for e in s.visible(z) if e.id==r[x]).fact.fact=='energy.cooling.saving_claim' for x in ('from_id','to_id')) for r in graph['relations']), 'all_evidence_before_cutoff':all(e['known_on']<=c['result']['known_as_of'] for c in cases for e in c['result']['evidence']), 'sqlite_integrity':s.conn.execute('PRAGMA integrity_check').fetchone()[0]=='ok', 'foreign_keys':not s.conn.execute('PRAGMA foreign_key_check').fetchall()}
        return {'scope':'Supplied-set scenario regression; not hidden-set/generalization accuracy','cases_passed':sum(c['passed'] for c in cases),'cases_total':len(cases),'aggregate_passed':sum(x['passed'] for x in weekly),'aggregate_total':len(weekly),'checks':checks,'store':s.stats(),'graph_relations':dict(Counter(r['kind'] for r in graph['relations'])),'median_query_ms':median(times),'max_query_ms':max(times),'cases':cases,'weekly_aggregates':weekly}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('db',type=Path);p.add_argument('--aggregates',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if not a.db.is_file():p.error('DB not found')
    result=evaluate(a.db,a.aggregates);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print({k:v for k,v in result.items() if k not in ('cases','weekly_aggregates')});sys.exit(0 if result['cases_passed']==result['cases_total'] and result['aggregate_passed']==result['aggregate_total'] and all(result['checks'].values()) else 1)
