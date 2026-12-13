#!/usr/bin/env python3
"""Offline evaluator, separate from runtime. Counts occurrences rather than sets."""
import argparse, csv, json, re, sys
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from lumera.contracts import FIELDS, Fact, week

def load(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=FIELDS: raise ValueError(f'Schema mismatch: {path}')
        rows=list(reader)
    if any(None in r or any(v is None for v in r.values()) for r in rows): raise ValueError('Malformed row')
    return rows

def value(v):
    try:
        d=Decimal(v)
        return str(d.normalize()) if d.is_finite() else v
    except InvalidOperation: return v

def signature(r):
    # Source location strings differ legitimately between parser and annotator.
    # Evaluate their structural format separately, never claim semantic accuracy.
    return tuple(value(r[k]) if k=='value' else r[k] for k in FIELDS if k!='source_place')

def locator(r):
    source=r['source_file'].lower(); p=r['source_place'];
    if source.endswith(('.csv','.tsv')): return bool(re.match(r'row \d+\b',p))
    if source.endswith('.xlsx'): return bool(re.search(r'![A-Z]+\d+',p))
    if source.endswith(('.jpg','.jpeg','.png','.pdf')): return bool(re.match(r'p\d+\b',p))
    if source.endswith('.txt'): return bool(re.match(r'line \d+; .+ \d{1,2}:\d{2}',p))
    return bool(p)

def evaluate(gold,predicted,aggregates=None):
    g=load(gold); allrows=load(predicted); a=[r for r in allrows if r['fact']!='file']; summaries=[r for r in allrows if r['fact']=='file']
    for r in a: Fact(**r).validate()
    sources=sorted(set(r['source_file'] for r in g+a+summaries)); counts=Counter(r['source_file'] for r in a)
    sc=Counter(r['source_file'] for r in summaries)
    valid_summary=all(sc[s]==1 for s in sources) and all(r['status'] in ('read','refused') and r['value']==str(counts[r['source_file']]) and (r['status']!='refused' or r['value']=='0' and bool(r['source_place'])) for r in summaries)
    G=Counter(map(signature,g)); A=Counter(map(signature,a)); match=sum((G&A).values())
    by_source={}
    for s in sources:
        gs=Counter(map(signature,[r for r in g if r['source_file']==s])); ac=Counter(map(signature,[r for r in a if r['source_file']==s])); by_source[s]={'reference':sum(gs.values()),'predicted':sum(ac.values()),'matched':sum((gs&ac).values())}
    fields=[x for x in FIELDS if x!='source_place']
    def unpack(c): return [dict(zip(fields,x))|{'occurrences':n} for x,n in sorted(c.items())]
    result={'comparison':'exact nine-field occurrence match; numeric representations normalized with Decimal; source_place structural check separate','reference_rows':len(g),'predicted_rows':len(a),'matched_rows':match,'precision':match/len(a) if a else 0,'recall':match/len(g) if g else 0,'file_summaries':len(summaries),'read_files':sum(r['status']=='read' for r in summaries),'refused_files':sum(r['status']=='refused' for r in summaries),'summary_contract_pass':valid_summary,'locator_format_pass':sum(locator(r) for r in a),'by_source':by_source,'missing':unpack(G-A),'unexpected':unpack(A-G)}
    q=[r for r in a if r['fact'].endswith('.packed_quantity')]; eligible=[r for r in q if r['status']=='documented']; groups=defaultdict(Decimal)
    for r in eligible:
        m=re.fullmatch(r'production\.line\.([^.]+)\.sku\.([^.]+)\.order\.[^.]+\.batch\.[^.]+\.packed_quantity',r['fact'])
        if not m or r['unit']!='L': raise ValueError('Unknown packed quantity identity or unit')
        groups[(*week(r['period_start']),m[1].upper(),m[2].upper())]+=Decimal(r['value'])
    result['erp']={'raw_quantity_rows':len(q),'duplicates':sum(r['status']=='duplicate' for r in q),'conflicted':sum(r['status']=='conflicted' for r in q),'eligible_rows':len(eligible),'eligible_posted_litres':str(sum((Decimal(r['value']) for r in eligible),Decimal(0))),'raw_posted_litres':str(sum((Decimal(r['value']) for r in q),Decimal(0))),'weekly_line_sku_groups':len(groups)}
    if aggregates:
        with Path(aggregates).open(newline='',encoding='utf-8-sig') as f: expected={(r['week_start'],r['week_end'],r['line'],r['sku']):Decimal(r['posted_litres']) for r in csv.DictReader(f)}
        result['erp']['weekly_groups_reference']=len(expected); result['erp']['weekly_groups_matched']=sum(groups.get(k)==v for k,v in expected.items()); result['erp']['weekly_groups_exact']=dict(groups)==expected
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('gold');p.add_argument('predicted');p.add_argument('--aggregates');p.add_argument('--json');a=p.parse_args(); r=evaluate(a.gold,a.predicted,a.aggregates); data=json.dumps(r,indent=2,ensure_ascii=False)+'\n'
    if a.json: Path(a.json).write_text(data,encoding='utf-8')
    print(data,end='')
    return 0 if r['summary_contract_pass'] else 1
if __name__=='__main__': raise SystemExit(main())
