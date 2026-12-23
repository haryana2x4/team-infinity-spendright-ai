"""Numeric equivalence only. This cannot prove that a claim has the right context."""
import re,unicodedata,math
from decimal import Decimal as D
from collections.abc import Mapping
pattern=re.compile(r'(?<![\w])(?P<sign>[-+]?)\s*(?:₹\s*|INR\s*|\$\s*)?(?P<num>\d+(?:,\d+)*(?:\.\d+)?|\.\d+)(?:\s*(?P<unit>lakh[s]?|lac[s]?|million|thousand|[klm]|%|percent)(?![a-z]))?',re.I)
def figures(s):
    for m in pattern.finditer(unicodedata.normalize('NFKC',s).replace('−','-')):
        value=D(m['sign']+m['num'].replace(',',''))
        unit=(m['unit'] or '').lower()
        scale=100000 if unit.startswith('l') else 1000000 if unit.startswith('m') else 1000 if unit in ('k','thousand') else 1
        yield m.group().strip(),value*scale,unit in ('%','percent')
def numbers(payload):
    if isinstance(payload,Mapping):
        for v in payload.values():yield from numbers(v)
    elif isinstance(payload,(list,set,tuple,frozenset)):
        for v in payload:yield from numbers(v)
    elif isinstance(payload,str):
        for _,v,pct in figures(payload):yield v
    elif type(payload) in (float,int,D) and math.isfinite(payload):yield D(str(payload))
def offending(reply,allowed_numbers=()):
    allowed=set(numbers(allowed_numbers))
    def close(v,a):return abs(v-a)<=abs(a)*D('.01')
    return [raw for raw,v,pct in figures(reply) if not any(close(v,a) or (pct and abs(a)<=1 and close(v/100,a)) for a in allowed)]
def grounded(reply,allowed_numbers=()):
    return not offending(reply,allowed_numbers)
