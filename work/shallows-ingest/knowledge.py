#!/usr/bin/env python3
"""Optional Phase 4 CLI. The official ingest.py interface remains unchanged."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from lumera.store import EvidenceStore
from lumera.knowledge_ingest import build
from lumera.query import QueryEngine

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    b=sub.add_parser('build'); b.add_argument('input_folder'); b.add_argument('db'); b.add_argument('--schedule',type=Path)
    for name in ('fact','bill','packed','domain','graph','history'):
        q=sub.add_parser(name); q.add_argument('db'); q.add_argument('--known-as-of',required=True)
        if name in ('fact','history'): q.add_argument('key')
        if name=='domain': q.add_argument('topic')
        if name in ('fact','domain'): q.add_argument('--valid-at',required=True)
        if name=='fact': q.add_argument('--last-known',action='store_true')
        if name in ('bill','packed'): q.add_argument('--start',required=True); q.add_argument('--end',required=True)
        if name=='bill': q.add_argument('--payment',action='store_true')
        if name=='packed': q.add_argument('--line'); q.add_argument('--sku')
    a=p.parse_args(argv)
    try:
        db=Path(a.db)
        if a.command=='build':
            if db.resolve().is_relative_to(Path(a.input_folder).resolve()): raise ValueError('STORE_INSIDE_INPUT')
        elif not db.is_file(): raise ValueError('STORE_NOT_FOUND')
        with EvidenceStore(db) as s:
            q=QueryEngine(s)
            if a.command=='build': data={'files':build(s,a.input_folder,json.loads(a.schedule.read_text()) if a.schedule else None),'store':s.stats()}
            elif a.command=='fact': data=q.fact(a.key,a.valid_at,a.known_as_of,last_known=a.last_known)
            elif a.command=='bill': data=q.bill(a.start,a.end,a.known_as_of,payment=a.payment)
            elif a.command=='packed': data=q.packed(a.start,a.end,a.known_as_of,line=a.line,sku=a.sku)
            elif a.command=='domain': data=q.domain(a.topic,a.valid_at,a.known_as_of)
            elif a.command=='graph': data=q.graph(a.known_as_of)
            else: data={'known_as_of':a.known_as_of,'assertions':[e.as_dict() for e in s.visible(a.known_as_of,a.key)]}
        print(json.dumps(data,ensure_ascii=False,indent=2)); return 0
    except (OSError,ValueError,TypeError,KeyError) as e:
        print(f'ERROR: {e}',file=sys.stderr); return 1
if __name__=='__main__': raise SystemExit(main())
