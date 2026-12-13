#!/usr/bin/env python3
"""Manual visual transcription of selected high-impact fields from the two bill images
and both maintenance pages, compared to machine output. This is AI-assisted review,
not a second independent human annotation. Never imported by ingestion.
"""
import argparse,csv
from decimal import Decimal,InvalidOperation
from pathlib import Path
from evaluate import load
from evaluate_reliability import csvwrite,dump

def audit(path):
    rows=load(path);expected=[]
    def add(source,key,value,unit,status,start,end,stated,anchor):expected.append(dict(source_file=source,fact=key,value=str(value),unit=unit,status=status,period_start=start,period_end=end,stated_on=stated,anchor=anchor))
    for src,id,start,end,issue,due,days,typ,previous,current,qty,dem,charges,total in [
        ('IMG_4471.jpg','26-110-0412','2026-10-01','2026-10-31','2026-11-05','2026-11-26',31,'actual',(6104552,1337908),(6404360,1406759),(299808,68851),985,('41373.50','6058.89','434.00','8372.50'),'56238.89'),
        ('IMG_4502.jpg','26-120-0388','2026-11-01','2026-11-30','2026-12-03','2026-12-24',30,'estimated',(6404360,1406759),(6697960,1475659),(293600,68900),936,('40516.80','6063.20','420.00','7956.00'),'54956.00')]:
        p='electricity.meter.el-7730-1182';b=p+'.bill.'+id
        for i,k in enumerate(('day','night')):
            add(src,b+'.'+k+'.previous_register',previous[i],'kWh','documented',start,end,issue,'p1 Meter readings '+k)
            add(src,b+'.'+k+'.current_register',current[i],'kWh',typ,end,end,issue,'p1 Meter readings '+k)
            add(src,p+'.'+k+'.consumption',qty[i],'kWh',typ,start,end,issue,'p1 Charges '+k+' energy')
            add(src,b+'.'+k+'.tariff',('0.138','0.088')[i],'USD/kWh','documented',start,end,issue,'p1 Charges '+k+' energy rate')
            add(src,b+'.'+k+'.charge',charges[i],'USD','documented',start,end,issue,'p1 Charges '+k+' energy amount')
        add(src,p+'.maximum_demand',dem,'kW','remote_read',start,end,issue,'p1 Meter readings Maximum demand')
        for k,r,u,c in [('standing','14','USD/day',charges[2]),('demand','8.5','USD/kW',charges[3])]:
            add(src,b+'.'+k+'.tariff',r,u,'documented',start,end,issue,'p1 Charges '+k+' rate');add(src,b+'.'+k+'.charge',c,'USD','documented',start,end,issue,'p1 Charges '+k+' amount')
        add(src,b+'.billing_days',days,'day','documented',start,end,issue,'p1 Billing period');add(src,b+'.total_due',total,'USD','documented',start,end,issue,'p1 Total due');add(src,b+'.payment_due_date',due,'','planned',due,due,issue,'p1 Please pay by');add(src,b+'.payment_terms',21,'day','documented',start,end,issue,'p1 Please pay by');add(src,b+'.previous_balance','0','USD','documented',issue,issue,issue,'p1 Previous balance')
    src='scan_20261130_0912.pdf';issue='2026-11-30'
    for k,status in [('wo-2610-07','closed'),('wo-2611-01','closed'),('wo-2611-02','closed'),('wo-2611-03','closed'),('wo-2611-04','open'),('wo-2611-05','open')]:add(src,'maintenance.work_order.'+k+'.status',status,'','documented',issue,issue,issue,'p1 §1 '+k.upper())
    for d,v in [('2026-11-16','2.5'),('2026-11-23','2.3')]:add(src,'equipment.ro.permeate_flow.observed',v,'m3/h','documented',d,d,issue,'p1 §2 Measurements')
    add(src,'equipment.ro.permeate_flow.nominal','14','m3/h','documented','','',issue,'p1 §2 Measurements');add(src,'equipment.cold_store.temperature','4.9','degC','documented','2026-11-12','2026-11-12',issue,'p1 §2 Measurements');add(src,'equipment.ro.membrane_delivery_due','2026-12-04','','planned','2026-12-04','2026-12-04',issue,'p1 §1 WO-2611-05');add(src,'equipment.glycol.supply_setpoint.previous','-2','degC','documented','2026-07-20','2026-07-20',issue,'p2 §3 Cooling job');add(src,'equipment.glycol.supply_setpoint','-1','degC','documented','2026-07-20','',issue,'p2 §3 Cooling job');add(src,'electricity.total_consumption','368659','kWh','documented','2026-10-01','2026-10-31',issue,'p2 §3 Electricity');add(src,'energy.cooling.saving_claim','about one third less','','unverified_claim','','',issue,'p2 §3 Saving');add(src,'equipment.hot_water_tank.sunday_timer','off','','documented','2026-11-16','2026-11-16',issue,'p2 handwritten note')
    def same(a,b):
        try:return Decimal(a)==Decimal(b)
        except InvalidOperation:return a==b
    output=[]
    for e in expected:
        match=[r for r in rows if all(r[k]==e[k] for k in e if k not in ('value','anchor')) and same(r['value'],e['value']) and r['source_place'].casefold().startswith(e['anchor'].casefold())];output.append(e|{'passed':bool(match),'actual_locator':match[0]['source_place'] if match else ''})
    return output
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('predicted',type=Path);p.add_argument('output',type=Path);a=p.parse_args();rows=audit(a.predicted);csvwrite(a.output,rows);result={'passed':sum(x['passed'] for x in rows),'total':len(rows),'scope':'AI-assisted visual transcription of selected source fields; value/unit/status/period/stated date/anchor jointly checked'};dump(a.output.with_suffix('.json'),result);print(result)
