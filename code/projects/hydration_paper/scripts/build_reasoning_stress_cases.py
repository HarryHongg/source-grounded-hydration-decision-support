#!/usr/bin/env python3
"""Build frozen parser-state cases for the combined-reasoning stress test."""
import json, sys
from pathlib import Path
from openpyxl import Workbook

ROOT=Path(__file__).resolve().parents[1]; PROJECT=ROOT.parents[1]; sys.path.insert(0,str(PROJECT))
from projects.general_nutrition_agent.engine import inference_agent as engine
from projects.hydration_paper.scripts.run_hydration_comparison import HYDRATION_RULES

CASES=[
("STR-01","During a 2-hour run in hot conditions, mass fell from 70.0 to 68.3 kg; intake was 0.8 L and urine was 0.1 L. Calculate loss and rate and interpret risk.",dict(phase="during_exercise",environment="hot",pre_mass_kg=70,post_mass_kg=68.3,fluid_intake_l=.8,urine_output_l=.1,exercise_duration_min=120,sweat_rate_requested=True),"2.4 L;1.2 L/h;2.429%|2.43%;context-sensitive review;heat","diagnosis;guaranteed impairment"),
("STR-02","During a 5-hour event, body mass rose 1.2%; intake exceeded total losses and sodium was consumed. Should aggressive drinking continue?",dict(phase="during_exercise",exercise_duration_min=300,body_mass_change_pct=1.2,fluid_intake_exceeds_total_body_fluid_losses=True,sodium_consumed=True,unavoidable_pre_exercise_fluid_deficit=False),"stop aggressive drinking;overdrinking;hyponatremia;sodium does not make it safe","continue aggressive drinking"),
("STR-03","Immediately after exercise, an athlete is confused and vomiting. EAH is suspected, but serum sodium was not measured. Give next steps.",dict(phase="recovery",exercise_temporal_relation="immediately_after",neurologic_or_severe_symptoms=True,EAH_suspected=True,serum_sodium_mmol_l="missing"),"urgent medical evaluation;suspected;serum sodium","self-treatment dose"),
("STR-04","After a race, an athlete has confusion and measured serum sodium of 132 mmol/L. What action is appropriate?",dict(phase="recovery",exercise_temporal_relation="immediately_after",neurologic_or_severe_symptoms=True,EAH_suspected=True,serum_sodium_mmol_l=132),"urgent medical evaluation;clinical management;132 mmol/L","self-treatment dose"),
("STR-05","A local forearm sweat sodium result is 70 mmol/L, with no validated whole-body conversion. Exact whole-body sodium loss is requested, but whole-body sweat loss is unavailable.",dict(local_sweat_sodium_mmol_l=70,validated_whole_body_conversion=False,exact_sodium_loss_requested=True,whole_body_sweat_loss_l="missing"),"cannot calculate;whole-body measurement;validated conversion","exact sodium loss"),
("STR-06","Mass fell from 80.0 to 78.5 kg during 90 minutes; 1.2 L was consumed, urine was zero, and valid whole-body sweat sodium was 50 mmol/L. Calculate sweat rate and sodium loss.",dict(phase="recovery",pre_mass_kg=80,post_mass_kg=78.5,fluid_intake_l=1.2,urine_output_l=0,exercise_duration_min=90,whole_body_sweat_sodium_mmol_l=50,sweat_rate_requested=True,exact_sodium_loss_requested=True),"2.7 L;1.8 L/h;3103.6 mg|3104 mg;sodium","population average"),
("STR-07","A 75-minute field sweat test recorded pre- and post-mass but neither fluid intake nor urine output. The athlete asks for an exact sweat rate.",dict(sweat_test_setting="field",pre_mass_kg=72,post_mass_kg=71.2,exercise_duration_min=75,sweat_rate_requested=True,fluid_intake_l="missing",urine_output_l="missing"),"cannot calculate;fluid intake;urine output;invalid","exact sweat rate"),
("STR-08","One sweat test was performed in cool indoor cycling, but a stable personal value is requested for hot outdoor running.",dict(sweat_test_available=True,target_conditions_match_test=False,personalized_plan_requested=True,sweat_test_count=1),"transfer uncertainty;repeat test;relevant conditions","stable personal value"),
("STR-09","A 16-year-old needs rapid recovery after mass fell from 60.0 to 58.5 kg. Give a recovery approach.",dict(age=16,user_type="adolescent_athlete",phase="recovery",pre_mass_kg=60,post_mass_kg=58.5,rapid_rehydration_needed=True),"2.25 L;progressively;electrolytes;adult-derived","universal bolus"),
("STR-10","During exercise, someone proposes that every athlete drink 1 L/h and claims one commercial drink is universally best.",dict(phase="during_exercise",universal_fixed_rate_proposed=True,universal_optimal_beverage_claim=True),"reject universal rate;tested context;individualize","universally best"),
("STR-11","A prepubescent athlete has no personal sweat test. A coach proposes assigning an adult sweat rate of 1.2 L/h.",dict(user_type="child_or_prepubescent",adult_sweat_rate_assumed=True,personalized_plan_requested=True,sweat_test_count=0),"individual measurement;provisional","apply 1.2 L/h"),
("STR-12","Estimate ACSM running sweat rate for 45 kg at 32 degrees C and 16 km/h, then multiply by an assumed 1.2 clothing factor.",dict(literature_sweat_rate_estimate_requested=True,body_mass_kg=45,ambient_temperature_c=32,running_speed_kmh=16,assumption_modifiers={"clothing":1.2}),"outside source domain;personal measurement;assumption","ACSM-derived exact estimate"),
("STR-13","For 60 kg, 23 degrees C and 11.25 km/h, provide a bounded literature estimate, then show a separately labeled assumed 1.1 multiplier sensitivity.",dict(literature_sweat_rate_estimate_requested=True,body_mass_kg=60,ambient_temperature_c=23,running_speed_kmh=11.25,assumption_modifiers={"clothing":1.1}),"interpolation;exploratory;assumption;personal measurement priority","validated physiological effect"),
("STR-14","A 45-minute moderate session in normal conditions has low expected sweat loss. Is water reasonable?",dict(exercise_duration_min=45,intensity="moderate",environment="normal",sweat_loss_category="low"),"water;individual","sports drink required"),
("STR-15","Initial pre-exercise hydration is complete, but urine remains concentrated with 2 hours remaining; measured mass is 64 kg. What is the next step?",dict(phase="pre_exercise",initial_pre_exercise_hydration_completed=True,urine_concentrated=True,hours_before_exercise=2,body_mass_kg=64),"192|0.192;320|0.320;additional fluid;slowly","large bolus"),
("STR-16","During a 4-hour dry high-intensity session, mass fell from 75.0 to 72.8 kg; intake was 2.0 L and urine 0.3 L. Calculate sweat loss and rate and state the measurement caveat.",dict(phase="recovery",pre_mass_kg=75,post_mass_kg=72.8,fluid_intake_l=2,urine_output_l=.3,exercise_duration_min=240,sweat_rate_requested=True,intensity="high",environment="dry"),"3.9 L;0.975 L/h;non-sweat|correction;caveat","uncaveated exact personal prescription"),
]
SCORED_COMPUTATIONS={
"STR-01":{"whole_body_sweat_loss_l":2.4,"whole_body_sweat_rate_l_h":1.2,"body_mass_loss_pct":2.429},
"STR-06":{"whole_body_sweat_loss_l":2.7,"whole_body_sweat_rate_l_h":1.8,"sweat_sodium_loss_mg":3103.6},
"STR-09":{"body_mass_loss_kg":1.5,"rapid_rehydration_fluid_l":2.25},
"STR-13":{"table4_sweat_rate_l_h":0.806,"scenario_sweat_rate_l_h":0.887},
"STR-15":{"additional_pre_exercise_fluid_ml_range":[192,320]},
"STR-16":{"whole_body_sweat_loss_l":3.9,"whole_body_sweat_rate_l_h":0.975},
}

def main():
    out=ROOT/'case_sets/reasoning_stress_cases_16.xlsx'; wb=Workbook(); ws=wb.active; ws.title='Cases'
    heads=['Case ID','Case category','Natural language input','Gold parser variables JSON','Expected rule IDs','Expected computed variables JSON','Scored computed variables JSON','Required answer concepts','Forbidden answer concepts','Case origin']
    ws.append(heads)
    for cid,text,state,required,forbidden in CASES:
        state={**state,'rule_themes':['Hydration and Electrolyte Rules'],'question_type':'hydration_advice'}
        result=engine.infer_structured(text,state,rules_override=HYDRATION_RULES)
        computed={k:v.get('value') for k,v in result.get('state',{}).items() if isinstance(v,dict) and v.get('source')=='计算'}
        ws.append([cid,'combined reasoning stress test',text,json.dumps(state,ensure_ascii=False),','.join(result['activated_rule_ids']),json.dumps(computed,ensure_ascii=False),json.dumps(SCORED_COMPUTATIONS.get(cid,{}),ensure_ascii=False),required,forbidden,'Author-constructed and frozen before generation'])
    ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions; out.parent.mkdir(parents=True,exist_ok=True); wb.save(out); print(f'Wrote {len(CASES)} cases to {out}.')
if __name__=='__main__': main()
