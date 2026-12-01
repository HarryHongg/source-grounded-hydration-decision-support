"""Run the frozen 18-case comparison with shared validation and three fixed seeds."""
from pathlib import Path
import argparse,collections,concurrent.futures,csv,hashlib,json,re,sys,threading,time
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'code'))
from projects.hydration_paper.scripts import run_hydration_comparison as base
from projects.hydration_paper.scripts import evaluate_current_trace_fidelity as audit

POLICY=json.loads((ROOT/'prompt_policy.json').read_text())
base.BASE_PROMPT=POLICY['base_prompt']
base.VERBALIZER_PROMPT=POLICY['verbalizer_prefix']+'NUMERIC FIDELITY CONTRACT:'+base.VERBALIZER_PROMPT.split('NUMERIC FIDELITY CONTRACT:',1)[1]

CONTRACT='''\nOUTPUT CONTRACT: Answer in English. Preserve case facts, applicable evidence limits, missing information and essential warnings. Numerical values must be supported by stated data, applicable evidence or valid calculations from those inputs. Do not guess missing measurements or expose internal rule IDs. The same numerical and language checker applies to every method.\n'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--config',type=Path,required=True)
 p.add_argument('--model',default='DeepSeek-V4.1-Flash')
 p.add_argument('--run',action='store_true')
 p.add_argument('--workers',type=int,default=3)
 args=p.parse_args()
 cfg=json.loads(args.config.read_text())
 cases=base.load_cases(ROOT/'cases.xlsx')
 rules=(ROOT/'code/projects/hydration_paper/knowledge_base/hydration_electrolyte_rules.md').read_text()
 out=ROOT/'results';out.mkdir(exist_ok=True)
 seeds=[20261201,20261202,20261203]
 protocol={'model':args.model,'seeds':seeds,'top_p':1,'parser_temperature':0,'initial_wording_temperature':.1,'rewrite_temperature':0,'max_tokens':16384,'max_answer_rewrites':2,'transport_attempts':3,'cases':len(cases),'arms':list(base.SYSTEMS),'runs':3,'expected_conditions':len(cases)*9,'reference':'Identical per-case support for every arm: full rule/grid prompt plus deterministic state from the frozen reference parser JSON. This is an implementation-derived reference.','evidence_access':base.EVIDENCE_ACCESS,'retry_exhaustion':'Retain last answer with failed flags and keep condition in denominator.','human_assessment_seed':20261201,'prompt_policy_sha256':hashlib.sha256((ROOT/'prompt_policy.json').read_bytes()).hexdigest(),'case_sha256':hashlib.sha256((ROOT/'cases.xlsx').read_bytes()).hexdigest(),'readable_rules_sha256':hashlib.sha256(rules.encode()).hexdigest()}
 def save(path,obj):
  temp=path.with_suffix('.tmp');temp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n');temp.replace(path)
 if (ROOT/'protocol.json').exists():
  assert json.loads((ROOT/'protocol.json').read_text())==protocol,'Protocol changed: use a separate output directory.'
 else:save(ROOT/'protocol.json',protocol)
 if not args.run:
  print('Prepared',protocol['expected_conditions'],'conditions; no API requests.');return
 from openai import OpenAI
 client=OpenAI(base_url=cfg['openai_base_url'],api_key=cfg['openai_api_key'],timeout=180,max_retries=0)
 lock=threading.Lock();stats={'requests':0}
 def request(prompt,temp,seed,stem,stage):
  for attempt in range(3):
   start=time.monotonic()
   try:
    r=client.chat.completions.create(model=args.model,messages=[{'role':'user','content':prompt}],temperature=temp,top_p=1,seed=seed,max_tokens=16384)
    record={'requested_model':args.model,'returned_model':r.model,'temperature':temp,'seed':seed,'top_p':1,'max_tokens':16384,'attempt':attempt+1,'elapsed_seconds':time.monotonic()-start,'finish_reason':r.choices[0].finish_reason,'usage':r.usage.model_dump() if r.usage else None,'content':r.choices[0].message.content or ''}
    save(out/(stem+'_'+stage+'_request.json'),record)
    with lock:stats['requests']+=1
    if not record['content'].strip() or record['finish_reason']!='stop':raise ValueError('Incomplete generation: '+str(record['finish_reason']))
    return record['content']
   except Exception as e:
    message=str(e).replace(cfg['openai_api_key'],'[REDACTED]')[:1000]
    save(out/(stem+'_'+stage+f'_error{attempt+1}.json'),{'error':type(e).__name__,'message':message})
    if attempt==2:raise RuntimeError(message) from None
    time.sleep(2**attempt)
 def run(case,arm,seed):
  cid=case['Case ID'];stem=f'{seed}_{cid}_{arm}';path=out/(stem+'.json')
  if path.exists():
   old=json.loads(path.read_text())
   if old.get('status')=='completed':return old
  rec={'case_id':cid,'arm':arm,'seed':seed,'status':'started','rewrites':0,'question':case['Natural language input']}
  try:
   text=case['Natural language input'];gold=json.loads(case['Gold parser variables JSON'])
   ref=base.engine.infer_structured(text,gold,rules_override=base.HYDRATION_RULES)
   evidence=base.RULE_PROMPT.format(base_prompt=base.BASE_PROMPT.format(case_text=text),rules_text=rules)
   support=audit.numeric_tokens(evidence)+audit.structured_support(json.dumps(ref,ensure_ascii=False))
   rec['reference_state']=ref
   if arm=='pure_llm':prompt=base.BASE_PROMPT.format(case_text=text)+CONTRACT
   elif arm=='prompted_llm':prompt=evidence+CONTRACT
   else:
    raw=request(base.parser_prompt(text),0,seed,stem,'parse');rec['parser_raw']=raw
    parsed=base.engine._loads_json_object(raw);rec['parsed_variables']=parsed
    state=base.engine.infer_structured(text,parsed,rules_override=base.HYDRATION_RULES);rec['structured_state']=state
    prompt=base.VERBALIZER_PROMPT.format(case_text=text,result_json=json.dumps(state,ensure_ascii=False),required_language='English')+CONTRACT
   rec['prompt']=prompt
   def check(answer):
    tokens=audit.numeric_tokens(answer);bad=[t[2] for t in tokens if not audit.is_traceable(t,support)]
    return {'language':base.language_matches(answer,'English'),'numeric':not bad,'unsupported':bad,'supported_tokens':len(tokens)-len(bad),'all_tokens':len(tokens)}
   answer=request(prompt,.1,seed,stem,'initial');rec['initial_answer']=answer;rec['initial_check']=check(answer);final=rec['initial_check']
   while not(final['language'] and final['numeric']) and rec['rewrites']<2:
    rec['rewrites']+=1
    feedback='\nOUTPUT CHECK FAILED. Rewrite the complete answer in English. Remove unsupported numerical expressions: '+', '.join(final['unsupported'])+'. Preserve supported facts, applicability, missing information and essential warnings. Do not mention validation.\nPrevious answer:\n'+answer
    answer=request(prompt+feedback,0,seed,stem,f'rewrite{rec["rewrites"]}');final=check(answer)
   rec.update(answer=answer,final_check=final,status='completed',answer_concepts_hit=audit.criterion_hit(answer,case.get('Required answer concepts')),warning_concepts_hit=audit.criterion_hit(answer,case.get('Required warning concepts')),rule_ids_disclosed=bool(re.search(r'HYE[-\u2010\u2011\u2012\u2013\u2014\u2212\u00ad]?\d+',answer,re.I)))
  except Exception as e:rec.update(status='failed',error=str(e).replace(cfg['openai_api_key'],'[REDACTED]')[:1000])
  save(path,rec);return rec
 jobs=[(case,arm,seed) for seed in seeds for case in cases for arm in base.SYSTEMS]
 done=failed=0
 with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
  futures=[pool.submit(run,*j) for j in jobs]
  for f in concurrent.futures.as_completed(futures):
   rec=f.result();done+=1;failed+=rec['status']!='completed'
   print(json.dumps({'done':done,'total':len(jobs),'failed':failed,'case':rec['case_id'],'arm':rec['arm'],'seed':rec['seed'],'status':rec['status'],'requests':stats['requests'],'error':rec.get('error')},ensure_ascii=False),flush=True)
   if done==3 and failed==3:
    for pending in futures:pending.cancel()
    raise RuntimeError('First three conditions failed. Correct service/configuration before resuming.')
 print('Completed',done,'conditions;',failed,'failed.')
if __name__=='__main__':main()
