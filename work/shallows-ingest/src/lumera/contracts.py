"""Shared, deterministic contract. No access to annotations or network."""
from dataclasses import dataclass, asdict
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
import re

FIELDS = 'fact value unit period_start period_end status source_file source_place stated_by stated_on'.split()
STATUSES = set('documented actual remote_read estimated reported planned unverified_claim unapproved_update conflicted superseded duplicate derived unknown'.split())
class Refusal(ValueError):
    """A source cannot be read safely; no partial assertions are committed."""

def require(condition, reason):
    if not condition: raise Refusal(reason)

def key(s):
    s = re.sub(r'[^a-z0-9-]+', '-', str(s).lower()).strip('-')
    require(bool(s), 'EMPTY_ID')
    return s

def day(s):
    s = str(s).strip()
    for fmt in ('%Y-%m-%d','%d/%m/%Y','%d.%m.%Y','%d %B %Y','%d %b %Y'):
        try: return datetime.strptime(s, fmt).date().isoformat()
        except ValueError: pass
    raise Refusal('UNSUPPORTED_DATE: '+s)

def number(s, style='decimal'):
    s = str(s).strip()
    if style=='us':
        require(bool(re.fullmatch(r'[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?',s)), 'INVALID_US_NUMBER: '+s)
        s=s.replace(',','')
    else:
        require(bool(re.fullmatch(r'[+-]?\d+(?:[.,]\d+)?',s)), 'AMBIGUOUS_NUMBER: '+s)
        # Quantity schema admits mixed decimal comma/dot but not ambiguous grouping.
        require(not re.fullmatch(r'[+-]?\d{1,3},\d{3}',s), 'AMBIGUOUS_GROUPING: '+s)
        s=s.replace(',','.')
    try: v=Decimal(s)
    except InvalidOperation as e: raise Refusal('INVALID_NUMBER') from e
    require(v.is_finite(),'NONFINITE_NUMBER')
    return v

def text(v): return format(v,'f') if isinstance(v,Decimal) else str(v)
@dataclass(slots=True)
class Fact:
    fact: str
    value: str = ''
    unit: str = ''
    period_start: str = ''
    period_end: str = ''
    status: str = 'documented'
    source_file: str = ''
    source_place: str = ''
    stated_by: str = ''
    stated_on: str = ''
    def validate(self):
        require(bool(self.fact and self.source_file and self.source_place),'MISSING_PROVENANCE')
        require(self.status in STATUSES,'INVALID_STATUS')
        require(bool(self.value) or self.status=='unknown','EMPTY_VALUE')
        for d in (self.period_start,self.period_end,self.stated_on):
            if d: require(date.fromisoformat(d).isoformat()==d,'INVALID_ISO_DATE')
        require(not self.period_start or not self.period_end or self.period_start<=self.period_end,'INVERTED_INTERVAL')
        return self
    def row(self): return asdict(self)

class Emitter:
    def __init__(self, source): self.source=source; self.facts=[]
    def add(self,k,v='',u='',s='',e='',st='documented',loc='',by='',on=''):
        f=Fact(k,text(v),u,s,e,st,self.source,loc,by,on).validate(); self.facts.append(f); return f

def week(d):
    d=date.fromisoformat(d); s=d-timedelta(days=d.weekday()); return s.isoformat(),(s+timedelta(days=6)).isoformat()
