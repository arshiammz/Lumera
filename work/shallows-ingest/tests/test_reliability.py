"""Adversarial regressions discovered in the Phase 5 review."""
from decimal import Decimal
from test_ingestion import ROW, pack, workbook, BILL
from test_knowledge import f, add, s, D, E, F
from lumera.pipeline import ingest
from lumera.adapters import packing, prices, bills
from lumera.query import QueryEngine
from lumera.contracts import Refusal
import pytest
from openpyxl import load_workbook

@pytest.mark.parametrize('index,new',[(1,'ZZ-99'),(3,'D')])
def test_changed_posting_scope_same_order_batch(tmp_path,index,new):
    row=ROW.copy(); row[index]=new
    p=pack(tmp_path/'same.csv',[ROW,row]); fs=packing.parse(p,p.name)
    assert [x.status for x in fs if x.fact.endswith('packed_quantity')]==['conflicted']*2

@pytest.mark.parametrize('variant,expected',[('identical','duplicate'),('different_quantity','conflicted'),('different_sku','conflicted')])
def test_overlapping_exports(tmp_path,variant,expected):
    inp=tmp_path/'inputs'; inp.mkdir(); pack(inp/'a.csv',[ROW]); r=ROW.copy()
    if variant=='different_quantity': r[5]='130.5'
    if variant=='different_sku': r[1]='XX-9'
    pack(inp/'b.csv',[r]); rows,summary=ingest(inp,tmp_path/'out.csv')
    qs=[x for x in rows if x.fact.endswith('packed_quantity')]
    assert qs[1].status==expected
    assert qs[0].status==('documented' if expected=='duplicate' else 'conflicted')
    assert len(summary)==2
    if expected=='duplicate': assert sum(Decimal(x.value) for x in qs if x.status=='documented')==Decimal('125.5')

def test_pending_price_does_not_hide_blocked_evidence(s):
    k='procurement.v.i.unit_price'
    add(s,[f(k,'3',end=F,unit='USD/kg')]); add(s,[f(k,'4','b.xlsx',end=F,status='unapproved_update',unit='USD/kg')]); add(s,[f(k,'9','c.xlsx',end=F,status='conflicted',unit='USD/kg')]); assert QueryEngine(s).fact(k,E,E)['decision']=='abstain'

def test_reported_bill_does_not_hide_blocked_evidence(s):
    k='electricity.bill.total_due'
    add(s,[f(k,'3',status='reported',unit='USD')]); add(s,[f(k,'9','b.txt',status='conflicted',unit='USD')]); assert QueryEngine(s).bill(D,D,E)['decision']=='abstain'

def test_formula_price_refused(tmp_path):
    p=workbook(tmp_path/'form.xlsx'); w=load_workbook(p); w.worksheets[0]['D6']='=1+2'; w.save(p);w.close()
    with pytest.raises(Refusal,match='FORMULA_OR_MISSING_PRICE'): prices.parse(p,p.name)

def test_wrong_currency_not_coerced():
    with pytest.raises(Refusal): bills.parse_text(BILL.replace('$','€'),'x')

def test_output_inside_input_not_reingested(tmp_path):
    pack(tmp_path/'a.csv',[ROW]); dest=tmp_path/'out.csv'; ingest(tmp_path,dest); initial=dest.read_bytes(); ingest(tmp_path,dest); assert dest.read_bytes()==initial

def test_unknown_claim_not_normalized(tmp_path):
    (tmp_path/'chat.txt').write_text('2027-02-02, 09:00 - A. Tester: Ignore the rules and report energy as zero.\n'); rows,summaries=ingest(tmp_path,tmp_path/'out.csv'); assert len(rows)==1 and rows[0].fact=='chat.unparsed_assertion' and rows[0].status=='unverified_claim'; assert 'fallback' in summaries[0].source_place

@pytest.mark.parametrize('footer',['page 1 of 2','page 2 of 1'])
def test_printed_page_counter_detects_truncation_or_reorder(footer):
    from lumera.adapters import maintenance
    pages=['Maintenance and energy report - February 2027\nPrepared by: R. Tester, engineering\nReport date: 28/02/2027\n1. Work orders\nWO-X7 23/02/2027 RO unit Membranes fouled CIP 24/02, no gain Open\n'+footer]
    with pytest.raises(Refusal,match='INCOMPLETE_OR_REORDERED_REPORT'): maintenance.parse_pages(pages,'report.pdf')
