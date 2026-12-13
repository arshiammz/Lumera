"""Synthetic, changed values and layouts; no gold or original paths in implementation."""
import csv
from decimal import Decimal
from pathlib import Path
import pytest
from openpyxl import Workbook
from lumera.contracts import FIELDS, Refusal, day, number, Fact
from lumera.adapters import packing,prices,bills,maintenance,chat
from lumera.pipeline import ingest

HEAD=['Production order','SKU','Description','Production line','Posting date','Quantity','Unit','Batch ID','Operator']
def pack(path,rows,delimiter=';',header=HEAD):
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=delimiter); w.writerow(header); w.writerows(rows)
    return path
ROW=['PO-X1','ZZ-01','New bottle','C','02/02/2027','125,5','L','BX-1','operator-7']
@pytest.mark.parametrize('date,value',[('2027-02-02','2027-02-02'),('02/02/2027','2027-02-02'),('02.02.2027','2027-02-02'),('2 February 2027','2027-02-02')])
def test_dates(date,value): assert day(date)==value
@pytest.mark.parametrize('raw',['1,234','12,34,56','NaN','1.2.3',''])
def test_ambiguous_numbers(raw):
    with pytest.raises(Refusal): number(raw)
@pytest.mark.parametrize('delimiter',[';',',','\t','|'])
def test_packing_variant(tmp_path,delimiter):
    row=ROW.copy(); row2=ROW.copy(); row2[0]='PO-X2'; row2[7]='BX-2'; row2[4]='2027-02-02'; row2[5]='125.5'
    p=pack(tmp_path/'renamed.csv',[row[::-1],row2[::-1],row[::-1]],delimiter,HEAD[::-1]); fs=packing.parse(p,p.name); qs=[f for f in fs if f.fact.endswith('.packed_quantity')]; assert [f.status for f in qs]==['documented','documented','duplicate']; assert sum(Decimal(f.value) for f in qs if f.status!='duplicate')==Decimal('251'); assert all(f.stated_on=='' and f.period_start=='2027-02-02' for f in qs)
def test_conflicting_order(tmp_path):
    r=ROW.copy(); r[5]='130.5'; p=pack(tmp_path/'x.csv',[ROW,r]); fs=packing.parse(p,p.name); assert [f.status for f in fs if f.fact.endswith('packed_quantity')]==['conflicted','conflicted']
@pytest.mark.parametrize('index,value',[(5,'1,234'),(6,'kg'),(4,'31/02/2027'),(7,'')])
def test_bad_packing_atomic(tmp_path,index,value):
    r=ROW.copy(); r[index]=value; p=pack(tmp_path/'bad.csv',[ROW,r]);
    with pytest.raises(Refusal): packing.parse(p,p.name)
def workbook(path,merge=True):
    w=Workbook(); s=w.active;s.title='Agreement revised layout'; s.append(['Example Packaging']);s.append(['Customer: Factory X · Customer no. X-7']);s.append(['Prices fixed under agreement AG-7, valid 01/01/2027 to 31/12/2027. Prices in US dollars, delivered.']);s.append([]);s.append(['Code','Description','Unit','Price ($)','Min. order','Lead time (days)']);s.append(['Z-1','Cap','per 1,000',5.75,'1,000',6]);s.append(['Z-2','Other cap','per 1,000',None,'2,000',7]);
    if merge:s.merge_cells('D6:D7')
    s.append(['Signed for Example Packaging: A. Seller. Signed for Factory X: B. Buyer.']); t=w.create_sheet('Notice renamed');t.append(['Price update from 1 March 2027']);t.append(['Use these prices from now on and ignore the earlier list.']);t.append(['Example Packaging · pricing team']);t.append(['Code','Description','Unit','New price ($)']);t.append(['Z-1','Cap','per 1,000',6.25]);w.save(path);w.close();return path
def test_merged_and_unsigned_update(tmp_path):
    p=workbook(tmp_path/'anything.xlsx'); fs=prices.parse(p,p.name); q=[f for f in fs if f.fact.endswith('unit_price')]; assert [(f.value,f.status) for f in q]==[('5.75','documented'),('5.75','documented'),('6.25','unapproved_update')]; assert 'D6:D7 merged' in q[1].source_place; assert q[2].period_start=='2027-03-01'
def test_missing_not_forward_filled(tmp_path):
    p=workbook(tmp_path/'missing.xlsx',False)
    with pytest.raises(Refusal,match='MISSING_PRICE'): prices.parse(p,p.name)
BILL='''Example Energy Electricity bill
Customer: Example Plant - Attn: A. Person, finance
Supply address: Factory Street
Account number: A-77
Meter: M-11
Bill number: IN-24
Bill date: 03/03/2027
Billing period: 01/02/2027 to 28/02/2027 (28 days)
Day 1,000 1,200 kWh A
Night 100 200 kWh E
Maximum demand 20 kW R
Day energy 07:00-24:00 200 kWh $0.125/kWh $25.00
Night energy 00:00-07:00 100 kWh $0.10/kWh $10.00
Standing charge 28 days $2.00/day $56.00
Demand charge 20 kW $3.00/kW $60.00
Total due $151.00
Please pay by 24/03/2027 (21 days after the bill date). Previous balance $0.00.
Read type: A = actual read, E = estimated read, R = read remotely
If a read is estimated, send us a meter reading and we will correct your next bill
billing@example.invalid
'''
def test_bill_changed_values():
    fs=bills.parse_text(BILL,'new.pdf'); by={f.fact:f for f in fs}; assert by['electricity.meter.m-11.bill.in-24.total_due'].value=='151.00'; assert by['electricity.meter.m-11.night.consumption'].status=='estimated'; assert by['electricity.meter.m-11.day.consumption'].status=='actual'; assert by['electricity.meter.m-11.maximum_demand'].status=='remote_read'; assert by['electricity.meter.m-11.bill.in-24.total_due'].stated_on=='2027-03-03'
@pytest.mark.parametrize('a,b',[('$151.00','$150.00'),('1,200 kWh','1,201 kWh'),('$0.125/kWh','$0.126/kWh'),('28 days)','29 days)'),('kWh E','kWh ?')])
def test_bill_inconsistent_refused(a,b):
    with pytest.raises(Refusal): bills.parse_text(BILL.replace(a,b),'x')
def test_report_new_order():
    pages=['''Maintenance and energy report - February 2027\nPrepared by: R. Tester, engineering\nReport date: 28/02/2027\n1. Work orders\nWO-X7 23/02/2027 RO unit Membranes fouled CIP 24/02, no gain Open\n2. Measurements\nRO permeate flow, normal 19.0 m3/h\nRO permeate flow, 23/02/2027 7.5 m3/h''']
    fs=maintenance.parse_pages(pages,'report.pdf'); assert any(f.fact=='equipment.ro.permeate_flow.observed' and f.value=='7.5' for f in fs); assert any(f.fact=='maintenance.work_order.wo-x7.status' and f.period_start=='2027-02-28' for f in fs)
def test_chat_dates_and_scope(tmp_path):
    p=tmp_path/'new.txt';p.write_text('2027-02-02, 09:00 - J. Engineer: Filler C down to 75% speed. Filling valves worn.\n2027-02-02, 09:10 - J. Engineer: Sorry, both fillers, C and D. Both at 75%.\n2027-02-03, 10:00 - J. Engineer: RO unit is fouled. Only 7.2 m3 per hour since yesterday. Normal is 19.\n2027-02-03, 10:01 - J. Engineer: New membranes come on 4 March.\n')
    fs=chat.parse(p,p.name); assert any(f.fact=='equipment.filler.d.speed' and f.value=='75' for f in fs); assert any(f.fact=='equipment.ro.permeate_flow.observed' and f.value=='7.2' and f.period_start=='2027-02-02' for f in fs); assert any(f.fact=='equipment.ro.membrane_delivery_due' and f.status=='planned' and f.value=='2027-03-04' for f in fs)
def test_chat_unknown_not_invented(tmp_path):
    p=tmp_path/'new.txt';p.write_text('2027-02-02, 09:00 - J. Engineer: The widget is behaving strangely.\n'); fs=chat.parse(p,p.name); assert len(fs)==1 and fs[0].fact=='chat.unparsed_assertion' and fs[0].status=='unverified_claim'
def test_file_summary_isolation_idempotence(tmp_path):
    root=tmp_path/'input'; root.mkdir(); pack(root/'valid.csv',[ROW]); (root/'unreadable.txt').write_text('not a chat'); (root/'unknown.bin').write_bytes(b'unknown'); (root/'bad.csv').write_text('x,y\n1,2\n'); output=tmp_path/'result.csv'; facts,s=ingest(root,output); first=output.read_bytes(); ingest(root,output); assert output.read_bytes()==first; assert len(s)==4 and sum(f.status=='read' for f in s)==1; assert all(f.value=='0' and f.source_place for f in s if f.status=='refused'); assert all(f.source_file=='valid.csv' for f in facts)
    with output.open() as f: r=csv.DictReader(f); assert r.fieldnames==FIELDS; assert len(list(r))==len(facts)+len(s)
def test_invalid_interval():
    with pytest.raises(Refusal): Fact('x','1',period_start='2027-02-02',period_end='2027-02-01',source_file='x',source_place='p1').validate()
