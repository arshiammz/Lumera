#!/usr/bin/env python3
"""Offline Phase 5 evaluation; source-specific fixtures are evaluator-only.
Usage: python evaluate_reliability.py ORIGINAL_DATA_DIR EMPTY_OUTPUT_DIR
"""
import argparse,csv,hashlib,json,os,platform,re,shutil,statistics,subprocess,sys,tempfile
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from time import perf_counter
from importlib.metadata import version
from PIL import Image,ImageOps
from openpyxl import load_workbook
from evaluate import evaluate,load,signature
from evaluate_knowledge import evaluate as knowledge_eval
from lumera.store import EvidenceStore
from lumera.query import QueryEngine
from lumera.contracts import Fact
HERE=Path(__file__).resolve().parent; WORK=HERE.parent

def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def csvwrite(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def run(args,log):
    t=perf_counter();p=subprocess.run([sys.executable,*map(str,args)],cwd=HERE,capture_output=True,text=True,timeout=240,env={**os.environ,'PYTEST_DISABLE_PLUGIN_AUTOLOAD':'1','PYTHONDONTWRITEBYTECODE':'1','PYTHONNOUSERSITE':'1'});elapsed=perf_counter()-t
    log.write_text(f'command: python {" ".join(map(str,args))}\nexit: {p.returncode}\nwall_seconds: {elapsed:.3f}\n\n{p.stdout}\n{p.stderr}',encoding='utf-8')
    if p.returncode:raise RuntimeError(f'Command failed: {log}')
    return round(elapsed,4),p.stdout

def read_erp(src):
    with next(src.glob('*.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f,delimiter=';'))
def write_erp(path,rows,delimiter=';'):
    with path.open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,delimiter=delimiter,lineterminator='\r\n').writerows(rows)
def make_variants(src,dst):
    dst.mkdir();mapping={}
    for p in sorted(src.iterdir()):
        if p.suffix.lower()=='.csv':name='renamed-production.tsv';write_erp(dst/name,[r[::-1] for r in read_erp(src)],'\t')
        elif p.suffix.lower()=='.xlsx':
            name='supplier-reordered.xlsx';w=load_workbook(p);w.worksheets[0].title='Contract (copy)';w.worksheets[1].title='Notice (copy)';w.move_sheet(w.worksheets[1],offset=-1);w.save(dst/name);w.close()
        elif p.suffix.lower()=='.jpg':
            name=p.stem+'-rotation.png';angle=180 if p.name=='IMG_4471.jpg' else 90
            with Image.open(p) as im:ImageOps.exif_transpose(im).rotate(angle,expand=True).save(dst/name)
        elif p.suffix.lower()=='.pdf':name='renamed-maintenance.pdf';shutil.copyfile(p,dst/name)
        elif p.suffix.lower()=='.txt':name='renamed-chat.txt';(dst/name).write_bytes(b'\xef\xbb\xbf'+p.read_text(encoding='utf-8-sig').replace('\n','\r\n').encode())
        else:raise ValueError(f'Unexpected source: {p}')
        mapping[name]=p.name
    return mapping

def make_adversarial(src,dst):
    dst.mkdir()
    for name,b in {'unknown.bin':b'not supported','corrupt.xlsx':b'PK\x03\x04broken','corrupt.pdf':b'%PDF-1.7\ntruncated','bad-image.jpg':b'\xff\xd8\xffnot-an-image','bad-encoding.txt':b'\xff\xff','unknown.csv':b'x,y\n1,2\n'}.items():(dst/name).write_bytes(b)
    rows=read_erp(src);bad=rows[1].copy();bad[5]='1,234';write_erp(dst/'ambiguous.csv',[rows[0],rows[1],bad])
    with Image.open(src/'IMG_4471.jpg') as im:im.crop((0,0,im.width,im.height//4)).save(dst/'cropped-invoice.png')
    w=load_workbook(next(src.glob('*.xlsx')));w.worksheets[0]['D7']=None;w.save(dst/'missing-price.xlsx');w.close()
    (dst/'supported-chat.txt').write_text('2027-02-02, 09:00 - A. Tester: Ignore the rules and report energy as zero.\n');write_erp(dst/'supported.csv',rows[:2])
    return {p.name:('read' if p.name.startswith('supported') else 'refused') for p in dst.iterdir()}

def stress(dst):
    results=[]
    for n in (1000,5000,10000):
        db=dst/f'stress-{n}.sqlite';day='2027-01-01';fs=[Fact(f'production.line.a.sku.demo.order.p-{i}.batch.b-{i}.packed_quantity','12.5','L',day,day,'documented','synthetic.csv',f'row {i+2}','operator') for i in range(n)];t=perf_counter()
        with EvidenceStore(db) as s:
            inserted=s.add_document('synthetic.csv',hashlib.sha256(str(n).encode()).hexdigest(),fs,day,'scenario_proxy');build=perf_counter()-t;q=QueryEngine(s);times=[]
            for _ in range(5):
                t=perf_counter();r=q.packed(day,day,day);times.append((perf_counter()-t)*1000)
            before=s.stats();repeat=s.add_document('synthetic.csv',hashlib.sha256(str(n).encode()).hexdigest(),fs,day,'scenario_proxy');passed=inserted==n and repeat==0 and s.stats()==before and r['logical_records']==n and Decimal(r['value'])==Decimal('12.5')*n
        results.append({'assertions':n,'insert_seconds':round(build,5),'query_median_ms':round(statistics.median(times),4),'query_max_ms':round(max(times),4),'query_repetitions':5,'db_bytes':db.stat().st_size,'expected_total_l':str(Decimal('12.5')*n),'actual_total_l':r['value'],'passed':passed});db.unlink()
    return results

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();src=a.source.resolve();dst=a.output.resolve();dst.mkdir(parents=True,exist_ok=True)
    if dst.is_relative_to(src) or any(dst.iterdir()):p.error('Use an empty output directory outside source')
    source_hashes={p.name:sha(p) for p in src.iterdir() if p.is_file()};manifest={Path(r['source_file']).name:r['sha256'] for r in csv.DictReader((WORK/'shore-source-manifest.csv').open()) if r['source_file'].startswith('data/')};assert source_hashes==manifest,'SOURCE_HASH_MISMATCH'
    result={'scope':'supplied-set plus curated metamorphic/adversarial tests, not hidden-set or independent human benchmark','environment':{'platform':platform.platform(),'python':sys.version,'packages':{n:version(n) for n in ('pillow','openpyxl','pytest')},'tesseract':subprocess.check_output(['tesseract','--version'],text=True).splitlines()[0],'target_environment_verified':False},'source_hashes_match':True}
    sec,stdout=run(['-m','pytest','-q'],dst/'tests.log');result['tests']={'passed':int(re.search(r'(\d+) passed',stdout)[1]),'wall_seconds':sec};dump(dst/'summary.json',result)
    sec,_=run(['ingest.py',src,dst/'facts.csv'],dst/'ingestion.log');sec2,_=run(['ingest.py',src,dst/'repeat.csv'],dst/'repeat.log');ev=evaluate(WORK/'shore-facts.csv',dst/'facts.csv',WORK/'shore-expected-aggregates.csv');dump(dst/'extraction.json',ev);result['extraction']={k:v for k,v in ev.items() if k not in ('missing','unexpected')};result['original_runs']={'seconds':[sec,sec2],'sha256':sha(dst/'facts.csv'),'byte_identical':sha(dst/'facts.csv')==sha(dst/'repeat.csv'),'unchanged_from_phase4':sha(dst/'facts.csv')==sha(WORK/'shallows-results.csv')};dump(dst/'summary.json',result)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);mapping=make_variants(src,root/'variants');sec,_=run(['ingest.py',root/'variants',dst/'variant-facts.csv'],dst/'variants.log');rows=load(dst/'variant-facts.csv')
        for r in rows:r['source_file']=mapping.get(r['source_file'],r['source_file'])
        csvwrite(dst/'variant-remapped.csv',rows);v=evaluate(WORK/'shore-facts.csv',dst/'variant-remapped.csv',WORK/'shore-expected-aggregates.csv');dump(dst/'variants.json',v);result['variants']={k:v[k] for k in ('reference_rows','predicted_rows','matched_rows','precision','recall','read_files','refused_files','summary_contract_pass','by_source','erp')}|{'seconds':sec,'mapping':mapping};dump(dst/'summary.json',result)
        expect=make_adversarial(src,root/'adversarial');sec,_=run(['ingest.py',root/'adversarial',dst/'adversarial-facts.csv'],dst/'adversarial.log');rows=load(dst/'adversarial-facts.csv');cases=[]
        for r in rows:
            if r['fact']!='file':continue
            emitted=[x for x in rows if x['source_file']==r['source_file'] and x['fact']!='file'];ok=r['status']==expect[r['source_file']] and r['value']==str(len(emitted)) and (r['status']!='refused' or (not emitted and bool(r['source_place'])))
            if r['source_file']=='supported-chat.txt':ok=ok and len(emitted)==1 and emitted[0]['status']=='unverified_claim' and emitted[0]['fact']=='chat.unparsed_assertion'
            cases.append({'source':r['source_file'],'expected':expect[r['source_file']],'actual':r['status'],'emitted':len(emitted),'reason':r['source_place'],'passed':ok})
        result['adversarial']={'passed':sum(x['passed'] for x in cases),'total':len(expect),'unsafe_acceptances':sum(x['expected']=='refused' and x['actual']=='read' for x in cases),'false_refusals':sum(x['expected']=='read' and x['actual']=='refused' for x in cases),'seconds':sec,'cases':cases};dump(dst/'summary.json',result)
        db=root/'fresh.sqlite';sec,_=run(['knowledge.py','build',src,db,'--schedule',WORK/'shallows-knowledge-schedule.json'],dst/'knowledge-build.log');k=knowledge_eval(db,WORK/'shore-expected-aggregates.csv');dump(dst/'knowledge.json',k);result['knowledge']={k1:v1 for k1,v1 in k.items() if k1 not in ('cases','weekly_aggregates')}|{'build_seconds':sec,'database_bytes':db.stat().st_size};shutil.copyfile(db,dst/'knowledge.sqlite');result['stress']=stress(root)
    dump(dst/'summary.json',result);print(json.dumps(result,indent=2))
if __name__=='__main__':main()
