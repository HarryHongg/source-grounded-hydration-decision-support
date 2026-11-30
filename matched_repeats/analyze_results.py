"""Summarize all registered conditions, retaining failures in each denominator."""
from pathlib import Path
import collections,csv,json,math,random,statistics
ROOT=Path(__file__).resolve().parent
protocol=json.loads((ROOT/'protocol.json').read_text())
seeds=protocol['seeds'];arms=protocol['arms']
from openpyxl import load_workbook
cases=[r[0] for r in list(load_workbook(ROOT/'cases.xlsx',read_only=True,data_only=True).active.values)[1:] if r[0]]
records=[]
for seed in seeds:
 for cid in cases:
  for arm in arms:
   p=ROOT/'results'/f'{seed}_{cid}_{arm}.json'
   records.append(json.loads(p.read_text()) if p.exists() else {'seed':seed,'case_id':cid,'arm':arm,'status':'not_run'})
def success(r,key):
 if r.get('status')!='completed':return 0
 c=r.get(key,{})
 return int(bool(c.get('numeric')) and bool(c.get('language')))
def ci(k,n):
 z=1.959963984540054;d=1+z*z/n;m=(k/n+z*z/(2*n))/d;h=z*math.sqrt(k/n*(1-k/n)/n+z*z/(4*n*n))/d
 return [max(0,m-h),min(1,m+h)]
summary={'expected':len(records),'completed':sum(r['status']=='completed' for r in records),'failed':sum(r['status']=='failed' for r in records),'not_run':sum(r['status']=='not_run' for r in records),'model':protocol['model'],'seeds':seeds,'systems':{},'uncertainty':'Wilson intervals summarize condition counts; three runs share the same eighteen constructed cases. Seed-level t intervals describe variation across these three runs, conditional on this fixed case set. No population or clinical-accuracy inference.'}
flat=[]
for arm in arms:
 rr=[r for r in records if r['arm']==arm];n=len(rr)
 init=sum(success(r,'initial_check') for r in rr);final=sum(success(r,'final_check') for r in rr)
 perrun=[]
 for seed in seeds:
  x=[r for r in rr if r['seed']==seed];perrun.append({'seed':seed,'completed':sum(r['status']=='completed' for r in x),'initial_pass':sum(success(r,'initial_check') for r in x),'final_pass':sum(success(r,'final_check') for r in x),'denominator':len(x),'rewrites':sum(r.get('rewrites',0) for r in x)})
 props=[x['final_pass']/x['denominator'] for x in perrun];mean=statistics.mean(props);half=4.302652729911275*statistics.stdev(props)/math.sqrt(3)
 summary['systems'][arm]={'conditions':n,'initial_pass':init,'final_pass':final,'initial_wilson95':ci(init,n),'final_wilson95':ci(final,n),'per_run':perrun,'final_seed_mean_t95':[max(0,mean-half),min(1,mean+half)],'rewrites':sum(r.get('rewrites',0) for r in rr),'numeric_free_final':sum(r.get('status')=='completed' and r.get('final_check',{}).get('all_tokens')==0 for r in rr),'supported_tokens':sum(r.get('final_check',{}).get('supported_tokens',0) for r in rr),'all_tokens':sum(r.get('final_check',{}).get('all_tokens',0) for r in rr),'answer_criteria_hits':sum(r.get('answer_concepts_hit') is True for r in rr),'warning_criteria_hits':sum(r.get('warning_concepts_hit') is True for r in rr),'warning_criteria_applicable':sum(isinstance(r.get('warning_concepts_hit'),bool) for r in rr)}
 for r in rr:flat.append({'seed':r['seed'],'case_id':r['case_id'],'arm':arm,'status':r['status'],'initial_pass':success(r,'initial_check'),'final_pass':success(r,'final_check'),'rewrites':r.get('rewrites',0),'supported_tokens':r.get('final_check',{}).get('supported_tokens',0),'all_tokens':r.get('final_check',{}).get('all_tokens',0),'answer_criteria_hit':r.get('answer_concepts_hit',''),'warning_criteria_hit':r.get('warning_concepts_hit',''),'error':r.get('error','')})
for arm in arms:
 v=summary['systems'][arm]
 props=[r['initial_pass']/r['denominator'] for r in v['per_run']]
 mean=statistics.mean(props);half=4.302652729911275*statistics.stdev(props)/math.sqrt(3)
 v['initial_seed_mean_t95']=[max(0,mean-half),min(1,mean+half)]
(ROOT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
with (ROOT/'condition_results.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(flat[0]));w.writeheader();w.writerows(flat)
print(json.dumps(summary,indent=2))
