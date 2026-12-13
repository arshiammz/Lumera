#!/usr/bin/env python3
"""Run physical weekly replay into a new output directory; no network or gold."""
import argparse
import json
import logging
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from lumera.replay import replay

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input_folder',type=Path); p.add_argument('output_folder',type=Path)
    p.add_argument('--schedule',required=True,type=Path); p.add_argument('--mode',choices=['compact','raw'],default='compact')
    p.add_argument('--scenario',default='baseline'); p.add_argument('--start'); p.add_argument('--end')
    a=p.parse_args(); logging.basicConfig(level=logging.INFO,format='%(levelname)s %(message)s')
    _,meta=replay(a.input_folder,json.loads(a.schedule.read_text()),a.output_folder,mode=a.mode,scenario=a.scenario,start=a.start,end=a.end)
    print(json.dumps(meta,indent=2))

if __name__=='__main__': main()
