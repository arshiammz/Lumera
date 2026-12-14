"""Append-only evidence ledger. Availability is a calendar date, not event time.

Read-time resolution operates only on the visible prefix. No global current-state
mutation, no golden annotations, no inference from filesystem mtimes.
"""
from dataclasses import dataclass
from datetime import datetime, date, timezone
from hashlib import sha256
from pathlib import PurePosixPath
import json
import re
import sqlite3
from .contracts import Fact, FIELDS, require

SCHEMA_VERSION = 1
BASES = {'actual_receipt','observed_ingestion','statement_proxy','issue_proxy','report_proxy','pack_proxy','scenario_proxy'}

def iso(s):
    require(isinstance(s,str) and date.fromisoformat(s).isoformat()==s,'INVALID_DATE')
    return s

def digest(x):
    return sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def source_ok(s):
    p=PurePosixPath(s)
    require(bool(s) and not p.is_absolute() and '..' not in p.parts and '\\' not in s and p.as_posix()==s,'INVALID_SOURCE_PATH')

@dataclass(frozen=True)
class Evidence:
    id: str
    fact: Fact
    document_id: str
    content_sha256: str
    known_on: str
    availability_basis: str
    recorded_at: str
    def as_dict(self):
        return {'id':self.id, **self.fact.row(), 'document_id':self.document_id,'content_sha256':self.content_sha256,
                'known_on':self.known_on,'availability_basis':self.availability_basis,'recorded_at':self.recorded_at}

class EvidenceStore:
    def __init__(self,path):
        self.conn=sqlite3.connect(path,timeout=10)
        self.conn.row_factory=sqlite3.Row
        self.conn.execute('PRAGMA foreign_keys=ON')
        self.conn.execute('PRAGMA busy_timeout=10000')
        version=self.conn.execute('PRAGMA user_version').fetchone()[0]
        if version not in (0,SCHEMA_VERSION):
            self.conn.close(); raise ValueError('UNSUPPORTED_STORE_VERSION')
        self.conn.executescript('''
        CREATE TABLE IF NOT EXISTS documents(
            id TEXT PRIMARY KEY, source_file TEXT NOT NULL, content_sha256 TEXT NOT NULL,
            disposition TEXT NOT NULL CHECK(disposition IN ('read','refused')),
            reason TEXT NOT NULL, recorded_at TEXT NOT NULL, row_count INTEGER NOT NULL,
            available_on TEXT NOT NULL, availability_basis TEXT NOT NULL,
            manifest_hash TEXT NOT NULL, UNIQUE(source_file,content_sha256));
        CREATE TABLE IF NOT EXISTS assertions(
            id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES documents(id),
            fact_key TEXT NOT NULL, known_on TEXT NOT NULL, availability_basis TEXT NOT NULL,
            payload TEXT NOT NULL, UNIQUE(document_id,id));
        CREATE INDEX IF NOT EXISTS assertions_cutoff ON assertions(known_on,fact_key);
        CREATE INDEX IF NOT EXISTS assertions_key ON assertions(fact_key,known_on);
        CREATE TABLE IF NOT EXISTS corrections(
            id TEXT PRIMARY KEY, old_id TEXT NOT NULL REFERENCES assertions(id),
            new_id TEXT NOT NULL REFERENCES assertions(id), evidence_id TEXT NOT NULL REFERENCES assertions(id),
            effective_on TEXT NOT NULL, known_on TEXT NOT NULL, rationale TEXT NOT NULL);
        ''')
        self.conn.execute(f'PRAGMA user_version={SCHEMA_VERSION}')
        self.conn.commit()
    def __enter__(self): return self
    def __exit__(self,*args): self.close()
    def close(self): self.conn.close()

    def add_document(self,source,content_hash,facts,available_on,basis,*,per_statement=False,reason=''):
        """One atomic immutable document version; statement replay is explicitly opt-in.

        Identical re-import is a no-op; inconsistent re-import requires a fresh
        scenario DB, not silent rewriting of historical availability.
        """
        source_ok(source); iso(available_on); require(basis in BASES,'INVALID_AVAILABILITY_BASIS')
        require(bool(re.fullmatch('[a-f0-9]{64}',content_hash)),'INVALID_HASH')
        facts=list(facts); require(bool(facts)!=bool(reason),'EXPECTED_FACTS_OR_REFUSAL')
        require(not per_statement or basis=='statement_proxy','INVALID_STATEMENT_MODE')
        did=digest([source,content_hash]); rows=[]
        for f in facts:
            f.validate(); require(f.source_file==source,'SOURCE_MISMATCH')
            known=iso(f.stated_on) if per_statement else available_on
            require(not f.stated_on or known>=f.stated_on,'AVAILABILITY_BEFORE_STATEMENT')
            require(not per_statement or known<=available_on,'STATEMENT_AFTER_SNAPSHOT')
            payload=f.row(); aid=digest([did,payload]); rows.append((aid,did,f.fact,known,basis,json.dumps(payload,ensure_ascii=False,sort_keys=True)))
        require(len({r[0] for r in rows})==len(rows),'DUPLICATE_ASSERTION_LOCATOR')
        manifest=digest([available_on,basis,per_statement,reason,sorted(rows)])
        with self.conn:
            self.conn.execute('BEGIN IMMEDIATE')
            prior=self.conn.execute('SELECT manifest_hash FROM documents WHERE id=?',(did,)).fetchone()
            if prior:
                require(prior[0]==manifest,'IMMUTABLE_DOCUMENT_VERSION_MISMATCH'); return 0
            self.conn.execute('INSERT INTO documents VALUES (?,?,?,?,?,?,?,?,?,?)',
                (did,source,content_hash,'refused' if reason else 'read',reason,datetime.now(timezone.utc).isoformat(),len(rows),available_on,basis,manifest))
            self.conn.executemany('INSERT INTO assertions VALUES (?,?,?,?,?,?)',rows)
        return len(rows)

    def visible(self,known_as_of,key=None):
        iso(known_as_of)
        sql='''SELECT a.*,d.content_sha256,d.recorded_at FROM assertions a JOIN documents d ON d.id=a.document_id WHERE a.known_on<=?'''
        args=[known_as_of]
        if key is not None: sql+=' AND a.fact_key=?'; args.append(key)
        sql+=' ORDER BY a.known_on,a.fact_key,a.id'
        return [Evidence(r['id'],Fact(**json.loads(r['payload'])),r['document_id'],r['content_sha256'],r['known_on'],r['availability_basis'],r['recorded_at']) for r in self.conn.execute(sql,args)]

    def corrections(self,known_as_of):
        return [dict(r) for r in self.conn.execute('SELECT * FROM corrections WHERE known_on<=? ORDER BY id',(iso(known_as_of),))]

    def record_reviewed_correction(self,old_id,new_id,evidence_id,effective_on,known_on,rationale):
        """Record an explicitly human-reviewed, independently evidenced correction.

        The old assertion, proposed replacement and corroborating evidence must
        be three distinct assertions. The corroboration must come from a third
        document, support the same key/value/unit and cover the effective date.
        This API records a review decision; it does not infer legal authority.
        Earlier knowledge cutoffs remain unchanged.
        """
        iso(effective_on); iso(known_on); require(known_on>=effective_on,'CORRECTION_KNOWN_BEFORE_EFFECTIVE')
        require(bool(rationale and rationale.strip()),'MISSING_REVIEW_RATIONALE')
        visible={x.id:x for x in self.visible(known_on)}
        ids={old_id,new_id,evidence_id}
        require(len(ids)==3,'CORRECTION_REQUIRES_THREE_ASSERTIONS')
        require(ids<=visible.keys(),'CORRECTION_EVIDENCE_NOT_VISIBLE')
        old_e,new_e,proof_e=(visible[i] for i in (old_id,new_id,evidence_id))
        old,new,proof=old_e.fact,new_e.fact,proof_e.fact
        require(old.fact==new.fact and old.unit==new.unit,'CORRECTION_SCOPE_MISMATCH')
        require(proof.fact==new.fact and proof.unit==new.unit and proof.value==new.value,'CORRECTION_PROOF_MISMATCH')
        require(proof_e.document_id not in {old_e.document_id,new_e.document_id} and proof_e.fact.source_file not in {old_e.fact.source_file,new_e.fact.source_file} and proof_e.content_sha256 not in {old_e.content_sha256,new_e.content_sha256},'CORRECTION_PROOF_NOT_INDEPENDENT')
        require(new.status in ('documented','actual','remote_read','reported'),'UNSUPPORTED_REPLACEMENT_EVIDENCE')
        require(proof.status in ('documented','actual','remote_read'),'UNSUPPORTED_CORROBORATING_EVIDENCE')
        require(old.period_start and new.period_start and old.period_start<=effective_on and new.period_start<=effective_on and (not old.period_end or effective_on<=old.period_end) and (not new.period_end or effective_on<=new.period_end),'CORRECTION_INTERVAL_MISMATCH')
        require(proof.period_start and proof.period_start<=effective_on and (not proof.period_end or effective_on<=proof.period_end),'CORRECTION_PROOF_INTERVAL_MISMATCH')
        # Only a single replacement per old assertion; no cycles or branching.
        cid=digest([old_id,new_id,evidence_id,effective_on,known_on,rationale]);
        with self.conn:
            self.conn.execute('BEGIN IMMEDIATE')
            allrows=self.conn.execute('SELECT * FROM corrections').fetchall()
            if any(r['id']==cid for r in allrows): return cid
            require(not any(r['old_id']==old_id for r in allrows),'CORRECTION_ALREADY_EXISTS')
            graph={r['old_id']:r['new_id'] for r in allrows}; cursor=new_id
            while cursor in graph:
                cursor=graph[cursor]; require(cursor!=old_id,'CORRECTION_CYCLE')
            self.conn.execute('INSERT INTO corrections VALUES (?,?,?,?,?,?,?)',(cid,old_id,new_id,evidence_id,effective_on,known_on,rationale))
        return cid

    def stats(self):
        return {t:self.conn.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in ('documents','assertions','corrections')}
