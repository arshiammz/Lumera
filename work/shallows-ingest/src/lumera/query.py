"""Typed query policies. 'Supported' means a scoped recorded assertion, not truth.
All results include evidence, cutoff and limitations. No arbitrary NLP inference.
"""
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from .store import iso
from .resolve import POSTING, INVOICE, covers, same_value, lineage, relations
from .contracts import require

BLOCKED={'unknown','planned','unverified_claim','unapproved_update','conflicted','superseded','duplicate'}

def result(kind,cutoff,valid,decision,message,rows=(),value=None,unit='',**extra):
    # Include evidence IDs and detailed locations for every output, even abstentions.
    unique={e.id:e for e in rows}
    return {'query':kind,'known_as_of':cutoff,'valid_scope':valid,'decision':decision,'message':message,'value':value,'unit':unit,
            'evidence':[e.as_dict() for e in sorted(unique.values(),key=lambda x:x.id)],'lineage_groups':sorted({lineage(e) for e in unique.values()}),**extra}

class QueryEngine:
    def __init__(self,store): self.store=store
    def _visible(self,cutoff): return self.store.visible(iso(cutoff))
    def _eligible(self,rows,cutoff,valid):
        corrections=self.store.corrections(cutoff)
        superseded={c['old_id'] for c in corrections if c['effective_on']<=valid}
        return [r for r in rows if r.id not in superseded]
    def fact(self,key,valid_at,known_as_of,*,last_known=False):
        iso(valid_at); rows=self._visible(known_as_of); allkey=[e for e in rows if e.fact.fact==key]
        active=self._eligible(allkey,known_as_of,valid_at)
        current=[e for e in active if covers(e.fact,valid_at)]
        if any(e.fact.status!='duplicate' for e in current):
            current=[e for e in current if e.fact.status!='duplicate' or not any(x.fact.status!='duplicate' and same_value(x.fact,e.fact) for x in current)]
        if not current and last_known:
            dated=[e for e in active if e.fact.period_start and e.fact.period_start<=valid_at and e.fact.period_end and e.fact.period_end<valid_at]
            if dated:
                latest=max(e.fact.period_end for e in dated); current=[e for e in dated if e.fact.period_end==latest]
                # Never report old observations as current, even if a repair was reported.
                good=[e for e in current if e.fact.status not in BLOCKED]
                value=good[0].fact.value if good and all(same_value(good[0].fact,e.fact) for e in good) and len(good)==len(current) else None
                return result('fact',known_as_of,valid_at,'qualified' if value is not None else 'abstain','Last recorded observation only; current value is not established.',current,value,good[0].fact.unit if value is not None else '',fact_key=key,observation_date=latest,stale=True)
        if not current:
            return result('fact',known_as_of,valid_at,'abstain','No visible evidence with established validity for this date. Undated or historical evidence does not establish a current value.',allkey,fact_key=key)
        if key.endswith('.unit_price'):
            pending=[e for e in current if e.fact.status=='unapproved_update']; signed=[e for e in current if e.fact.status=='documented']
            if pending:
                baseline=signed[0].fact.value if signed and len(signed)+len(pending)==len(current) and all(same_value(signed[0].fact,e.fact) for e in signed) else None
                return result('fact',known_as_of,valid_at,'qualified' if baseline is not None else 'abstain','Documented contract baseline only; announced update is not approved. Confirm with finance before purchase.',current,baseline,signed[0].fact.unit if baseline is not None else '',fact_key=key,needs_confirmation=True)
        # Scope the glass exception to its explicit prospective instruction; never erase old history.
        if key=='inventory.glass.cover_target':
            eligible=[e for e in current if e.fact.status=='reported']; latest=max((e.fact.period_start for e in eligible),default='')
            candidates=[e for e in eligible if e.fact.period_start==latest]
            old=[e for e in current if e.fact.period_start<latest]
            if candidates and old and all(e.fact.stated_by==candidates[0].fact.stated_by for e in current) and all(same_value(candidates[0].fact,e.fact) for e in candidates):
                return result('fact',known_as_of,valid_at,'qualified','Latest prospective instruction only; prior policy history remains disputed.',current,candidates[0].fact.value,candidates[0].fact.unit,fact_key=key)
            disputes=[e for e in rows if e.fact.fact=='inventory.glass.cover_target_history_claim' and 'never' in e.fact.value.lower()]
            if disputes and any(e.fact.value!='none' for e in current):
                return result('fact',known_as_of,valid_at,'abstain','Historical policy is disputed; distinguish the instruction recorded at the time from the actual policy.',current+disputes,fact_key=key)
        relevant=[r for r in relations(rows) if r['kind'] in {'conflict','reported_dispute','posting_conflict'} and (r['from_id'] in {e.id for e in current} or r['to_id'] in {e.id for e in current}) and r['from_id'] in {e.id for e in active} and r['to_id'] in {e.id for e in active} and (r['kind']=='posting_conflict' or r['kind']=='reported_dispute' or INVOICE.fullmatch(key) or {r['from_id'],r['to_id']}<={e.id for e in current})]
        if relevant:
            return result('fact',known_as_of,valid_at,'abstain','Conflicting evidence; no reliable single answer.',current+[e for e in active if any(e.id in (r['from_id'],r['to_id']) for r in relevant)],fact_key=key)
        if any(e.fact.status in BLOCKED for e in current) or not all(same_value(current[0].fact,e.fact) for e in current):
            return result('fact',known_as_of,valid_at,'abstain','Evidence is ambiguous, planned, unverified, or explicitly unknown.',current,fact_key=key)
        chosen=current[0].fact
        open_end=any(not e.fact.period_end for e in current)
        qualified=open_end or any(e.fact.status in {'estimated','reported','derived'} for e in current)
        return result('fact',known_as_of,valid_at,'qualified' if qualified else 'supported',('Open-ended recorded assertion; ongoing validity is not independently established.' if open_end else 'Source-reported/estimated value; not independently verified.') if qualified else 'Recorded value for the requested period; not proof of broader operational truth.',current,chosen.value,chosen.unit,fact_key=key)

    def bill(self,start,end,known_as_of,*,payment=False):
        iso(start); iso(end); require(start<=end,'INVERTED_INTERVAL'); rows=self._visible(known_as_of)
        candidates=[e for e in rows if (INVOICE.fullmatch(e.fact.fact) or e.fact.fact=='electricity.bill.total_due') and e.fact.period_start==start and e.fact.period_end==end]
        active=self._eligible(candidates,known_as_of,end)
        valid=[e for e in active if INVOICE.fullmatch(e.fact.fact) and e.fact.status=='documented']; scope=[start,end]
        if payment: return result('electricity_payment',known_as_of,scope,'abstain','Invoice total due is not evidence of payment; payment records are absent.',candidates)
        if not valid:
            reported=[e for e in active if e.fact.status=='reported']
            if reported and len(reported)==len(active) and all(same_value(reported[0].fact,e.fact) for e in reported): return result('electricity_bill',known_as_of,scope,'qualified','Reported bill amount only; invoice not visible.',reported,reported[0].fact.value,reported[0].fact.unit)
            return result('electricity_bill',known_as_of,scope,'abstain','No unambiguous invoice for the requested exact billing period.',candidates)
        if len({e.fact.fact for e in valid})!=1 or any(e.fact.status in BLOCKED or not same_value(valid[0].fact,e.fact) for e in active):
            return result('electricity_bill',known_as_of,scope,'abstain','Multiple or conflicting invoices/claims; reconciliation needed.',candidates)
        meter=valid[0].fact.fact.split('.bill.')[0]
        estimates=[e for e in rows if e.fact.fact.startswith(meter+'.') and e.fact.period_start==start and e.fact.period_end==end and e.fact.status=='estimated']
        return result('electricity_bill',known_as_of,scope,'qualified' if estimates else 'supported','Documented total due, not payment.'+(' Consumption includes estimated readings; settlement may change.' if estimates else ''),active+estimates,valid[0].fact.value,valid[0].fact.unit)

    def packed(self,start,end,known_as_of,*,line=None,sku=None):
        iso(start); iso(end); require(start<=end,'INVERTED_INTERVAL'); rows=self._visible(known_as_of)
        # Detect changed logical identity across periods/files before filtering dates.
        groups=defaultdict(list)
        for e in rows:
            m=POSTING.fullmatch(e.fact.fact)
            if m: groups[(m[3],m[4])].append(e)
        chosen=[]; evidence=[]; problems=[]
        for g in groups.values():
            relevant=[e for e in g if e.fact.period_start and start<=e.fact.period_start<=end and (line is None or POSTING.fullmatch(e.fact.fact)[1]==line.lower()) and (sku is None or POSTING.fullmatch(e.fact.fact)[2]==sku.lower())]
            if not relevant: continue
            active=self._eligible(g,known_as_of,end); relevant=[e for e in relevant if e in active]
            if not relevant: continue
            evidence.extend(g)
            base=relevant[0].fact
            if any(e.fact.fact!=base.fact or e.fact.period_start!=base.period_start or e.fact.period_end!=base.period_end or e.fact.stated_by!=base.stated_by or not same_value(base,e.fact) or e.fact.status not in {'documented','duplicate'} for e in active):
                problems.append(base.fact); continue
            acceptable=[e for e in relevant if e.fact.status=='documented']
            if not acceptable or base.unit!='L': problems.append(base.fact); continue
            try:
                q=Decimal(base.value); require(q.is_finite() and q>=0,'INVALID_QUANTITY')
            except (InvalidOperation,ValueError): problems.append(base.fact); continue
            chosen.append((acceptable[0],q))
        if problems: return result('packed',known_as_of,[start,end],'abstain','Conflicting/unsupported posting identities; no partial total presented as complete.',evidence,conflict_keys=sorted(problems))
        if not chosen: return result('packed',known_as_of,[start,end],'abstain','No visible matching posted records; missing is not zero.',evidence)
        return result('packed',known_as_of,[start,end],'qualified','Total of visible deduplicated posted records only; export completeness, physical production and saleable inventory are not established.',evidence,format(sum((q for _,q in chosen),Decimal(0)),'f'),'L',logical_records=len(chosen),occurrences=len(evidence),input_assertion_ids=sorted(e.id for e,_ in chosen))

    def domain(self,topic,valid_at,known_as_of):
        iso(valid_at); rows=self._visible(known_as_of)
        if topic=='ro_flow': return self.fact('equipment.ro.permeate_flow.observed',valid_at,known_as_of,last_known=True)
        if topic=='glass_policy': return self.fact('inventory.glass.cover_target',valid_at,known_as_of)
        if topic=='blending_capacity':
            direct=self.fact('production.blending.daily_capacity',valid_at,known_as_of)
            if direct['value'] is not None: return direct
        specs={
            'blending_capacity':(('production.blending.daily_capacity','equipment.ro.permeate_flow.observed','equipment.ro.membrane_delivery_due'),'No validated daily blending capacity. RO flow alone lacks runtime, storage, recipe and other water-use evidence.','Imre / Nell'),
            'ro_repaired':(('equipment.ro.membrane_delivery_due','equipment.ro.condition','equipment.ro.permeate_flow.observed','maintenance.work_order.'),'A planned delivery or old work order does not establish current repair or restored flow.','Maintenance'),
            'cooling_savings':(('energy.cooling.saving_claim','equipment.glycol.supply_setpoint','equipment.chiller.bypass_valve.repair'),'This policy cannot verify cooling savings; an independently measured before/after comparison is required.','Maintenance / energy'),
            'sunday_heating':(('equipment.hot_water_tank.sunday_heating_claim','equipment.hot_water_tank.sunday_timer'),'Timer setting alone does not establish actual heating; measured evidence is required.','Maintenance / operations'),
            'quality_delay':(('quality.signoff.duration_upper_bound_claim','quality.signoff.line_hold_claim','quality.results.signoff_wait_until','quality.results.friday_afternoon.wait_until'),'A blanket sign-off guarantee and physical line stoppage require timing and operational evidence; reported waiting alone is insufficient.','Quality'),
            'line_b_changeover':(('production.changeover.planning_assumption','production.line.b.changeover.'),'A planning assumption or individual observed transition is not a universal line duration.','Production'),
            'annual_energy':(('energy.annual_cost_estimate','energy.share_of_total_cost_claim','gas.bill.availability','electricity.bill.total_due'),'Actual annual total energy cost and cost share require complete gas/electricity bills and operating costs.','Finance'),
        }
        require(topic in specs,'UNKNOWN_QUERY_TOPIC'); keys,message,ask=specs[topic]
        evidence=[e for e in rows if any(e.fact.fact==k or (k.endswith('.') and e.fact.fact.startswith(k)) for k in keys) and (not e.fact.period_start or e.fact.period_start<=valid_at)]
        if topic=='ro_repaired':
            ro_orders={e.fact.fact.rsplit('.',1)[0] for e in evidence if e.fact.fact.endswith('.asset') and e.fact.value.casefold()=='ro unit'}
            evidence=[e for e in evidence if not e.fact.fact.startswith('maintenance.work_order.') or e.fact.fact.rsplit('.',1)[0] in ro_orders]
        if topic=='annual_energy':
            evidence += [e for e in rows if INVOICE.fullmatch(e.fact.fact) and e.fact.period_end and e.fact.period_end<=valid_at]
        return result(topic,known_as_of,valid_at,'abstain',message,evidence,ask=ask)

    def graph(self,known_as_of):
        rows=self._visible(known_as_of); return {'known_as_of':known_as_of,'assertion_count':len(rows),'relations':relations(rows,self.store.corrections(known_as_of))}
