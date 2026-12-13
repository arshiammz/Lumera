import csv
import json
from pathlib import Path
from hashlib import sha256
import pytest
from lumera.replay import Archive, Arrival, chat_arrivals, plan, replay, parse_prefix
from lumera.contracts import Refusal
from lumera.store import EvidenceStore
from lumera.query import QueryEngine
from lumera.resolve import lineage

CHAT='Chat export: Test\n\n05/10/2026, 07:31 - Nell: Every product keeps two weeks of cover. Glass too.\n19/10/2026, 07:55 - Nell: Glass has no cover target. It never had one. We make glass to order only.\n'


def setup_chat(tmp_path, text=CHAT):
    root=tmp_path/'input'; root.mkdir(); (root/'chat.txt').write_text(text,encoding='utf-8')
    return root, {'chat.txt':{'available_on':'2026-10-19','basis':'statement_proxy','per_statement':True}}


def test_incremental_replay_no_future_and_empty_week(tmp_path):
    root,schedule=setup_chat(tmp_path); out=tmp_path/'out'
    rows,meta=replay(root,schedule,out)
    assert [r['messages_received'] for r in rows]==[1,0,1]
    assert rows[0]['assertions_total']==2 and rows[1]['assertions_total']==2
    assert rows[0]['memory_digest']==rows[1]['memory_digest']!=rows[2]['memory_digest']
    first=json.loads((out/'weeks/2026-10-05.json').read_text())
    assert all(f['known_on']<='2026-10-11' for f in first['facts'])
    assert not any('history_claim' in f['fact'] for f in first['facts'])
    assert not first['relations']
    assert meta['source_reconstruction_verified']==1
    with EvidenceStore(out/'memory.sqlite') as s:
        q=QueryEngine(s)
        assert q.domain('glass_policy','2026-10-11','2026-10-11')['value']=='2'
        assert q.domain('glass_policy','2026-10-11','2026-10-25')['decision']=='abstain'
        assert q.domain('glass_policy','2026-10-25','2026-10-25')['value']=='none'
        assert len({lineage(e) for e in s.visible('2026-10-25')})==1


def test_archive_lossless_compacts_and_reuses(tmp_path):
    a=Archive(tmp_path/'a','compact'); e=Arrival('source.txt',tmp_path/'source.txt','2026-10-05','issue_proxy')
    b=b'abc '*10000; h=sha256(b).hexdigest()
    for _ in range(2): a.add(e,b,h,'read',1)
    assert a.get(h)==b and a.reconstruct('source.txt')==b+b
    assert a.sizes_now()['raw_unique_bytes']==len(b)
    assert a.sizes_now()['archive_object_bytes']<len(b)
    (a.objects/(h+'.gz')).write_bytes(b'bad')
    with pytest.raises((OSError,Refusal)): a.get(h)


def test_raw_and_compact_replay_same_content(tmp_path):
    root,schedule=setup_chat(tmp_path); a,_=replay(root,schedule,tmp_path/'a'); b,_=replay(root,schedule,tmp_path/'b',mode='raw')
    assert [x['memory_digest'] for x in a]==[x['memory_digest'] for x in b]
    assert b[-1]['archive_object_bytes']==b[-1]['raw_unique_bytes']
    assert a[-1]['archive_object_bytes']<=b[-1]['archive_object_bytes']
    assert all(x['cache_bytes']==0 for x in a)


def test_bom_crlf_and_multiline_chat_chunks(tmp_path):
    root,schedule=setup_chat(tmp_path); p=root/'chat.txt'
    raw=('\ufeff'+CHAT.replace('Glass too.','Glass too.\nNo exceptions.')).replace('\n','\r\n').encode('utf-8'); p.write_bytes(raw)
    ev=plan(root,schedule)
    assert len(ev)==2
    assert b''.join(raw[e.start:e.end] for e in ev)==raw
    assert b'No exceptions.' in raw[ev[0].start:ev[0].end]
    rows,meta=replay(root,schedule,tmp_path/'out'); assert meta['source_reconstruction_verified']==1


def test_no_operational_message_kept_in_archive_not_fact(tmp_path):
    text='05/10/2026, 07:31 - Nell: OK.\n19/10/2026, 07:55 - Nell: Glass has no cover target.\n'
    root,schedule=setup_chat(tmp_path,text); rows,_=replay(root,schedule,tmp_path/'out')
    assert rows[0]['messages_without_facts']==1 and rows[0]['assertions_total']==0
    assert rows[-1]['assertions_total']==1
    index=[json.loads(line) for line in (tmp_path/'out/archive/index.jsonl').read_text().splitlines()]
    assert index[0]['disposition']=='no_operational_fact'


def test_invalid_schedule_or_nonempty_output(tmp_path):
    root,schedule=setup_chat(tmp_path)
    with pytest.raises(Refusal,match='SCHEDULE_MUST_MATCH'): plan(root,{})
    with pytest.raises(Refusal,match='OUTPUT_INSIDE_INPUT'): replay(root,schedule,root/'out')
    out=tmp_path/'out'; out.mkdir(); (out/'sentinel').write_text('keep')
    with pytest.raises(Refusal,match='OUTPUT_NOT_EMPTY'): replay(root,schedule,out)
    assert (out/'sentinel').read_text()=='keep'


def test_out_of_order_chat_rejected(tmp_path):
    root,schedule=setup_chat(tmp_path,CHAT.replace('05/10/2026','20/10/2026'))
    with pytest.raises(Refusal,match='CHAT_NOT_CHRONOLOGICAL'): plan(root,schedule)


def test_invalid_file_refusal_record_and_archive(tmp_path):
    root=tmp_path/'input'; root.mkdir(); (root/'bad.bin').write_bytes(b'unsupported')
    rows,meta=replay(root,{'bad.bin':{'available_on':'2026-10-05','basis':'actual_receipt'}},tmp_path/'out')
    assert rows[0]['refused_files']==1 and rows[0]['assertions_total']==0
    assert meta['source_reconstruction_verified']==1
    with EvidenceStore(tmp_path/'out/memory.sqlite') as s:
        assert s.conn.execute('SELECT disposition FROM documents').fetchone()[0]=='refused'


def test_prefix_facts_cannot_be_rewritten(tmp_path):
    p=tmp_path/'chat.txt'; prefix=CHAT.split('19/10/2026')[0].encode()
    f,previous=parse_prefix(p,'chat.txt',prefix,[])
    assert len(f)==2
    with pytest.raises(Refusal,match='NON_CAUSAL_CHAT_REWRITE'):
        parse_prefix(p,'chat.txt',prefix.replace(b'two weeks',b'three weeks'),previous)


def test_chat_snapshot_date_not_before_statement(tmp_path):
    root,schedule=setup_chat(tmp_path); schedule['chat.txt']['available_on']='2026-10-05'
    with pytest.raises(Refusal,match='STATEMENT_AFTER_SNAPSHOT'): plan(root,schedule)


def test_duplicate_membrane_reports_yield_one_followup(tmp_path):
    from lumera.contracts import Fact
    from lumera.replay import memory_snapshot
    with EvidenceStore(tmp_path/'memory.sqlite') as s:
        for source,h in [('a.txt','a'*64),('b.pdf','b'*64)]:
            fact=Fact('equipment.ro.membrane_delivery_due','2026-12-04','','2026-12-04','2026-12-04','planned',source,'line 1','Imre','2026-11-23')
            s.add_document(source,h,[fact],'2026-11-23','issue_proxy')
        snap=memory_snapshot(s,'2026-12-06')
        followups=[x for x in snap['followups'] if x['topic']=='membrane_delivery']
        assert len(followups)==1 and len(followups[0]['evidence_ids'])==2
