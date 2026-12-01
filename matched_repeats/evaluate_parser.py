from pathlib import Path
import json,math,csv
D=Path(__file__).resolve().parent
rs=[json.loads(f.read_text()) for f in sorted((D/'parser_results').glob('PAR-???.json'))];assert len(rs)==20
META={'rule_themes','question_type'}
def eq(a,b):
 if isinstance(a,(int,float)) and not isinstance(a,bool) and isinstance(b,(int,float)) and not isinstance(b,bool):return math.isclose(a,b,rel_tol=1e-6,abs_tol=1e-6)
 if isinstance(a,list) and isinstance(b,list):return {str(x).strip().lower() for x in a}=={str(x).strip().lower() for x in b}
 if isinstance(a,dict) and isinstance(b,dict):return set(a)==set(b) and all(eq(a[k],b[k]) for k in a)
 return str(a).strip().lower()==str(b).strip().lower()
rows=[];tp=fp=fn=critical_ok=critical_n=0
for r in rs:
 g={k:v for k,v in r.get('gold',{}).items() if k not in META and not k.endswith('_note')};p={k:v for k,v in r.get('parsed',{}).items() if k not in META and not k.endswith('_note')}
 match={k for k in g.keys()&p.keys() if eq(g[k],p[k])};a=len(match);b=len(p)-a;c=len(g)-a;tp+=a;fp+=b;fn+=c
 keys={k.strip() for k in r.get('designated_safety_fields','').split(',') if k.strip()};critical_n+=len(keys);critical_ok+=sum(k in match for k in keys)
 rows.append({'case_id':r['case_id'],'status':r['status'],'tp':a,'fp':b,'fn':c,'matched_fields':','.join(sorted(match)),'incorrect_or_missing_fields':','.join(sorted(set(g)-match)),'extra_or_incorrect_fields':','.join(sorted(set(p)-match)),'safety_correct':sum(k in match for k in keys),'safety_total':len(keys)})
p=tp/(tp+fp) if tp+fp else 0;r=tp/(tp+fn) if tp+fn else 0
j={'cases':20,'completed':sum(x['status']=='completed' for x in rows),'tp':tp,'fp':fp,'fn':fn,'precision':p,'recall':r,'f1':2*p*r/(p+r) if p+r else 0,'safety_fields_correct':critical_ok,'safety_fields_total':critical_n,'scope':'Agreement with frozen author labels; not independent clinical accuracy. Failures remain in the registered case count.'}
(D/'parser_summary.json').write_text(json.dumps(j,indent=2)+'\n')
with (D/'parser_evaluation.csv').open('w',newline='') as h:
 w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print(json.dumps(j))
