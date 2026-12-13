#!/usr/bin/env python3
"""Assessment entrypoint: python ingest.py INPUT_FOLDER OUTPUT.csv."""
import argparse, logging, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from lumera.pipeline import ingest

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('input_folder'); parser.add_argument('output_csv'); parser.add_argument('--verbose',action='store_true'); a=parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO,format='%(levelname)s %(message)s')
    try: ingest(a.input_folder,a.output_csv)
    except (OSError,ValueError) as e: logging.error('%s',e); return 1
    return 0
if __name__=='__main__': raise SystemExit(main())
