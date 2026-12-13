#!/usr/bin/env python3
"""Audit the frozen Shore reference set; NOT an ingestion adapter or OCR benchmark.

Usage: python work/shore-validate-gold.py /path/to/original-pack.zip
       python work/shore-validate-gold.py /path/to/extracted-original-pack
Standard library only. Dataset-specific assertions are intentional here; never
copy them into Shallows extraction logic.
"""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import argparse
import csv
import hashlib
import io
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

WORK = Path(__file__).resolve().parent
HEADER = 'fact,value,unit,period_start,period_end,status,source_file,source_place,stated_by,stated_on'.split(',')
STATUSES = set('documented actual remote_read estimated reported planned unverified_claim unapproved_update conflicted superseded duplicate derived unknown'.split())

def check(condition, message):
    if not condition:
        raise ValueError(message)

def table(path):
    with path.open(encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)

def parse_date(text):
    return datetime.strptime(text, '%d/%m/%Y').date() if '/' in text else date.fromisoformat(text)

def one(rows, key, place=None):
    matched = [r for r in rows if r['fact'] == key and (place is None or place in r['source_place'])]
    check(len(matched) == 1, f'Expected one {key} at {place}, found {len(matched)}')
    return matched[0]

def run(read):
    _, manifest = table(WORK / 'shore-source-manifest.csv')
    check(len(manifest) == 9, 'Manifest should cover nine files')
    for r in manifest:
        b = read(r['source_file'])
        check(len(b) == int(r['bytes']) and hashlib.sha256(b).hexdigest() == r['sha256'], f'Manifest mismatch: {r["source_file"]}')
    print('PASS source integrity: 9/9 original files')
    header, facts = table(WORK / 'shore-facts.csv')
    check(header == HEADER, 'CSV header mismatch')
    check(bool(facts), 'No facts')
    sources = {r['source_file'].removeprefix('data/') for r in manifest if r['source_file'].startswith('data/')}
    check({r['source_file'] for r in facts} == sources, 'Data source coverage mismatch')
    for n,r in enumerate(facts,2):
        check(list(r) == HEADER and all(v is not None for v in r.values()), f'Row shape {n}')
        check(re.fullmatch(r'[a-z0-9][a-z0-9_-]*(?:\.[a-z0-9][a-z0-9_-]*)+', r['fact']), f'Fact key at row {n}')
        check(r['status'] in STATUSES and bool(r['source_place']), f'Status/provenance at row {n}')
        check((not r['value']) == (r['status'] == 'unknown'), f'Unexpected empty/nonempty value at row {n}')
        for field in ('period_start','period_end','stated_on'):
            if r[field]:
                check(date.fromisoformat(r[field]).isoformat() == r[field], f'Noncanonical date at row {n}')
        if r['period_start'] and r['period_end']:
            check(r['period_start'] <= r['period_end'], f'Inverted period at row {n}')
    check(len({tuple(r.values()) for r in facts}) == len(facts), 'Identical output rows (provenance lost)')
    print(f'PASS schema, dates, status vocabulary, nonempty provenance and source coverage: {len(facts)}/{len(facts)} rows, {len(sources)}/6 sources')
    grouped = {s:[r for r in facts if r['source_file']==s] for s in sources}
    # Match every raw occurrence to its expected quantity, identity, date and actor.
    source = 'ERP_export_packing_Nov2026.csv'
    raw = list(csv.DictReader(io.StringIO(read('data/'+source).decode('utf-8-sig')), delimiter=';'))
    erp = grouped[source]
    packed = [r for r in erp if r['fact'].endswith('.packed_quantity')]
    check(len(packed)==len(raw)==112, 'ERP occurrence count')
    positions = {int(re.match(r'row (\d+);',r['source_place']).group(1)):r for r in packed}
    seen=set(); dup=0; raw_sum=Decimal(0); unique_sum=Decimal(0); aggregates=defaultdict(Decimal); desc={}
    for n,rawrow in enumerate(raw,2):
        r=positions[n]; fingerprint=tuple(rawrow.items()); repeated=fingerprint in seen
        d=parse_date(rawrow['Posting date']); q=Decimal(rawrow['Qty'].replace(',','.')); sku=rawrow['Material']; line=rawrow['Line']
        key=f"production.line.{line.lower()}.sku.{sku.lower()}.order.{rawrow['Prod. order'].lower()}.batch.{rawrow['Plant batch'].lower()}.packed_quantity"
        check(r['fact']==key and Decimal(r['value'])==q and r['unit']==rawrow['UoM'], f'ERP identity/value/unit at row {n}')
        check(r['period_start']==r['period_end']==d.isoformat() and r['stated_by']==rawrow['Entered by'] and not r['stated_on'], f'ERP date/actor at row {n}')
        check(r['status']==('duplicate' if repeated else 'documented'), f'ERP duplicate at row {n}')
        raw_sum+=q
        if repeated: dup+=1
        else:
            unique_sum+=q; aggregates[((d-timedelta(days=d.weekday())).isoformat(),line,sku)]+=q
        seen.add(fingerprint); desc[sku]=rawrow['Material description']
    for sku,text in desc.items(): check(one(erp,f'production.sku.{sku.lower()}.description')['value']==text,f'SKU {sku} description')
    check((len(seen),dup,raw_sum,unique_sum)==(107,5,Decimal('1581315.5'),Decimal('1521652')), 'ERP reference aggregates')
    _, expected = table(WORK/'shore-expected-aggregates.csv')
    got={(r['week_start'],r['line'],r['sku']):Decimal(r['posted_litres']) for r in expected}
    check(len(got)==len(expected) and got==aggregates,'Weekly SKU aggregates mismatch')
    for r in expected: check(date.fromisoformat(r['week_start']).weekday()==0 and (date.fromisoformat(r['week_end'])-date.fromisoformat(r['week_start'])).days==6,'Weekly date bounds')
    print(f'PASS ERP: 112/112 source occurrences, {len(desc)}/11 SKU descriptions, 5 repeats, 107 unique; {len(got)} weekly line/SKU groups; {unique_sum:f} L')
    # Direct OOXML read: preserve merge semantics and original decimal precision.
    source='Halvorsen_price_list_2026.xlsx'; xl=grouped[source]; ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(io.BytesIO(read('data/'+source))) as z:
        names=[s.attrib['name'] for s in ET.fromstring(z.read('xl/workbook.xml')).findall('.//s:sheet',ns)]
        check(names==['Price list 2026','Price update Dec'],'Sheet names')
        for idx,name in enumerate(names,1):
            root=ET.fromstring(z.read(f'xl/worksheets/sheet{idx}.xml'))
            cells={c.attrib['r']:''.join(c.itertext()) for c in root.findall('.//s:c',ns)}
            merge={x.attrib['ref'] for x in root.findall('.//s:mergeCell',ns)}
            if idx==1: check('D9:D10' in merge,'Expected merged range missing')
            rr=[7,8,9,10,11,13,14,15,16,18,19,20,21] if idx==1 else list(range(6,19))
            for i in rr:
                code=cells[f'A{i}']; k='procurement.halvorsen.'+code.lower(); r=one(xl,k+'.unit_price',name+'!'); u={'per 1,000':'USD/1000_items','per label':'USD/label','per kg':'USD/kg'}[cells[f'C{i}']]
                actual=Decimal(cells['D9' if idx==1 and i==10 else f'D{i}']).quantize(Decimal('.0001') if u=='USD/label' else Decimal('.01'))
                check(Decimal(r['value'])==actual and r['unit']==u and not r['stated_on'],f'Workbook price {name} {code}')
                check(r['status']==('documented' if idx==1 else 'unapproved_update'),'Workbook price status')
                check((r['period_start'],r['period_end'])==(('2026-04-01','2027-03-31') if idx==1 else ('2026-12-01','')),'Workbook price validity')
                if idx==1:
                    check(one(xl,k+'.description')['value']==cells[f'B{i}'],f'Workbook description {code}')
                    check(one(xl,k+'.minimum_order')['value']==cells[f'E{i}'].replace(',',''),f'Workbook minimum {code}')
                    check(one(xl,k+'.lead_time')['value']==cells[f'F{i}'],f'Workbook lead time {code}')
                    if i==10: check('D9:D10 merged' in r['source_place'],'Merged provenance')
    print('PASS workbook: 26/26 prices, 13/13 descriptions, 13/13 minimum orders, 13/13 lead times, merged-cell provenance and validity')
    # Visual anchor values from original bills. These tests do not test OCR.
    meter='electricity.meter.el-7730-1182'
    for source,no,period,issue,quantities,read_status,demand,total in [
        ('IMG_4471.jpg','26-110-0412',('2026-10-01','2026-10-31'),'2026-11-05',(299808,68851),'actual',985,'56238.89'),
        ('IMG_4502.jpg','26-120-0388',('2026-11-01','2026-11-30'),'2026-12-03',(293600,68900),'estimated',936,'54956.00')]:
        rr=grouped[source]; b=meter+'.bill.'+no; charges=[]
        for reg,q in zip(('day','night'),quantities):
            r=one(rr,meter+'.'+reg+'.consumption'); check(Decimal(r['value'])==q and r['unit']=='kWh' and r['status']==read_status,'Consumption anchor')
            check((r['period_start'],r['period_end'])==period and r['stated_on']==issue,'Consumption timing')
            prev=Decimal(one(rr,b+'.'+reg+'.previous_register')['value']); curr=Decimal(one(rr,b+'.'+reg+'.current_register')['value']); rate=Decimal(one(rr,b+'.'+reg+'.tariff')['value']); amount=Decimal(one(rr,b+'.'+reg+'.charge')['value'])
            check(curr-prev==q and (Decimal(q)*rate).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)==amount,'Meter arithmetic'); charges.append(amount)
        dem=one(rr,meter+'.maximum_demand'); check(Decimal(dem['value'])==demand and dem['status']=='remote_read','Demand anchor')
        for name,q in [('standing',Decimal(one(rr,b+'.billing_days')['value'])),('demand',Decimal(demand))]:
            rate=Decimal(one(rr,b+'.'+name+'.tariff')['value']); amount=Decimal(one(rr,b+'.'+name+'.charge')['value']); check(q*rate==amount,'Charge arithmetic'); charges.append(amount)
        r=one(rr,b+'.total_due'); check(r['value']==total and sum(charges)==Decimal(total) and (r['period_start'],r['period_end'])==period and r['stated_on']==issue and r['status']=='documented','Invoice anchor')
    print('PASS bill anchors: 2 totals, 4 consumption fields, 2 demand fields, 4 register deltas and 8 charge calculations')
    # All source chat event locations; verify timestamp/speaker without reparsing semantics.
    source='shift-leads-group-chat.txt'; chat=read('data/'+source).decode().splitlines(); byline=Counter()
    for r in grouped[source]:
        n=int(re.match(r'line (\d+);',r['source_place']).group(1)); rawline=chat[n-1]; m=re.match(r'(\d\d/\d\d/\d{4}), (\d\d:\d\d) - (.*)',rawline); check(m is not None,'Chat location'); ds,t,body=m.groups(); byline[n]+=1
        check(ds+' '+t in r['source_place'] and r['stated_on']==parse_date(ds).isoformat(),'Chat timestamp')
        actor=body.split(':',1)[0] if ': ' in body else ('Nell Okafor' if ' added ' in body else '')
        check(r['stated_by']==actor,'Chat speaker')
    check(set(byline)==set(range(3,len(chat)+1))-{26,39,46},'Chat event coverage')
    check(one(grouped[source],'production.blending.daily_capacity')['status']=='unknown','Unknown capacity anchor')
    check(one(grouped[source],'equipment.hot_water_tank.temperature')['unit']=='','Unknown tank temperature unit')
    check(one(grouped[source],'equipment.tank.unspecified.drain_at')['status']=='planned','Tank drain anchor')
    print(f'PASS chat provenance: {sum(byline.values())} rows, {len(byline)} annotated events, 3 documented nonassertion exclusions')
    scan=grouped['scan_20261130_0912.pdf']; check({r['source_place'][:2] for r in scan}=={'p1','p2'},'Scan page coverage')
    for wo in ['wo-2610-07','wo-2611-01','wo-2611-02','wo-2611-03','wo-2611-04','wo-2611-05']:
        k='maintenance.work_order.'+wo
        check(one(scan,k+'.status')['value']==('open' if wo[-2:] in ['04','05'] else 'closed'),'WO status')
        for f in ('opened_on','asset','fault'): one(scan,k+'.'+f)
    check(one(scan,'equipment.ro.permeate_flow.nominal')['value']=='14.0','RO nominal')
    check(one(scan,'equipment.ro.permeate_flow.observed','Measurements RO permeate flow, 16/11/2026')['value']=='2.5','RO 16 Nov')
    check(one(scan,'equipment.ro.permeate_flow.observed','Measurements RO permeate flow, 23/11/2026')['value']=='2.3','RO 23 Nov')
    check(one(scan,'equipment.hot_water_tank.sunday_timer','handwritten')['period_start']=='2026-11-16','Handwritten note date')
    check(one(scan,'energy.cooling.saving_claim')['status']=='unverified_claim','Pilot claim status')
    print('PASS scan anchors: 6/6 work orders, both pages, RO readings, handwritten check and pilot claim')
    print('SOURCE COUNTS:',dict(sorted(Counter(r['source_file'] for r in facts).items())))
    print('STATUS COUNTS:',dict(sorted(Counter(r['status'] for r in facts).items())))
    print('GOLD SHA256:', hashlib.sha256((WORK/'shore-facts.csv').read_bytes()).hexdigest())
    print('PASS all reference audits; not an automated extraction or independent annotation accuracy score')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original_pack',type=Path)
    args=parser.parse_args()
    try:
        if args.original_pack.is_dir(): run(lambda name:(args.original_pack/name).read_bytes())
        else:
            with zipfile.ZipFile(args.original_pack) as z: run(z.read)
    except (ValueError, KeyError, OSError, zipfile.BadZipFile) as exc:
        print(f'FAIL: {exc}',file=sys.stderr); return 1
    return 0

if __name__=='__main__': raise SystemExit(main())
