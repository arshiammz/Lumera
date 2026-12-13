#!/usr/bin/env python3
"""Location alignment audit vs frozen gold and direct structured source checks.
Not independent semantic annotation or a claim that every cited phrase is true.
"""
import argparse,re,csv
from collections import defaultdict,Counter
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.utils.cell import range_boundaries, get_column_letter
from evaluate import load,signature
from evaluate_reliability import csvwrite,dump,read_erp,WORK

def audit(src,predicted):
    index=defaultdict(list)
    for g in load(WORK/'shore-facts.csv'):index[signature(g)].append(g)
    raw=read_erp(src);erp=[dict(zip(raw[0],row)) for row in raw[1:]];chat=(src/'shift-leads-group-chat.txt').read_text(encoding='utf-8-sig').splitlines();wb=load_workbook(src/'Halvorsen_price_list_2026.xlsx',data_only=True);result=[]
    for r in load(predicted):
        if r['fact']=='file':continue
        rr=r.copy()
        # Align the two previously documented scope differences only for location audit.
        if r['fact']=='electricity.total_consumption' and r['source_file'].endswith('.pdf'):rr['fact']='electricity.meter.el-7730-1182.total_consumption'
        if r['fact']=='inventory.cover_policy.acknowledgement':rr['fact']='inventory.cover_policy.owner_endorsement'
        choices=index[signature(rr)];s=r['source_file'];loc=r['source_place'];g=None;checks=[];basis=''
        if s.endswith('.csv'):
            def rownum(p):return int(re.match(r'row (\d+)',p)[1])
            row=rownum(loc);g=next((x for x in choices if rownum(x['source_place'])==row),None);raw=erp[row-2]
            if r['fact'].endswith('.packed_quantity'):
                expected=f"production.line.{raw['Line'].lower()}.sku.{raw['Material'].lower()}.order.{raw['Prod. order'].lower()}.batch.{raw['Plant batch'].lower()}.packed_quantity";dt=raw['Posting date'];dt=datetime.strptime(dt,'%d/%m/%Y').date().isoformat() if '/' in dt else dt
                checks=[r['fact']==expected,Decimal(r['value'])==Decimal(raw['Qty'].replace(',','.')),r['period_start']==dt==r['period_end'],r['stated_by']==raw['Entered by'],r['unit']==raw['UoM']];basis='raw ERP identity/value/date/unit/actor + gold row'
            else:checks=[r['value']==raw['Material description'],r['fact']==f"production.sku.{raw['Material'].lower()}.description",r['stated_by']==raw['Entered by']];basis='raw ERP description/actor + gold row'
        elif s.endswith('.txt'):
            anchor=re.match(r'line (\d+); (\S+) (\d+:\d+)',loc);row=int(anchor[1]);g=next((x for x in choices if x['source_place'].startswith(f'line {row}; {anchor[2]} {anchor[3]}')),None);raw=chat[row-1];checks=[raw.startswith(f'{anchor[2]}, {anchor[3]}'),not r['stated_by'] or r['stated_by'] in raw];basis='raw message line/time/actor + gold message; not independent semantic score'
        elif s.endswith('.xlsx'):
            sheet,coords=loc.split('!',1);sh=wb[sheet];g=next((x for x in choices if x['source_place'].startswith(sheet+'!')),None);cells=re.findall(r'\b[A-Z]+\d+\b',coords);checks=[bool(cells),all(sh[c].value is not None or any(c in m for m in sh.merged_cells.ranges) for c in cells)];basis='raw workbook cells + gold sheet; direct data cell check where applicable'
            if r['fact'].endswith('.unit_price'):
                code=sh[cells[0]].value;v=sh[cells[2]].value;checks += [r['fact'].endswith('.'+str(code).lower()+'.unit_price'),abs(Decimal(str(v))-Decimal(r['value']))<Decimal('0.000000001')]
                if 'merged' in coords:checks += [any(cells[2] in m and cells[3] in m for m in sh.merged_cells.ranges)]
            elif r['fact'].endswith(('.lead_time','.minimum_order')):checks += [Decimal(str(sh[cells[0]].value).replace(',',''))==Decimal(r['value'])]
            elif r['fact'].endswith('.description'):checks += [str(sh[cells[0]].value)==r['value']]
            if g:
                expected=set(re.findall(r'\b[A-Z]+\d+\b',g['source_place'].split('!',1)[1]))
                for span in re.findall(r'\b[A-Z]+\d+:[A-Z]+\d+\b',g['source_place']):
                    c1,r1,c2,r2=range_boundaries(span);expected.update(f'{get_column_letter(c)}{i}' for c in range(c1,c2+1) for i in range(r1,r2+1))
                checks += [bool(set(cells)&expected)]
        else:
            page=re.match(r'p\d+',loc)[0];section=re.search(r'§[123]|handwritten',loc);work_order=re.search(r'WO-[\w-]+',loc)
            g=next((x for x in choices if x['source_place'].startswith(page+' ') and (not section or section[0] in x['source_place']) and (not work_order or work_order[0] in x['source_place'])),None);checks=[page in ('p1','p2'),page=='p1' or s.endswith('.pdf')];basis='gold page/section anchor; separate manual visual critical check'
            if s.endswith('.pdf') and g:
                a=re.search(r'WO-[\w-]+|§[123]|handwritten',loc);b=re.search(r'WO-[\w-]+|§[123]|handwritten',g['source_place']);checks += [bool(a and b and a[0]==b[0])]
                if 'WO-' in loc:checks += [re.search(r'WO-[\w-]+',loc)[0] in g['source_place']]
        result.append({'source_file':s,'fact':r['fact'],'value':r['value'],'actual_locator':loc,'reference_locator':g['source_place'] if g else '', 'basis':basis,'passed':bool(g and all(checks))})
    wb.close();return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('predicted',type=Path);p.add_argument('output',type=Path);a=p.parse_args();rows=audit(a.source,a.predicted);csvwrite(a.output,rows);result={'total':len(rows),'passed':sum(x['passed'] for x in rows),'by_source':{s:{'total':sum(x['source_file']==s for x in rows),'passed':sum(x['source_file']==s and x['passed'] for x in rows)} for s in sorted({x['source_file'] for x in rows})},'scope':'locator alignment vs frozen reference, direct ERP/cell/time checks; not independent semantic provenance accuracy'};dump(a.output.with_suffix('.json'),result);print(result)
