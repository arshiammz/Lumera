"""Electricity invoice grammar. All critical values originate in the document."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import re
from ..contracts import Emitter, require, Refusal, day, number, key
from .ocr import image_candidates
D=r'(?:\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{2}-\d{2})'
N=r'[\d,]+(?:\.\d+)?'
def parse_text(t,source):
    def get(p):
        m=re.search(p,t,re.I|re.M); require(m,'MISSING_BILL_FIELD: '+p); return m
    issuer=get(r'^\s*(.+?)\s+Electricity bill\s*$')[1].title()
    meter=get(r'^\s*Meter\s*[:;. ]+\s*([\w-]+)\s*$')[1]; bill=get(r'^\s*Bill number\s*[:;. ]+\s*([\w-]+)\s*$')[1]
    issue=day(get(r'Bill date\s*[:;. ]+('+D+r')')[1]); m=get(r'Billing period\s*[:;. ]+('+D+r')\s+to\s+('+D+r')\s*\((\d+)\s+days\)'); start,end,days=day(m[1]),day(m[2]),int(m[3]); require((date.fromisoformat(end)-date.fromisoformat(start)).days+1==days,'BILL_PERIOD_MISMATCH')
    require(issue>=end,'ISSUE_BEFORE_PERIOD_END'); prefix='electricity.meter.'+key(meter); b=prefix+'.bill.'+key(bill); out=Emitter(source)
    def a(k,v,u='',loc='',st='documented',s=start,e=end): return out.add(k,v,u,s,e,st,'p1 '+loc,issuer,issue)
    # These are material identification fields; no cross-document fill.
    account=get(r'^\s*Account number\s*[:;. ]+\s*([\w-]+)\s*$')[1]; a(b+'.account_number',account,loc='Account number')
    address=get(r'^\s*Supply address\s*[:;. ]+\s*(.+)$')[1].strip(); a(b+'.supply_address',address,loc='Supply address')
    cust=re.search(r'^\s*Customer\s*[:;. ]+\s*(.+)$',t,re.I|re.M)
    if cust:
        parts=re.split(r'\s*[-·]?\s*Attn:\s*',cust[1].strip(),maxsplit=1,flags=re.I); a(b+'.customer',parts[0].rstrip(' :-·'),loc='Customer')
        if len(parts)>1: a(b+'.billing_contact',parts[1],loc='Customer')
    a(b+'.billing_days',days,'day','Billing period'); charges=[]
    legend=get(r'A\s*=\s*actual read\s*,\s*E\s*=\s*estimated read\s*,\s*R\s*=\s*read remotely')
    for reg in ('day','night'):
        m=get(r'^\s*'+reg+r'\s+('+N+r')\s+('+N+r')\s+kwh\s+([AER])\s*$'); prev,curr=number(m[1],'us'),number(m[2],'us'); typ=m[3].upper(); st={'A':'actual','E':'estimated','R':'remote_read'}[typ]
        ch=get(r'^\s*'+reg+r' energy\s+(\d\d:\d\d\s*[-–]\s*\d\d:\d\d)\s+('+N+r')\s+kwh\s+\$('+N+r')\s*/\s*kwh\s+\$('+N+r')\s*$'); window=ch[1].replace(' ','').replace('–','-'); q,rate,charge=[number(ch[i],'us') for i in (2,3,4)]
        require(curr-prev==q and q>=0 and rate>=0,'METER_DELTA_MISMATCH: '+reg); require((q*rate).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)==charge,'CHARGE_MISMATCH: '+reg); charges.append(charge)
        a(b+'.'+reg+'.previous_register',prev,'kWh','Meter readings '+reg+' previous'); a(b+'.'+reg+'.current_register',curr,'kWh','Meter readings '+reg+' current; read type '+typ,st,end,end); a(prefix+'.'+reg+'.consumption',q,'kWh','Charges '+reg+' energy; meter read type '+typ,st); a(b+'.'+reg+'.tariff',rate,'USD/kWh','Charges '+reg+' energy rate'); a(b+'.'+reg+'.tariff_window',window,loc='Charges '+reg+' energy'); a(b+'.'+reg+'.charge',charge,'USD','Charges '+reg+' energy amount')
    m=get(r'^\s*Maximum demand\s+('+N+r')\s+kw\s+([AER])\s*$'); dem=number(m[1],'us'); typ=m[2].upper(); a(prefix+'.maximum_demand',dem,'kW','Meter readings Maximum demand; type '+typ,{'R':'remote_read','E':'estimated','A':'actual'}[typ])
    for kind,unit,expected in [('standing','day',Decimal(days)),('demand','kW',dem)]:
        m=get(r'^\s*'+kind+r' charge\s+('+N+r')\s+'+unit+r's?\s+\$('+N+r')\s*/\s*'+unit+r'\s+\$('+N+r')\s*$'); q,rate,amt=[number(m[i],'us') for i in (1,2,3)]; require(q==expected and q>=0 and rate>=0 and (q*rate).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)==amt,'CHARGE_MISMATCH: '+kind); charges.append(amt); a(b+'.'+kind+'.tariff',rate,'USD/'+unit,'Charges '+kind+' rate'); a(b+'.'+kind+'.charge',amt,'USD','Charges '+kind+' amount')
    total=number(get(r'Total due\s+\$('+N+r')')[1],'us'); require(sum(charges)==total,'TOTAL_MISMATCH'); a(b+'.total_due',total,'USD','Total due')
    m=get(r'Please pay by\s+('+D+r')\s*\((\d+) days after the bill date\)'); due=day(m[1]); terms=int(m[2]); require((date.fromisoformat(due)-date.fromisoformat(issue)).days==terms,'PAYMENT_DATE_MISMATCH'); a(b+'.payment_due_date',due,loc='Please pay by',st='planned',s=due,e=due); a(b+'.payment_terms',terms,'day','Please pay by terms'); a(b+'.previous_balance',number(get(r'Previous balance\s+\$('+N+r')')[1],'us'),'USD','Previous balance',s=issue,e=issue)
    if re.search(r'if\s*a read is estimated,\s*send us a meter reading and we will correct your next bill',t,re.I): a(b+'.estimated_read_correction_policy','Send a meter reading; supplier will correct next bill',loc='Footer estimated-read correction instruction',s='',e='')
    email=re.search(r'([\w.+-]+)\s*@\s*([\w.-]+\.[a-z]+)',t,re.I)
    if email: a(b+'.billing_support_email',email[1]+'@'+email[2],loc='Footer business customer desk',s='',e='')
    return out.facts

def parse(path,source):
    errors=[]; successes=[]; seen_text=set()
    # Evaluate every distinct candidate produced by the bounded orientation/deskew
    # search. Stopping at the first complete parse would make the disagreement
    # check ineffective: a later valid OCR reading could contradict the first.
    for t in image_candidates(path):
        if not t or t in seen_text:
            continue
        seen_text.add(t)
        try:
            facts=parse_text(t,source)
        except (Refusal, ValueError) as e:
            errors.append(str(e)); continue
        successes.append(facts)
    require(successes,'UNREADABLE_OR_UNSUPPORTED_INVOICE: '+('; '.join(errors[:3]) or 'no invoice detected'))
    # Critical invoice identity, reading, money and scope fields must agree across
    # every successful OCR variant. Optional contact/footer fields may be absent.
    identity_suffixes=('account_number','supply_address','customer','payment_due_date')
    required_identity={'account_number','supply_address','payment_due_date'}
    def critical(fs):
        meter_ids=set(); bill_ids=set(); numeric={}; identity={}
        for f in fs:
            meter_match=re.match(r'^electricity\.meter\.([^.]+)\.',f.fact)
            if meter_match:
                meter_ids.add(meter_match[1])
                rest=f.fact[meter_match.end():]
                bill_match=re.match(r'^bill\.([^.]+)\.(.+)$',rest)
                if bill_match:
                    bill_ids.add(bill_match[1]); semantic='bill.'+bill_match[2]
                else:
                    semantic=rest
            else:
                semantic=f.fact
            if f.unit:
                numeric[semantic]=(f.value,f.unit,f.period_start,f.period_end,f.status,f.stated_by,f.stated_on)
            if f.fact.endswith(identity_suffixes):
                suffix=f.fact.rsplit('.',1)[-1]
                value=f.value
                if suffix in {'supply_address','customer'}:
                    value=' '.join(re.findall(r'[a-z0-9]+',value.casefold()))
                identity[suffix]=(value,f.period_start,f.period_end,f.status,f.stated_by,f.stated_on)
        return meter_ids,bill_ids,numeric,identity
    first=critical(successes[0])
    for variant in successes[1:]:
        other=critical(variant)
        require(other[0]==first[0] and other[1]==first[1] and other[2]==first[2],'OCR_VARIANT_CONFLICT')
        require(required_identity<=first[3].keys() and required_identity<=other[3].keys(),'OCR_VARIANT_MISSING_IDENTITY')
        require(all(first[3][k]==other[3][k] for k in required_identity),'OCR_VARIANT_CONFLICT')
        # Customer is optional in the source grammar; compare it whenever both
        # readings contain it, but do not reject a candidate for omitting it.
        if 'customer' in first[3] and 'customer' in other[3]:
            require(first[3]['customer']==other[3]['customer'],'OCR_VARIANT_CONFLICT')
    return max(successes,key=len)
