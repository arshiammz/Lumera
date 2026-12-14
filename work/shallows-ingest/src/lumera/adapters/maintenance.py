"""Maintenance report extraction from explicit section/row grammar."""
import re, calendar
from datetime import date
from ..contracts import Emitter, require, day, key, number
DATE=r'(?:\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{2}-\d{2})'
ASSET=r'(?:Hot[- ]water tank|Filler [A-Z](?: and [A-Z])?|Chiller \d+|RO unit|Compressor \d+|Pump \d+)'
ACTION=r'(?:Timer set|New valves fitted|Reset,|Leak repaired|CIP\b|Membranes due|Replaced\b|Repaired\b|Inspected\b|Checked\b|Awaiting\b)'
def short_date(s,report):
    if len(s.split('/'))==2:
        d=day(s+'/'+report[:4]); require(abs((date.fromisoformat(d)-date.fromisoformat(report)).days)<185,'AMBIGUOUS_SHORT_DATE'); return d
    return day(s)
def parse_pages(pages,source):
    require(pages and 'maintenance and energy report' in pages[0].lower(),'UNKNOWN_PDF_LAYOUT')
    # Printed page counters, when legible, must match the physical PDF sequence.
    for i, page in enumerate(pages, 1):
        for counter in re.finditer(r'^\s*page\s+(\d+)\s+of\s+(\d+)\s*$', page, re.I | re.M):
            require(int(counter[1])==i and int(counter[2])==len(pages),'INCOMPLETE_OR_REORDERED_REPORT')
    t=pages[0]; author=re.search(r'Prepared by:\s*([^,\n]+)',t,re.I); when=re.search(r'Report date:\s*('+DATE+r')',t,re.I); require(author and when,'MISSING_REPORT_METADATA'); report=day(when[1]); by=author[1].strip(); out=Emitter(source)
    def m(k,v,u='',d='',loc='',st='documented',end=None): return out.add(k,v,u,d,d if end is None else end,st,loc,by,report)
    # Row text is split on the explicit asset and action vocabularies, not row number.
    workorders=0
    for p,t in enumerate(pages,1):
        rows=[s.strip() for s in t.splitlines() if re.match(r'^\s*WO+[-–]',s,re.I)]
        for row in rows:
            # OCR table-rule artifacts and joined tokens; no numeric substitution.
            row=re.sub(r'^WO+[-–]','WO-',row,flags=re.I)
            row=re.sub(r'\bROunit\b','RO unit',row,flags=re.I)
            row=re.sub(r'\b([A-Z])and([A-Z])\b',r'\1 and \2',row)
            row=re.sub(r'(?<=\s)[_=—–‘’]+(?=\s)',' ',row)
            match=re.fullmatch(r'(WO[-–][\w-]+)\s*(?:[—–=]\s*)?('+DATE+r')\s+('+ASSET+r')\s+(.+?)\s+('+ACTION+r'.*?)\s+(Closed\s+'+DATE+r'|Open)',row,re.I); require(match,'UNSUPPORTED_WORK_ORDER_ROW: '+row[:100]); workorders+=1
            wo,opened,asset,fault,action,status=match.groups(); fault=fault[:1].upper()+fault[1:] if fault else fault; opened=day(opened); k='maintenance.work_order.'+key(wo); loc=f'p{p} §1 {wo}'
            m(k+'.opened_on',opened,d=opened,loc=loc+' Opened'); m(k+'.asset',asset,d=opened,loc=loc+' Asset'); m(k+'.fault',fault,d=opened,loc=loc+' Fault'); closed=status.lower().startswith('closed'); m(k+'.status','closed' if closed else 'open',d=report,loc=loc+' Status (report snapshot)')
            if closed:
                cd=day(status.split()[-1]); require(opened<=cd<=report,'WORK_ORDER_DATE_MISMATCH'); m(k+'.closed_on',cd,d=cd,loc=loc+' Status (closure date)')
            ad=re.search(r'\b(\d{1,2}/\d{1,2}(?:/\d{4})?)\b',action); adate=short_date(ad[1],report) if ad else ''
            if re.match(r'Membranes due',action,re.I): require(adate,'MISSING_PLANNED_DATE'); m('equipment.ro.membrane_delivery_due',adate,d=adate,loc=loc+' Action',st='planned')
            else:
                clean=re.sub(r'\s*\b\d{1,2}/\d{1,2}(?:/\d{4})?\b','',action).strip(); m(k+'.action',clean,d=adate,loc=loc+' Action')
            n=re.search(r'speed\s+(\d+(?:\.\d+)?)%',fault,re.I)
            if n and asset.lower().startswith('filler'):
                for l in re.findall(r'\b[A-Z]\b',asset): m('equipment.filler.'+l.lower()+'.speed',number(n[1]),'%',opened,loc+' Fault')
            n=re.search(r'(\d+(?:\.\d+)?)%',fault)
            if n and asset.lower().startswith('chiller'): m('equipment.chiller.'+asset.split()[-1]+'.performance',number(n[1]),'%',opened,loc+' Fault')
            n=re.search(r'Permeate\s+(\d+(?:\.\d+)?)\s*m3/h',fault,re.I)
            if n and asset.lower()=='ro unit': m('equipment.ro.permeate_flow.observed',number(n[1]),'m3/h',opened,loc+' Fault')
        # For recognized measurements refuse if an anchored row is not fully parsed.
        for line in t.splitlines():
            line=line.strip(); loc=f'p{p} §2 Measurements '
            if line.lower().startswith('ro permeate flow'):
                n=re.fullmatch(r'RO permeate flow,?\s*(normal|'+DATE+r')\s+(\d+(?:\.\d+)?)\s*m[3³]/h',line,re.I); require(n,'UNREADABLE_MEASUREMENT: '+line); nominal=n[1].lower()=='normal'; m('equipment.ro.permeate_flow.'+('nominal' if nominal else 'observed'),number(n[2]),'m3/h','' if nominal else day(n[1]),loc+line)
            if line.lower().startswith('glycol supply setpoint'):
                n=re.search(r'(-?\d+(?:\.\d+)?)\s*°\s*C',line,re.I); require(n,'UNREADABLE_GLYCOL'); m('equipment.glycol.supply_setpoint',number(n[1]),'degC',loc=loc+line)
            if line.lower().startswith('cold store,'):
                n=re.search(r'('+DATE+r')\s+(\d\d:\d\d)\s+(\d+(?:\.\d+)?)\s*°\s*C',line,re.I); require(n,'UNREADABLE_COLD_STORE'); m('equipment.cold_store.temperature',number(n[3]),'degC',day(n[1]),loc+line)
        n=re.search(r'Cooling job of\s+('+DATE+r'):\s*glycol supply setpoint changed from\s+(-?\d+(?:\.\d+)?)\s*°\s*C\s+to\s+(-?\d+(?:\.\d+)?)\s*°\s*C',t,re.I)
        if n:
            d=day(n[1]); loc=f'p{p} §3 Cooling job of {n[1]}'; m('equipment.glycol.supply_setpoint.previous',number(n[2]),'degC',d,loc); m('equipment.glycol.supply_setpoint',number(n[3]),'degC',d,loc,end='')
            if re.search(r'chiller bypass valve repaired',t,re.I): m('equipment.chiller.bypass_valve.repair','repaired',d=d,loc=loc)
        n=re.search(r'Saving from the cooling job:\s*(.+?)(?:\n|$)',t,re.I)
        if n: m('energy.cooling.saving_claim',re.sub(r' cooling energy\s*$','',n[1]).strip(),loc=f'p{p} §3 Saving from cooling job; '+('assistant pilot report' if 'assistant pilot report' in t.lower() else 'basis unverified'),st='unverified_claim')
        n=re.search(r'Electricity,\s*([A-Za-z]+\s+\d{4}):\s*([\d,]+)\s*kWh on the bill',t,re.I)
        if n:
            d=date.fromisoformat(day('1 '+n[1])); end=d.replace(day=calendar.monthrange(d.year,d.month)[1]); m('electricity.total_consumption',number(n[2],'us'),'kWh',d.isoformat(),f'p{p} §3 Electricity, {n[1]}',end=end.isoformat())
        n=re.search(r'Tank timer checked again\s+(\d{1,2}/\d{1,2}(?:/\d{4})?)\.\s*It is (off|on)',t,re.I)
        if n: m('equipment.hot_water_tank.sunday_timer',n[2].lower(),d=short_date(n[1],report),loc=f'p{p} handwritten note; Tank timer checked again {n[1]}')
        # An energy notes page without recognizable evidence is a material failure.
        if 'energy notes' in t.lower(): require(any(f.source_place.startswith(f'p{p} §3') for f in out.facts),'UNREADABLE_ENERGY_NOTES')
        if p>1: require(any(f.source_place.startswith(f'p{p} ') for f in out.facts),'UNSUPPORTED_REPORT_PAGE: '+str(p))
    require(workorders,'MISSING_WORK_ORDERS'); return out.facts
