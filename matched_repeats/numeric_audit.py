"""Unit-aware fidelity audit with explicit, shared deterministic display values."""
import re,json,sys
from pathlib import Path
P=Path(__file__).resolve().parent/'code'
if str(P) not in sys.path:sys.path.insert(0,str(P))
from projects.hydration_paper.scripts import evaluate_current_trace_fidelity as legacy
NUMBER_UNIT=re.compile(r'(?<![\w.,])((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)\s*(mL\s*(?:/|per\s+)\s*kg|mmol/L|(?:mL|L)\s*(?:/|per\s+)\s*(?:hours?|hrs?|h|minutes?|mins?|min)|km/h|mL|mmol|mg|kg|g|L|%|minutes?|mins?|hours?|hrs?|°C|degrees?\s*C)(?![A-Za-z])',re.I)
def normalize_unit(unit):
    value=legacy.normalize_unit(unit)
    for stem in ['ml','l']:
        for suffix in ['hour','hours','hr','hrs','h']:
            if value==stem+'/'+suffix:return stem+'/h'
        for suffix in ['minute','minutes','min','mins']:
            if value==stem+'/'+suffix:return stem+'/min'
    return value
def numeric_tokens(text):
 return [(float(m.group(1).replace(',','')),normalize_unit(m.group(2)),m.group(0)) for m in NUMBER_UNIT.finditer(legacy.normalize_text(str(text)))]
import types
_support_globals=dict(legacy.structured_support.__globals__)
_support_globals['numeric_tokens']=numeric_tokens
_support=types.FunctionType(legacy.structured_support.__code__,_support_globals)
def structured_support(text):
    return _support(text)
is_traceable=legacy.is_traceable
