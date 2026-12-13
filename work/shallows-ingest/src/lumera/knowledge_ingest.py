"""Separate knowledge ingestion, before Phase 3's snapshot-only projections."""
import hashlib
from pathlib import Path
from datetime import datetime, timezone
from .contracts import require, Refusal
from .pipeline import route, MAX_BYTES
from .adapters import chat
from .store import iso, BASES
import logging

def file_hash(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle,"sha256").hexdigest()

def build(store,root,schedule=None):
    root=Path(root).resolve(); require(root.is_dir(),'INPUT_NOT_DIRECTORY')
    require(not any(p.is_symlink() for p in root.rglob('*')),'SYMLINK_IN_INPUT')
    files=sorted(p for p in root.rglob('*') if p.is_file())
    # Never place the DB or generated output in the source directory.
    for r in store.conn.execute('PRAGMA database_list'):
        if r[2]: require(not Path(r[2]).resolve().is_relative_to(root),'STORE_INSIDE_INPUT')
    names={p.relative_to(root).as_posix() for p in files}
    if schedule is not None:
        require(set(schedule)==names,'SCHEDULE_MUST_MATCH_INPUT_FILES')
        for entry in schedule.values():
            require(set(entry)<= {'available_on','basis','per_statement'} and {'available_on','basis'}<=set(entry),'INVALID_SCHEDULE_ENTRY')
            iso(entry['available_on']); require(entry['basis'] in BASES,'INVALID_AVAILABILITY_BASIS')
            require(type(entry.get('per_statement',False)) is bool,'INVALID_STATEMENT_MODE')
    results=[]
    for p in files:
        source=p.relative_to(root).as_posix(); entry=(schedule[source] if schedule is not None else {'available_on':datetime.now(timezone.utc).date().isoformat(),'basis':'observed_ingestion'})
        per_statement=entry.get('per_statement',False)
        require(not per_statement or (p.suffix.lower()=='.txt' and entry['basis']=='statement_proxy'),'INVALID_STATEMENT_MODE')
        # Hash exact input bytes; verify no change between hashing and parsing.
        h=file_hash(p); reason=''
        if schedule is None:
            prior=store.conn.execute('SELECT available_on,availability_basis FROM documents WHERE source_file=? AND content_sha256=?',(source,h)).fetchone()
            if prior and prior['availability_basis']=='observed_ingestion':
                entry={'available_on':prior['available_on'],'basis':prior['availability_basis']}
        try:
            require(p.stat().st_size<=MAX_BYTES,"FILE_SIZE_LIMIT")
            fs=chat.parse(p,source,causal=True) if p.suffix.lower()=='.txt' else route(p,source)
            require(bool(fs),'NO_FACTS'); [f.validate() for f in fs]
        except Exception as e:
            logging.getLogger(__name__).debug("Refused %s",source,exc_info=True)
            fs=[]; reason=' '.join(str(e).split())[:500] or type(e).__name__
        require(file_hash(p)==h,'SOURCE_CHANGED_DURING_READ')
        count=store.add_document(source,h,fs,entry['available_on'],entry['basis'],per_statement=per_statement,reason=reason)
        results.append({'source_file':source,'disposition':'refused' if reason else 'read','reason':reason,'assertions':len(fs),'inserted':count})
    return results
