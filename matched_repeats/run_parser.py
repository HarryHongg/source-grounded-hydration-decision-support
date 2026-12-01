from pathlib import Path
import sys,json,concurrent.futures,time,hashlib
from openpyxl import load_workbook
from openai import OpenAI
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D/'code'))
from projects.hydration_paper.scripts import run_hydration_comparison as base
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--config',type=Path,required=True);args=ap.parse_args()
c=json.loads(args.config.read_text());client=OpenAI(base_url=c['openai_base_url'],api_key=c['openai_api_key'],timeout=180,max_retries=0)
f=D/'parser_cases.xlsx';w=load_workbook(f,read_only=True,data_only=True);rs=list(w.active.values);cases=[dict(zip(rs[0],r)) for r in rs[1:] if r[0]];w.close()
R=D/'parser_results';R.mkdir(exist_ok=True)
def run(case):
 cid=case['Case ID'];f=R/(cid+'.json')
 if f.exists():return json.loads(f.read_text())
 prompt=base.parser_prompt(case['Natural language input']);last=None
 for attempt in range(1,4):
  try:
   response=client.chat.completions.create(model='DeepSeek-V4.1-Flash',messages=[{'role':'user','content':prompt}],temperature=0,top_p=1,seed=20261201,max_tokens=16384)
   raw=response.choices[0].message.content or '';finish=response.choices[0].finish_reason
   j={'case_id':cid,'question':case['Natural language input'],'gold':json.loads(case['Gold variables JSON']),'designated_safety_fields':case['Safety-critical fields'] or '', 'requested_model':'DeepSeek-V4.1-Flash','returned_model':response.model,'seed':20261201,'top_p':1,'temperature':0,'max_tokens':16384,'prompt':prompt,'raw_output':raw,'finish_reason':finish,'attempt':attempt,'usage':response.usage.model_dump() if response.usage else None}
   (R/(cid+f'_attempt{attempt}.json')).write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n')
   if not raw.strip() or finish!='stop':raise ValueError('Incomplete output: '+str(finish))
   try:j['parsed']=base.engine._loads_json_object(raw);j['status']='completed'
   except Exception as e:j['parsed']={};j['status']='schema_failed';j['schema_error']=str(e)[:300]
   f.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n');return j
  except Exception as e:
   last={'case_id':cid,'question':case['Natural language input'],'status':'failed','error':str(e).replace(c['openai_api_key'],'[REDACTED]')[:600]};time.sleep(attempt)
 f.write_text(json.dumps(last,ensure_ascii=False,indent=2)+'\n');return last
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for j in pool.map(run,cases):print(json.dumps({'case':j['case_id'],'status':j['status']},ensure_ascii=False),flush=True)
