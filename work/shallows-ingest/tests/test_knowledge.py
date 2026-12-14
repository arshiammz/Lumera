"""Synthetic temporal and evidence-policy tests, independent of the supplied gold."""
import hashlib
from pathlib import Path
import pytest
from lumera.contracts import Fact, Refusal
from lumera.store import EvidenceStore
from lumera.query import QueryEngine
from lumera.knowledge_ingest import build
from lumera.adapters import chat

D='2027-01-01'; E='2027-02-01'; F='2027-03-01'
def f(key,value,source='a.txt',start=D,end=D,status='documented',unit='',actor='Operator',stated=D,loc='line 1'):
    return Fact(key,value,unit,start,end,status,source,loc,actor,stated)
def add(s,fs,known=D,version='1',basis='scenario_proxy'):
    src=fs[0].source_file
    return s.add_document(src,hashlib.sha256((src+version).encode()).hexdigest(),fs,known,basis)
@pytest.fixture
def s(tmp_path):
    with EvidenceStore(tmp_path/'memory.sqlite') as x: yield x

def test_immutable_idempotent(s):
    a=f('equipment.x.state','on'); assert add(s,[a])==1; assert add(s,[a])==0
    with pytest.raises(Refusal): add(s,[a],E)
    assert s.stats()=={'documents':1,'assertions':1,'corrections':0}
def test_persistent_reopen(tmp_path):
    p=tmp_path/'db';
    with EvidenceStore(p) as x: add(x,[f('equipment.x.state','on')]); old=x.visible(D)[0].id
    with EvidenceStore(p) as x: assert x.visible(D)[0].id==old

def test_atomic_validation(s):
    with pytest.raises(Refusal): add(s,[f('x','1'),f('x','2',source='b.txt')])
    assert s.stats()['documents']==0

def test_availability_before_statement(s):
    with pytest.raises(Refusal): add(s,[f('x','1',stated=E)])

def test_bill_knowledge_time(s):
    a=f('electricity.meter.m.bill.i.total_due','120',start=D,end='2027-01-31',stated=E,unit='USD'); add(s,[a],E)
    q=QueryEngine(s); assert q.bill(D,'2027-01-31','2027-01-31')['decision']=='abstain'; assert q.bill(D,'2027-01-31',E)['value']=='120'; assert q.bill(D,'2027-01-31',E,payment=True)['value'] is None

def test_bill_estimated(s):
    a=f('electricity.meter.m.bill.i.total_due','120',unit='USD'); b=f('electricity.meter.m.day.consumption','100',unit='kWh',status='estimated',loc='line 2'); add(s,[a,b]); assert QueryEngine(s).bill(D,D,D)['decision']=='qualified'

def test_bill_reference_not_rewritten(s):
    a=f('electricity.bill.total_due','120',unit='USD',status='reported'); add(s,[a]); b=f('electricity.meter.m.bill.i.total_due','120','b.pdf',unit='USD'); add(s,[b],E)
    q=QueryEngine(s); assert q.bill(D,D,D)['decision']=='qualified'; assert not q.graph(D)['relations']; assert any(r['kind']=='candidate_invoice_reference' for r in q.graph(E)['relations'])

def test_conflicting_invoice(s):
    k='electricity.meter.m.bill.i.total_due'; add(s,[f(k,'120',unit='USD')]); add(s,[f(k,'150','b.pdf',unit='USD')],E); assert QueryEngine(s).bill(D,D,E)['decision']=='abstain'

def test_price_authority(s):
    k='procurement.vendor.item.unit_price'; add(s,[f(k,'3',end=F,unit='USD/kg')]); add(s,[f(k,'4','b.xlsx',start=E,end='',status='unapproved_update',unit='USD/kg')],E)
    q=QueryEngine(s); assert q.fact(k,E,D)['value']=='3'; r=q.fact(k,E,E); assert (r['decision'],r['value'])==('qualified','3'); assert q.fact(k,'2027-03-02',F)['decision']=='abstain'

def test_price_conflicting_contracts(s):
    k='procurement.vendor.item.unit_price'; add(s,[f(k,'3',end=F,unit='USD/kg')]); add(s,[f(k,'4','b.xlsx',end=F,unit='USD/kg')],E); assert QueryEngine(s).fact(k,E,E)['decision']=='abstain'

def test_observations_not_conflicts(s):
    k='equipment.ro.permeate_flow.observed'; add(s,[f(k,'2',unit='m3/h')]); add(s,[f(k,'3','b.txt',start=E,end=E,unit='m3/h',stated=E)],E)
    q=QueryEngine(s); assert q.fact(k,F,F)['decision']=='abstain'; r=q.domain('ro_flow',F,F); assert (r['value'],r['stale'],r['decision'])==('3',True,'qualified'); assert not any(x['kind']=='conflict' for x in q.graph(F)['relations'])

def test_nominal_not_observed(s):
    add(s,[f('equipment.ro.permeate_flow.nominal','14',unit='m3/h')]); assert QueryEngine(s).domain('ro_flow',F,F)['value'] is None

@pytest.mark.parametrize('status',['planned','unverified_claim','unknown','superseded','conflicted','unapproved_update'])
def test_blocked_assertions(s,status):
    add(s,[f('x','' if status=='unknown' else '3',status=status)]); assert QueryEngine(s).fact('x',D,D)['decision']=='abstain'

def test_glass_historical_leakage(s):
    k='inventory.glass.cover_target'; add(s,[f(k,'2',unit='week',end='',status='reported')]); add(s,[f(k,'none','b.txt',start=E,end='',status='reported',stated=E),f('inventory.glass.cover_target_history_claim','never had one','b.txt',start='',end='',stated=E,status='reported',loc='line 2')],E)
    q=QueryEngine(s); assert q.fact(k,D,D)['value']=='2'; assert q.fact(k,D,E)['decision']=='abstain'; assert q.fact(k,E,E)['value']=='none'

def test_pilot_lineage(s):
    k='energy.cooling.saving_claim'; add(s,[f(k,'one third',status='unverified_claim',loc='assistant pilot report')]); add(s,[f(k,'one third','b.pdf',status='unverified_claim',loc='assistant pilot report')],E); q=QueryEngine(s); r=q.domain('cooling_savings',E,E); assert len(r['lineage_groups'])==1 and r['decision']=='abstain'

def pk(order='1',batch='1',line='a'): return f'production.line.{line}.sku.x.order.{order}.batch.{batch}.packed_quantity'
def test_posting_duplicates_across_files(s):
    add(s,[f(pk(),'20',unit='L'),f(pk('2','2'),'20',unit='L',loc='line 2')]); add(s,[f(pk(),'20.0','b.csv',unit='L')],E); r=QueryEngine(s).packed(D,D,E); assert (r['value'],r['logical_records'],r['occurrences'])==('40',2,3)
@pytest.mark.parametrize('newkey,newvalue,newdate',[(pk(),'21',D),(pk(),'20',E),(pk(line='b'),'20',D)])
def test_posting_conflicts(s,newkey,newvalue,newdate):
    add(s,[f(pk(),'20',unit='L')]); add(s,[f(newkey,newvalue,'b.csv',start=newdate,end=newdate,unit='L')],E); q=QueryEngine(s); assert q.packed(D,D,D)['value']=='20'; assert q.packed(D,D,E,line='a')['decision']=='abstain'

def test_missing_not_zero(s): assert QueryEngine(s).packed(D,E,F)['value'] is None

def _correction_fixture(s, *, proof_value='2', proof_key='x', proof_status='actual', proof_source='c.pdf'):
    add(s,[f('x','1',end=F,unit='L')])
    add(s,[f('x','2','b.txt',start=E,end=F,unit='L')],E)
    add(s,[f(proof_key,proof_value,proof_source,start=E,end=F,unit='L',status=proof_status)],E)
    rows={e.fact.source_file:e for e in s.visible(E)}
    return rows['a.txt'],rows['b.txt'],rows[proof_source]

def test_reviewed_correction_requires_independent_evidence(s):
    old,new,proof=_correction_fixture(s)
    cid=s.record_reviewed_correction(old.id,new.id,proof.id,E,E,'Reviewed source amendment')
    assert cid==s.record_reviewed_correction(old.id,new.id,proof.id,E,E,'Reviewed source amendment')
    q=QueryEngine(s)
    assert q.fact('x',D,D)['value']=='1'
    assert q.fact('x',E,E)['value']=='2'
    assert q.fact('x',D,E)['value']=='1'

def test_correction_rejects_reusing_replacement_as_proof(s):
    old,new,proof=_correction_fixture(s)
    with pytest.raises(Refusal,match='CORRECTION_REQUIRES_THREE_ASSERTIONS'):
        s.record_reviewed_correction(old.id,new.id,new.id,E,E,'Not independent')

def test_correction_rejects_nonmatching_proof(s):
    old,new,proof=_correction_fixture(s,proof_value='9')
    with pytest.raises(Refusal,match='CORRECTION_PROOF_MISMATCH'):
        s.record_reviewed_correction(old.id,new.id,proof.id,E,E,'Mismatched proof')

def test_correction_rejects_same_document_proof(s):
    add(s,[f('x','1',end=F,unit='L'),f('x','2',source='a.txt',start=E,end=F,unit='L',loc='line 2')])
    add(s,[f('x','2','b.txt',start=E,end=F,unit='L')],E)
    rows=s.visible(E); old=next(e for e in rows if e.fact.value=='1'); new=next(e for e in rows if e.fact.value=='2' and e.fact.source_file=='b.txt'); proof=next(e for e in rows if e.fact.value=='2' and e.fact.source_file=='a.txt')
    with pytest.raises(Refusal,match='CORRECTION_PROOF_NOT_INDEPENDENT'):
        s.record_reviewed_correction(old.id,new.id,proof.id,E,E,'Same document')

def test_correction_scope_mismatch(s):
    old,new,proof=_correction_fixture(s,proof_key='y')
    with pytest.raises(Refusal,match='CORRECTION_PROOF_MISMATCH'):
        s.record_reviewed_correction(old.id,new.id,proof.id,E,E,'Not same scope')

def test_chat_no_future_name_resolution(tmp_path):
    p=tmp_path/'chat.txt'; p.write_text('01/01/2027 10:00 - Boss: Sam takes the line B late shift from Monday.\n02/01/2027 11:00 - Sam Person: Hello\n')
    rows=chat.parse(p,p.name,causal=True); lead=next(x for x in rows if x.fact=='staff.line-b.late-shift.lead'); assert lead.value=='Sam'

def test_statement_proxy(s):
    fs=[f('x','1'),f('y','2',start=E,end=E,stated=E,loc='line 2')]; s.add_document('a.txt','a'*64,fs,F,'statement_proxy',per_statement=True); assert len(s.visible(D))==1; assert len(s.visible(E))==2

def test_refusal_record(s,tmp_path):
    p=tmp_path/'input'; p.mkdir(); (p/'bad.bin').write_bytes(b'unknown'); r=build(s,p,{'bad.bin':{'available_on':D,'basis':'scenario_proxy'}}); assert r[0]['disposition']=='refused'; assert s.stats()=={'documents':1,'assertions':0,'corrections':0}

def test_schedule_exact(s,tmp_path):
    p=tmp_path/'input';p.mkdir();(p/'x.txt').write_text('x');
    with pytest.raises(Refusal): build(s,p,{})
    assert s.stats()['documents']==0

def test_causal_chat_refuses_out_of_order(tmp_path):
    p=tmp_path/'chat.txt'; p.write_text('02/01/2027 10:00 - Boss: Hello\n01/01/2027 09:00 - Boss: Hello\n')
    with pytest.raises(Refusal,match='CHAT_NOT_CHRONOLOGICAL'): chat.parse(p,p.name,causal=True)

def test_open_ended_observation_not_unconditional(s):
    add(s,[f('equipment.x.state','on',end='')]); r=QueryEngine(s).fact('equipment.x.state',F,F); assert r['decision']=='qualified'

def test_reviewed_correction_knowledge_cutoff(s):
    old,new,proof=_correction_fixture(s)
    s.record_reviewed_correction(old.id,new.id,proof.id,E,F,'Reviewed later')
    q=QueryEngine(s)
    assert q.fact('x',E,E)['decision']=='abstain'
    assert q.fact('x',E,F)['value']=='2'
    assert len(s.visible(F,'x'))==3

def test_correction_cannot_be_known_before_effective_date(s):
    old,new,proof=_correction_fixture(s)
    with pytest.raises(Refusal,match='CORRECTION_KNOWN_BEFORE_EFFECTIVE'):
        s.record_reviewed_correction(old.id,new.id,proof.id,E,D,'Impossible review time')

def test_correction_rejects_byte_identical_copy_as_independent_proof(s):
    add(s,[f('x','1',end=F,unit='L')])
    add(s,[f('x','2','b.txt',start=E,end=F,unit='L')],E)
    replacement=next(e for e in s.visible(E) if e.fact.source_file=='b.txt')
    copied=f('x','2','c.txt',start=E,end=F,unit='L')
    s.add_document('c.txt',replacement.content_sha256,[copied],E,'scenario_proxy')
    old=next(e for e in s.visible(E) if e.fact.source_file=='a.txt')
    proof=next(e for e in s.visible(E) if e.fact.source_file=='c.txt')
    with pytest.raises(Refusal,match='CORRECTION_PROOF_NOT_INDEPENDENT'):
        s.record_reviewed_correction(old.id,replacement.id,proof.id,E,E,'Copied evidence is not independent')


def test_correction_rejects_reported_only_corroboration(s):
    old,new,proof=_correction_fixture(s,proof_status='reported')
    with pytest.raises(Refusal,match='UNSUPPORTED_CORROBORATING_EVIDENCE'):
        s.record_reviewed_correction(old.id,new.id,proof.id,E,E,'Reported claim is not independent proof')


def test_correction_rejects_proof_outside_effective_interval(s):
    add(s,[f('x','1',end=F,unit='L')])
    add(s,[f('x','2','b.txt',start=E,end=F,unit='L')],E)
    add(s,[f('x','2','c.pdf',start=D,end=D,unit='L',status='actual')],E)
    rows={e.fact.source_file:e for e in s.visible(E)}
    with pytest.raises(Refusal,match='CORRECTION_PROOF_INTERVAL_MISMATCH'):
        s.record_reviewed_correction(rows['a.txt'].id,rows['b.txt'].id,rows['c.pdf'].id,E,E,'Proof predates corrected interval')
