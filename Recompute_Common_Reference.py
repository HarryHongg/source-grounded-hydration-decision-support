from pathlib import Path
import sys,collections,csv
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P/'code/projects/hydration_paper/scripts'))
import evaluate_current_trace_fidelity as a
rows=a.rows(P/'results/current_35_rule_comparison/outputs.xlsx')
groups=collections.defaultdict(dict)
for r in rows:groups[r['Case ID']][r['System']]=r
summary=collections.defaultdict(lambda:[0,0,0]);records=[]
for cid,arms in groups.items():
 state=arms['proposed_full_system']['Structured result JSON']
 prompt=arms['prompted_llm']['Prompt']
 support=a.numeric_tokens(prompt)+a.structured_support(state)
 for arm,r in arms.items():
  tokens=a.numeric_tokens(r['Raw output']);ok=sum(a.is_traceable(t,support) for t in tokens)
  summary[arm][0]+=ok;summary[arm][1]+=len(tokens);summary[arm][2]+=ok==len(tokens)
  records.append({'case':cid,'system':arm,'supported_tokens':ok,'all_tokens':len(tokens),'complete':ok==len(tokens),'unsupported':'; '.join(t[2] for t in tokens if not a.is_traceable(t,support))})
with (P/'Common_Reference_Trace.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
print(dict(summary))
