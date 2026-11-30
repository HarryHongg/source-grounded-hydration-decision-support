#!/usr/bin/env python3
"""Run a parser-fixed executor isolation with a shared record schema and verbalizer."""
import argparse,json,sys,time
from pathlib import Path
from openpyxl import Workbook,load_workbook
ROOT=Path(__file__).resolve().parents[1]; PROJECT=ROOT.parents[1];sys.path.insert(0,str(PROJECT))
PACKAGE_ROOT=ROOT.parents[2] if (ROOT.parents[2]/'case_sets').exists() else ROOT
from projects.general_nutrition_agent.engine import inference_agent as engine
from projects.hydration_paper.scripts.run_hydration_comparison import HYDRATION_RULES,api_client,call_llm,detect_case_language,load_cases,load_config
from projects.hydration_paper.scripts.run_validator_ablation import validate_and_retry

SYSTEMS=('generative_raw','generative_validated','symbolic_raw','symbolic_validated')
SCHEMA='''{"activated_rule_ids":["HYE-000"],"computed_values":{"output_variable":{"value":1.0,"unit":"L"}},"actions":[{"effect":"INFO|ALLOW|WARN|BLOCK","message":"..."}],"missing_inputs":[]}'''

def args():
 p=argparse.ArgumentParser();p.add_argument('--cases',type=Path,default=PACKAGE_ROOT/'case_sets/reasoning_stress_cases_16.xlsx');p.add_argument('--output',type=Path,default=PACKAGE_ROOT/'results/executor_conformance/outputs.xlsx');p.add_argument('--config',type=Path,default=PROJECT/'projects/general_nutrition_agent/engine/config.json');p.add_argument('--run',action='store_true');p.add_argument('--resume',action='store_true');p.add_argument('--case-id',action='append');return p.parse_args()
def load_old(p):
 if not p.exists():return {}
 ws=load_workbook(p,data_only=True)['Isolation'];h=[c.value for c in ws[1]];return {(str(r[0]),str(r[1])):dict(zip(h,r)) for r in ws.iter_rows(min_row=2,values_only=True)}
def save(p,rows):
 h=['Case ID','System','Status','Model','Natural language input','Parser JSON','Execution record JSON','Prompt','Initial output','Final output','Initial numeric fidelity','Final numeric fidelity','Retry count','Error'];w=Workbook();s=w.active;s.title='Isolation';s.append(h)
 for k in sorted(rows):s.append([rows[k].get(x,'') for x in h])
 s.freeze_panes='A2';s.auto_filter.ref=s.dimensions;p.parent.mkdir(parents=True,exist_ok=True);w.save(p)
def complete(r):return bool(r and r.get('Status')=='completed' and str(r.get('Final output') or '').strip())
def symbolic_record(result):
 values={k:{'value':v.get('value'),'unit':v.get('unit','')} for k,v in result.get('state',{}).items() if isinstance(v,dict) and v.get('source')!='实测'}
 actions=[{'effect':x.get('effect','INFO'),'message':x.get('message','')} for x in result.get('rule_outputs',[]) if x.get('message')]
 return {'activated_rule_ids':result.get('activated_rule_ids',[]),'computed_values':values,'actions':actions,'missing_inputs':result.get('missing_inputs',[])}
def canonical(record):
 lines=[]
 for k,v in record.get('computed_values',{}).items():
  if isinstance(v,dict):lines.append(f"{k}: {v.get('value')} {v.get('unit','')}".strip())
 return '\n'.join(lines)
def valid_record(record):
 if not isinstance(record,dict) or set(record)!={'activated_rule_ids','computed_values','actions','missing_inputs'}:return False
 if not isinstance(record['activated_rule_ids'],list) or not all(isinstance(x,str) for x in record['activated_rule_ids']):return False
 if not isinstance(record['computed_values'],dict) or not all(isinstance(v,dict) and set(v)=={'value','unit'} and isinstance(v['unit'],str) for v in record['computed_values'].values()):return False
 if not isinstance(record['actions'],list) or not all(isinstance(v,dict) and set(v)=={'effect','message'} and v['effect'] in {'INFO','ALLOW','WARN','BLOCK'} and isinstance(v['message'],str) for v in record['actions']):return False
 return isinstance(record['missing_inputs'],list) and all(isinstance(x,str) for x in record['missing_inputs'])
def call_executor(client,cfg,prompt,max_attempts=3):
 """Request a compact JSON execution record with enough completion budget for reasoning."""
 last=''
 for attempt in range(1,max_attempts+1):
  try:
   response=client.chat.completions.create(model=cfg.get('model','gpt-4o-mini'),messages=[{'role':'user','content':prompt}],temperature=0,max_tokens=max(8000,int(cfg.get('max_tokens',8000))),response_format={'type':'json_object'})
  except Exception as exc:
   last=f'{type(exc).__name__}: {exc}'
   if attempt==max_attempts:raise
   time.sleep(attempt);continue
  choice=response.choices[0];raw=choice.message.content or ''
  if raw.strip():
   try:
    record=engine._loads_json_object(raw)
    if valid_record(record):return record
    last='record failed typed execution schema'
   except Exception as exc:last=f'invalid JSON ({exc})'
  else:last=f'empty content; finish_reason={getattr(choice,"finish_reason",None)}'
  if attempt<max_attempts:time.sleep(attempt)
 raise RuntimeError(f'Executor record generation failed after {max_attempts} attempts: {last}')
def main():
 a=args();cases=load_cases(a.cases)
 if a.case_id:cases=[c for c in cases if c['Case ID'] in set(a.case_id)]
 cfg=load_config(a.config);client=api_client(cfg) if a.run else None;rows=load_old(a.output) if a.resume else {};rules=(ROOT/'knowledge_base/hydration_electrolyte_rules.md').read_text()
 for i,c in enumerate(cases,1):
  cid,text=c['Case ID'],c['Natural language input'];parsed_text=str(c.get('Gold parser variables JSON') or '')
  try:
   parsed=engine._loads_json_object(parsed_text);result=engine.infer_structured(text,parsed,rules_override=HYDRATION_RULES);srec=symbolic_record(result)
   if not valid_record(srec):raise RuntimeError('deterministic record failed typed execution schema')
   records={'symbolic':srec}
   gkey=(cid,'generative_raw');stored=rows.get(gkey,{}).get('Execution record JSON')
   if stored:
    candidate=json.loads(stored)
    if not valid_record(candidate):raise RuntimeError('stored generative record failed typed execution schema; rerun this case')
    records['generative']=candidate
   elif a.run:
    ep=f'''Apply the rules to the frozen parsed JSON. Return one compact JSON object only in this schema:\n{SCHEMA}\nInclude only activated rules, task-relevant computed values, applicable actions, and genuinely missing required inputs. Computed-value keys must use the exact snake_case output variable names written in the rules (for example whole_body_sweat_loss_l, whole_body_sweat_rate_l_h, sweat_sodium_loss_mg, rapid_rehydration_fluid_l, table4_sweat_rate_l_h, and scenario_sweat_rate_l_h). Never use placeholder or shortened keys such as variable, sweat_rate, or sodium_loss. Use only listed rule IDs and calculate only supported values. Keep action messages concise.\nCase:\n{text}\nParsed JSON:\n{parsed_text}\nRules:\n{rules}'''
    records['generative']=call_executor(client,cfg,ep)
   for arch,record in records.items():
    record_text=json.dumps(record,ensure_ascii=False);lang=detect_case_language(text)
    prompt=f'''Answer in {lang} using only the execution record. Include requested final calculations, applicable warnings, missing-input requests, and scope limits. Do not mention rule IDs. Do not add numbers absent from the case or execution record.\nCase:\n{text}\nExecution record:\n{record_text}'''
    rawkey,valkey=(cid,arch+'_raw'),(cid,arch+'_validated');initial=str(rows.get(rawkey,{}).get('Initial output') or '')
    if not initial and a.run:print(f'[{i}/{len(cases)}] {cid} {arch}',flush=True);initial=call_llm(client,cfg,prompt,0.1)
    if not initial:continue
    support=text+'\n'+canonical(record);base={'Case ID':cid,'Model':cfg.get('model',''),'Natural language input':text,'Parser JSON':parsed_text,'Execution record JSON':record_text,'Prompt':prompt,'Initial output':initial,'Error':''}
    from projects.hydration_paper.scripts.run_validator_ablation import numeric_fidelity_with_support
    ok=numeric_fidelity_with_support(initial,support)[0];rows[rawkey]={**base,'System':rawkey[1],'Status':'completed','Final output':initial,'Initial numeric fidelity':ok,'Final numeric fidelity':ok,'Retry count':0}
    if a.run and not complete(rows.get(valkey)):
     final,_,iok,retries,_,fok=validate_and_retry(client,cfg,initial,prompt,lang,support)
     if not str(final or '').strip():raise RuntimeError('empty validated output')
     rows[valkey]={**base,'System':valkey[1],'Status':'completed','Final output':final,'Initial numeric fidelity':iok,'Final numeric fidelity':fok,'Retry count':retries}
   save(a.output,rows)
  except Exception as e:
   print(f'[{i}/{len(cases)}] {cid} error: {e}',flush=True);save(a.output,rows)
 save(a.output,rows);print(f'Wrote {len(rows)} rows to {a.output}.')
if __name__=='__main__':main()
