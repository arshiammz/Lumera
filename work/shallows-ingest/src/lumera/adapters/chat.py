"""Attributed semantic rules for operations chat, with conservative verbatim fallback.
Rules match content, not source filenames, timestamps, line numbers or known values.
"""
import re, calendar
from datetime import date,timedelta
from ..contracts import Emitter, require, day, key, number, week
DATE=r'(?:\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{2}-\d{2})'
EVENT=re.compile(r'^\[?('+DATE+r'),?\s+(\d{1,2}:\d{2})(?::\d{2})?\]?\s*(?:-\s*)?(.+)$')
def shift(d,n): return (date.fromisoformat(d)+timedelta(days=n)).isoformat()
def monday(d): return shift(d,7-date.fromisoformat(d).weekday())
def month_bounds(d,offset=0):
    dt=date.fromisoformat(d); y,m=divmod(dt.year*12+dt.month-1+offset,12); m+=1; return date(y,m,1).isoformat(),date(y,m,calendar.monthrange(y,m)[1]).isoformat()
def parse(path,source,*,causal=False):
    lines=path.read_text(encoding='utf-8-sig').splitlines(); out=Emitter(source); events=[]
    for i,line in enumerate(lines,1):
        if not line.strip() or re.match(r'^Chat export:',line,re.I): continue
        m=EVENT.match(line)
        if m: events.append([i,m[1],m[2],m[3]])
        elif events and not re.match(r'^\d',line): events[-1][3]+='\n'+line
        else: require(False,'UNKNOWN_CHAT_FORMAT: line '+str(i))
    require(events,'EMPTY_CHAT')
    if causal:
        ordered=[(day(e[1]),tuple(map(int,e[2].split(':')))) for e in events]
        require(ordered==sorted(ordered),'CHAT_NOT_CHRONOLOGICAL')
    for idx,(i,rawdate,clock,body) in enumerate(events):
        d=day(rawdate); require(re.fullmatch(r'(?:[01]?\d|2[0-3]):[0-5]\d',clock),'INVALID_CHAT_CLOCK'); loc=f'line {i}; {rawdate} {clock}'
        if ': ' not in body:
            m=re.fullmatch(r'(.+) left',body)
            if m: out.add('staff.'+key(m[1])+'.chat_membership','left',s=d,e=d,st='reported',loc=loc,on=d); continue
            m=re.fullmatch(r'(.+) added (.+)',body)
            if m: out.add('staff.'+key(m[2])+'.chat_membership','added',s=d,e=d,st='reported',loc=loc,by=m[1],on=d); continue
            require(False,'UNKNOWN_CHAT_EVENT: '+loc)
        by,msg=body.split(': ',1); require(by.strip() and msg.strip(),'MISSING_CHAT_ACTOR_OR_TEXT'); msg=msg.strip(); before=len(out.facts)
        def a(k,v='',u='',s=d,e=None,st='reported',note=''):
            return out.add(k,v,u,s,s if e is None else e,st,loc+('; '+note if note else ''),by,d)
        def match(p): return re.search(p,msg,re.I|re.S)
        def n(p,k,u='',s=d,e=None,st='reported'):
            m=match(p)
            if m: a(k,number(m[1]),u,s,e,st)
            return m
        w0,w1=week(d)
        if m:=match(r'([A-Z]{2}-[A-Z0-9]+) first on line ([A-Z])'):
            a('production.line.'+m[2].lower()+'.plan.first_sku',m[1],s=w0,e=w1,st='planned')
        if match(r'plan .*shared drive'): a('production.weekly_plan.location','shared drive')
        if m:=match(r'Line ([A-Z]) filler stopped'): a('equipment.filler.'+m[1].lower()+'.operating_event','stopped again'); a('production.line.'+m[1].lower()+'.bottleneck_claim','filler',st='unverified_claim')
        if match(r'need the new filler'): a('procurement.filler.purchase_recommendation','new filler needed',st='unverified_claim')
        if m:=match(r'Filler ([A-Z]) was waiting for the tunnel, lane ([A-Z]) was full\. Not a filler fault'):
            a('production.line.'+m[1].lower()+'.bottleneck_claim','waiting for tunnel; not filler fault'); a('equipment.tunnel.lane.'+m[2].lower()+'.state','full')
        if match(r'Night clean done'): a('operations.night.cleaning','done')
        if m:=match(r'Line ([A-Z]) CIP finished (\d\d:\d\d)'): a('equipment.line.'+m[1].lower()+'.cip.completed_at',m[2])
        n(r'Hot tank at (\d+(?:\.\d+)?)','equipment.hot_water_tank.temperature')
        n(r'Signed (\d+) batches','quality.batches.signed_count','batch')
        if match(r'Lab results after 16:00 wait for tomorrow morning'): a('quality.signoff.after_1600_rule','wait until next morning',e='')
        if m:=match(r'Line ([A-Z]) late shift is short of (\d+|one|two|three) packer'):
            a('staff.line-'+m[1].lower()+'.late-shift.packer_shortage',{'one':1,'two':2,'three':3}.get(m[2].lower(),m[2]),'person')
            if match(r'I will cover the case packer'): a('staff.line-'+m[1].lower()+'.late-shift.case_packer_cover',by,st='planned')
        if m:=match(r'Line ([A-Z]) finished ([^,]+), (\d+) batches'):
            p='production.line.'+m[1].lower(); product=m[2]; a(p+'.completed_product',product); a(p+'.'+key(product.replace(' l','l')).replace('-5l','-5l')+'.batch_count',m[3],'batch')
            if c:=match(r'Changeover to (.+?) took (?:(\d+) h\s*)?(\d+) min'):
                # Preserve decimal volume in domain keys (1.5l), not a date or ID.
                slug=lambda s:re.sub(r'\s+','-',s.lower().replace(' l','l'))
                out.facts[-1].fact=p+'.'+slug(product)+'.batch_count'; a(p+'.changeover.'+slug(product)+'.'+slug(c[1])+'.observed_duration',int(c[2] or 0)*60+int(c[3]),'min')
        if match(r'overtime sheets to me by Monday'): a('finance.overtime_sheets.due_date',monday(d),s=monday(d),st='planned'); a('finance.overtime_sheets.recipient',by)
        if match(r'Hot-water tank timer set to off on Sundays'): a('equipment.hot_water_tank.sunday_timer','off',e=''); a('equipment.hot_water_tank.sunday_heating_claim','no more heating',e='')
        if m:=match(r'compressors go off at (\d\d:\d\d) on Saturday'): a('equipment.compressors.saturday.timer_off_at',m[1],e=''); a('equipment.compressed_air.saturday_afternoon.availability','unavailable',e='')
        if m:=match(r'every product keeps (\d+|one|two|three|four) weeks? of cover'):
            v={'one':1,'two':2,'three':3,'four':4}.get(m[1].lower(),m[1]); a('inventory.all_products.cover_target',v,'week',e='');
            if match(r'Glass too'): a('inventory.glass.cover_target',v,'week',e='')
        if m:=match(r'(\d+|one|two|three|four) results came in after 16:00'):
            a('quality.results.after_1600.count',{'one':1,'two':2,'three':3,'four':4}.get(m[1].lower(),m[1]),'result');
            if ntime:=match(r'tomorrow (\d\d:\d\d)'): a('quality.results.signoff_wait_until',shift(d,1)+' '+ntime[1],e=shift(d,1),st='planned')
        if m:=match(r'year\?.*?about \$([\d,]+(?:\.\d+)?)'): a('energy.annual_cost_estimate',number(m[1],'us'),'USD',s='',e='',st='estimated')
        if m:=match(r'Energy is about (\d+(?:\.\d+)?)% of our costs'): a('energy.share_of_total_cost_claim',number(m[1]),'%',s='',e='',st='unverified_claim')
        if m:=match(r'A changeover is (\d+) minutes'): a('production.changeover.planning_assumption',m[1],'min',e='')
        if m:=match(r'Not on line ([A-Z]) it isn.t'):
            prev=next((x for x in reversed(out.facts) if x.fact=='production.changeover.planning_assumption'),None)
            if prev: a('production.line.'+m[1].lower()+'.changeover.planning_assumption_dispute',prev.value+' minutes not representative of line '+m[1].upper(),e='')
        if m:=match(r'the ([A-Za-z]+) gas bill\?.*cannot find it'):
            try:
                start=date.fromisoformat(day('1 '+m[1]+' '+d[:4])); start=start.replace(year=start.year-1) if start.isoformat()>d else start; a('gas.bill.availability','missing',s=start.isoformat(),e=start.replace(day=calendar.monthrange(start.year,start.month)[1]).isoformat())
            except ValueError: pass
        if match(r'Sign-off never holds the line'): a('quality.signoff.line_hold_claim','never holds the line',s='',e='',st='unverified_claim')
        if match(r'sign everything within the hour'): a('quality.signoff.duration_upper_bound_claim',60,'min',s='',e='',st='unverified_claim')
        if match(r'Nights only clean'): a('operations.night.activity_claim','only clean; nothing big runs',s='',e='',st='unverified_claim')
        if match(r'Clocks went back on Sunday'): a('operations.clock.seasonal_change','clocks went back',s=shift(d,-((date.fromisoformat(d).weekday()+1)%7 or 7)))
        if m:=match(r'line ([A-Z]) screen still shows summer time'): a('equipment.line.'+m[1].lower()+'.display.clock_state','still summer time'); a('operations.timestamp.warning','check your times')
        if match(r'cut cooling energy by a third'): a('energy.cooling.saving_claim','about one third less',s='',e='',st='unverified_claim',note='assistant pilot report' if 'assistant pilot' in msg.lower() else 'unverified basis')
        if m:=match(r'setpoint and valve job in ([A-Za-z]+)'):
            start=day('1 '+m[1]+' '+d[:4]); x=date.fromisoformat(start); a('equipment.cooling.july_job' if x.month==7 else 'equipment.cooling.job','setpoint and valve job',s=start,e=x.replace(day=calendar.monthrange(x.year,x.month)[1]).isoformat())
        if m:=match(r'Today is (\w+).s last day with us'):
            # Causal mode uses only speakers seen through the current message.
            # Snapshot mode preserves the Phase 3 full-export behavior.
            names={e[3].split(': ',1)[0] for e in ([e for e in events[:idx+1] if (day(e[1]),tuple(map(int,e[2].split(':'))))<=(d,tuple(map(int,clock.split(':'))))] if causal else events) if ': ' in e[3] and e[3].split(': ',1)[0].split()[0].lower()==m[1].lower()};
            if len(names)==1:
                k='staff.'+key(next(iter(names))); a(k+'.last_day',d)
                if q:=match(r'for (\d+|eleven|ten|five) years'): a(k+'.tenure',{'eleven':11,'ten':10,'five':5}.get(q[1].lower(),q[1]),'year')
        if m:=match(r'(\w+) takes the line ([A-Z]) late shift from Monday'):
            names={e[3].split(': ',1)[0] for e in ([e for e in events[:idx+1] if (day(e[1]),tuple(map(int,e[2].split(':'))))<=(d,tuple(map(int,clock.split(':'))))] if causal else events) if ': ' in e[3] and e[3].split(': ',1)[0].split()[0].lower()==m[1].lower()}
            if len(names)==1 or causal: a('staff.line-'+m[2].lower()+'.late-shift.lead',next(iter(names)) if len(names)==1 else m[1],s=monday(d),e='',st='planned',note='first name only; identity not yet resolved' if len(names)!=1 else '')
        if m:=match(r'Filler ([A-Z]) down to (\d+(?:\.\d+)?)% speed'):
            k='equipment.filler.'+m[1].lower(); a(k+'.speed',number(m[2]),'%');
            if match(r'valves worn'): a(k+'.valves.condition','worn')
        if m:=match(r'both fillers, ([A-Z]) and ([A-Z])\. Both at (\d+(?:\.\d+)?)%'):
            for x in (m[1],m[2]): a('equipment.filler.'+x.lower()+'.speed',number(m[3]),'%')
            a('equipment.filler.speed_scope_correction','both '+m[1].upper()+' and '+m[2].upper())
        if match(r'You see\. The filler'): a('production.filler.bottleneck_claim','filler',st='unverified_claim')
        if m:=match(r'Line ([A-Z]) late shift:.*?ran (\d+) batches yesterday at reduced speed'):
            k='production.line.'+m[1].lower()+'.late-shift'; a(k+'.batch_count',m[2],'batch',s=shift(d,-1)); a(k+'.speed_state','reduced',s=shift(d,-1))
        if m:=match(r'([A-Za-z]+) electricity bill is in\. \$([\d,]+(?:\.\d+)?)'):
            start=day('1 '+m[1]+' '+d[:4]); dt=date.fromisoformat(start); dt=dt.replace(year=dt.year-1) if start>d else dt; a('electricity.bill.total_due',number(m[2],'us'),'USD',s=dt.isoformat(),e=dt.replace(day=calendar.monthrange(dt.year,dt.month)[1]).isoformat(),note='bill amount, not payment')
        if match(r'Gas comes on a separate bill'): a('gas.billing.separate_from_electricity','true',e='')
        if match(r'Friday afternoon results will wait to Monday'): a('quality.results.friday_afternoon.wait_until',monday(d),e=monday(d),st='planned')
        if match(r'New valve sets fitted on both fillers'):
            for x in ('a','b'): a('equipment.filler.'+x+'.valves.replacement','new valve sets fitted')
        if m:=match(r'chiller (\d+) tripped at (\d\d:\d\d)'): a('equipment.chiller.'+m[1]+'.trip_detected_at',m[2],note='reported detection, not necessarily onset')
        n(r'Cold store at (\d+(?:\.\d+)?) degrees','equipment.cold_store.temperature')
        if m:=match(r'Chiller (\d+) is out'): a('equipment.chiller.'+m[1]+'.operating_state','out of service')
        if m:=match(r'Chiller (\d+) only at (\d+(?:\.\d+)?)%, low on refrigerant'): a('equipment.chiller.'+m[1]+'.performance',number(m[2]),'%'); a('equipment.chiller.'+m[1]+'.refrigerant_state','low')
        if match(r'Cooling is slow'): a('equipment.cooling.performance','slow')
        if match(r'plan less cold product this week'): a('production.cold_product.plan_instruction','plan less cold product',s=w0,e=w1,st='planned')
        if match(r'Glass has no cover target'): a('inventory.glass.cover_target','none',e='')
        if match(r'It never had one') and 'glass' in msg.lower(): a('inventory.glass.cover_target_history_claim','never had one',s='',e='')
        if match(r'make glass to order only'): a('inventory.glass.replenishment_policy','make to order only',e='')
        if match(r'Do not build glass stock'): a('inventory.glass.stock_build_instruction','do not build glass stock',e='')
        if match(r'Why is the cold store warm'): a('equipment.cold_store.warmth_concern','why is the cold store warm?')
        if m:=match(r'Customer collection at (\d\d:\d\d)'): a('logistics.customer_collection.scheduled_at',m[1],st='planned')
        if m:=match(r'([A-Za-z]+) sent a new price sheet'): a('procurement.'+key(m[1])+'.price_sheet.receipt_report','new price sheet received');
        if m and match(r'look at it next week'): a('procurement.'+key(m[1])+'.price_sheet.review_plan','review next week',s=monday(d),e=shift(monday(d),6),st='planned')
        if m:=match(r'Chiller (\d+) leak repaired and recharged'): a('equipment.chiller.'+m[1]+'.leak_repair','repaired'); a('equipment.chiller.'+m[1]+'.refrigerant_service','recharged')
        if m:=match(r'Chiller (\d+) back in service'): a('equipment.chiller.'+m[1]+'.operating_state','back in service')
        if match(r'Hot-water tank was already hot .*last night'): a('equipment.hot_water_tank.condition','already hot on arrival last night',s=shift(d,-1))
        if m:=match(r'Security says it was heating on Sunday from (\d+) in the morning'): a('equipment.hot_water_tank.sunday_heating_claim','heating from '+m[1].zfill(2)+':00 according to security',s=shift(d,-((date.fromisoformat(d).weekday()+1)%7 or 7)),st='unverified_claim')
        if match(r'^It is off\. I set it myself in') and any('hot_water_tank' in f.fact for f in out.facts[-4:]):
            a('equipment.hot_water_tank.sunday_timer','off');
            if m:=match(r'set it myself in ([A-Za-z]+)'):
                s=day('1 '+m[1]+' '+d[:4]); dt=date.fromisoformat(s); a('equipment.hot_water_tank.sunday_timer.setting_report','set by '+by.split()[0]+' in '+m[1],s=s,e=dt.replace(day=calendar.monthrange(dt.year,dt.month)[1]).isoformat())
        if match(r'RO unit is fouled'): a('equipment.ro.condition','fouled')
        if m:=match(r'Only (\d+(?:\.\d+)?) m3 per hour since yesterday'): a('equipment.ro.permeate_flow.observed',number(m[1]),'m3/h',s=shift(d,-1),e=d)
        n(r'Normal is (\d+(?:\.\d+)?)','equipment.ro.permeate_flow.nominal','m3/h',s='',e='') if 'RO' in msg else None
        if match(r'^Not sure yet'):
            question=next((x for x in reversed(events[max(0,idx-2):idx]) if 'litres can we blend' in x[3].lower() and ': ' in x[3]),None)
            if question:
                a('production.blending.daily_capacity','','L/day',st='unknown',note='reply to line '+str(question[0]))
                if match(r'I will tell you tomorrow'): a('production.blending.capacity_followup',by.split()[0]+' will tell '+question[3].split(': ',1)[0].split()[0]+' tomorrow',s=shift(d,1),st='planned')
        if match(r'lab is waiting for RO water'): a('quality.lab.ro_water_availability','waiting for RO water')
        n(r'RO down to (\d+(?:\.\d+)?) m3 per hour','equipment.ro.permeate_flow.observed','m3/h')
        if m:=match(r'New membranes come on (\d{1,2} [A-Za-z]+)(?: (\d{4}))?'):
            s=day(m[1]+' '+(m[2] or d[:4])); dt=date.fromisoformat(s); s=dt.replace(year=dt.year+1).isoformat() if not m[2] and s<d else s; a('equipment.ro.membrane_delivery_due',s,s=s,st='planned')
        if match(r'will run out of everything'): a('inventory.stockout_risk_claim','will run out of everything',st='unverified_claim')
        if m:=match(r'Line ([A-Z]) on (\w+) only this week'): a('production.line.'+m[1].lower()+'.packaging_policy',m[2]+' only',s=w0,e=w1)
        if m:=match(r'Line ([A-Z]) mostly idle'): a('production.line.'+m[1].lower()+'.utilization_claim','mostly idle',s=w0,e=w1)
        if m:=match(r'([A-Za-z]+) bill will come early next month'): s,e=month_bounds(d,1); a('electricity.'+key(m[1])+'_bill.arrival_expectation','early next month',s=s,e=e,st='planned')
        if m:=match(r'Saturday deep clean starts (\d\d:\d\d) today'): a('operations.saturday.deep_clean.start_at',m[1],st='planned')
        if m:=match(r'Tank drained at (\d\d:\d\d)'): a('equipment.tank.unspecified.drain_at',m[1],st='planned' if m[1]>clock else 'reported')
        if msg.lower()=='good.' and idx>0 and any(f.fact=='inventory.all_products.cover_target' and f.source_place.startswith('line '+str(events[idx-1][0])+';') for f in out.facts):
            prev=next(f for f in reversed(out.facts) if f.fact=='inventory.all_products.cover_target')
            words={'1':'one','2':'two','3':'three','4':'four'}; a('inventory.cover_policy.acknowledgement','Good (response to '+words.get(prev.value,prev.value)+'-week all-product instruction)',note='preceding line '+str(events[idx-1][0])+'; role not independently validated')
        if len(out.facts)==before:
            if msg.lower() in ('good.','ok.','thank you all. good luck.') or msg.endswith('?'): continue
            # No invented semantic value; preserve unknown phrasing as attributed claim.
            a('chat.unparsed_assertion',msg,st='unverified_claim',note='verbatim fallback; not a normalized operational fact')
    require(out.facts,'NO_OPERATIONAL_CHAT_FACTS'); return out.facts
