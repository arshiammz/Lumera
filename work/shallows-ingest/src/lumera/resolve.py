"""Conservative, cutoff-scoped evidence relations, never destructive updates."""
from collections import defaultdict
from decimal import Decimal, InvalidOperation
import re
from .store import digest

POSTING = re.compile(r'^production\.line\.([^.]+)\.sku\.([^.]+)\.order\.([^.]+)\.batch\.([^.]+)\.packed_quantity$')
INVOICE = re.compile(r'^electricity\.meter\.[^.]+\.bill\.[^.]+\.total_due$')

def value_key(f):
    if f.unit:
        try:
            x=Decimal(f.value)
            if x.is_finite(): return ('number',x)
        except InvalidOperation: pass
    return ('text',f.value.strip().casefold())

def same_value(a,b): return a.unit==b.unit and value_key(a)==value_key(b)

def interval_overlap(a,b):
    # Unknown start is not permission to assume an infinite interval.
    return bool(a.period_start and b.period_start and a.period_start<=(b.period_end or '9999-12-31') and b.period_start<=(a.period_end or '9999-12-31'))

def covers(f,day): return bool(f.period_start and f.period_start<=day and (not f.period_end or day<=f.period_end))

def lineage(e):
    f=e.fact
    if f.fact=='energy.cooling.saving_claim' and 'assistant pilot' in f.source_place.lower():
        return 'upstream:assistant-pilot-cooling-claim'
    # A growing chat export is one stream, not independent evidence per prefix.
    if e.availability_basis=='statement_proxy':
        return 'chat-stream:'+f.source_file
    # No assumption of independence between locations in a single document.
    return 'document:'+e.content_sha256

def relation(kind,a,b,reason):
    return {'kind':kind,'from_id':a.id,'to_id':b.id,'reason':reason}

def relations(rows,corrections=()):
    groups=defaultdict(list); out=[]
    for e in rows: groups[e.fact.fact].append(e)
    for k,g in groups.items():
        for i,a in enumerate(g):
            for b in g[i+1:]:
                x,y=a.fact,b.fact
                if same_value(x,y) and x.period_start==y.period_start and x.period_end==y.period_end:
                    if POSTING.fullmatch(k) and x.stated_by==y.stated_by:
                        out.append(relation('same_posting_candidate',a,b,'Same canonical posting identity, date, unit, value and actor; counted once.'))
                    elif lineage(a)==lineage(b): out.append(relation('shared_lineage',a,b,'Same upstream claim or document; not independent confirmation.'))
                    else: out.append(relation('matching_assertion',a,b,'Same value and scope; source independence not established.'))
                elif POSTING.fullmatch(k):
                    out.append(relation('posting_conflict',a,b,'Same posting identity with changed content; no automatic replacement.'))
                elif k.endswith('.unit_price') and interval_overlap(x,y):
                    if 'unapproved_update' in (x.status,y.status):
                        out.append(relation('authority_conflict',a,b,'Announced update overlaps another price; approval not established.'))
                    else: out.append(relation('conflict',a,b,'Overlapping price terms disagree or have incompatible units.'))
                elif INVOICE.fullmatch(k) or (k.endswith('.bottleneck_claim') and interval_overlap(x,y)):
                    if not same_value(x,y): out.append(relation('conflict',a,b,'Same invoice identity or overlapping root-cause claims disagree.'))
                elif x.period_start and y.period_start and x.period_start!=y.period_start and not interval_overlap(x,y):
                    out.append(relation('historical_observation',a,b,'Different periods; not a contradiction solely because values differ.'))
    # Explicit domain relations: these are narrow, documented semantic rules.
    for a in groups.get('inventory.glass.cover_target_history_claim',[]):
        if 'never' in a.fact.value.casefold():
            for b in groups.get('inventory.glass.cover_target',[]):
                if b.fact.value.casefold()!='none': out.append(relation('historical_dispute',a,b,'Historical denial conflicts with prior stated cover instruction.'))
    for a in groups.get('inventory.glass.cover_target',[]):
        for b in groups.get('inventory.glass.cover_target',[]):
            if a.fact.period_start<b.fact.period_start and a.fact.value!=b.fact.value and a.fact.stated_by==b.fact.stated_by:
                out.append(relation('prospective_instruction',a,b,'Later scoped planning instruction; no retroactive proof of historic policy.'))
    for a in groups.get('equipment.hot_water_tank.sunday_heating_claim',[]):
        for b in groups.get('equipment.hot_water_tank.sunday_heating_claim',[]):
            if 'no more heating' in a.fact.value.lower() and 'according to security' in b.fact.value.lower() and interval_overlap(a.fact,b.fact):
                out.append(relation('reported_dispute',a,b,'Reported heating challenges earlier claim; timer setting is separate.'))
    for a in groups.get('equipment.filler.speed_scope_correction',[]):
        for b in rows:
            m=re.fullmatch(r'equipment\.filler\.([^.]+)\.speed',b.fact.fact)
            if m and m[1].upper() in re.findall(r'\b[A-Z]\b',a.fact.value) and a.fact.period_start==b.fact.period_start:
                out.append(relation('scope_expansion',a,b,'Correction covers this filler; does not withdraw matching earlier observation.'))
    for a in groups.get('electricity.bill.total_due',[]):
        matches=[b for b in rows if INVOICE.fullmatch(b.fact.fact) and b.fact.period_start==a.fact.period_start and b.fact.period_end==a.fact.period_end and same_value(a.fact,b.fact)]
        if len({b.fact.fact for b in matches})==1:
            for b in matches: out.append(relation('candidate_invoice_reference',a,b,'Unique visible matching invoice; source identity not rewritten.'))
    ids={e.id for e in rows}
    for c in corrections:
        if {c['old_id'],c['new_id'],c['evidence_id']}<=ids:
            out.append({'kind':'reviewed_correction','from_id':c['old_id'],'to_id':c['new_id'],'reason':c['rationale'],'effective_on':c['effective_on'],'known_on':c['known_on'],'evidence_id':c['evidence_id']})
    return sorted(out,key=lambda r:(r['kind'],r['from_id'],r['to_id']))
