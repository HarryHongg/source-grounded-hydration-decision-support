from pathlib import Path
import sys,json
import numeric_audit as audit
from response_context import response_context
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'code'))
from projects.hydration_paper.scripts import run_hydration_comparison as base
base.BASE_PROMPT=json.loads((R/'prompt_policy.json').read_text())['base_prompt']
RULES=(R/'code/projects/hydration_paper/knowledge_base/hydration_electrolyte_rules.md').read_text()
REWRITE='\nRewrite in English, preserving the direct answer, useful reasoning and necessary safety action. Remove unsupported numeric expressions: '
def support_for(question,reference):
    ctx=response_context(reference)
    typed={str(i):v for i,v in enumerate(ctx.get('calculation_steps',[]))}
    for i,v in enumerate(ctx.get('canonical_display_conversions',[])):
        typed['g'+str(i)]={'value':v['value'],'unit':'g'}
        typed['rounded_g'+str(i)]={'value':v['display_approx_2dp'],'unit':'g'}
    for i,v in enumerate(ctx.get('approved_mass_displays',[])):typed['mg'+str(i)]=v
    support=audit.numeric_tokens(base.RULE_PROMPT.format(base_prompt=base.BASE_PROMPT.format(case_text=question),rules_text=RULES))+audit.structured_support(json.dumps(reference,ensure_ascii=False))+audit.structured_support(json.dumps({'state':typed},ensure_ascii=False))
    # Some measured engine fields have an empty unit; recover it from their schema key.
    suffixes=[('_mmol_l','mmol/l'),('_l_h','l/h'),('_mg','mg'),('_kg','kg'),('_ml','ml'),('_l','l'),('_min','minute')]
    for name,item in reference.get('state',{}).items():
        if not isinstance(item,dict):continue
        value=item.get('value')
        if not isinstance(value,(int,float)) or isinstance(value,bool):continue
        if not item.get('unit'):
            for suffix,unit in suffixes:
                if name.endswith(suffix):support.append((float(value),unit,f'{name}: {value} {unit}'));break
    # Exact SI/time unit equivalences apply identically to every condition.
    conversions={'ml':[(.001,'l')],'l':[(1000,'ml')],'mg':[(.001,'g')],'g':[(1000,'mg')],'minute':[(1/60,'hour')],'hour':[(60,'minute')],'l/h':[(1/60,'l/min'),(1000/60,'ml/min'),(1000,'ml/h')],'l/min':[(60,'l/h'),(1000,'ml/min')],'ml/min':[(60/1000,'l/h'),(.001,'l/min')]}
    for value,unit,origin in list(support):
        for factor,target in conversions.get(unit,[]):support.append((value*factor,target,'exact conversion of '+origin))
    # The uncorrected body-mass sweat-loss method uses this stated water-equivalent approximation.
    if isinstance(reference.get('state',{}).get('whole_body_sweat_loss_l',{}).get('value'),(int,float)):
        support.extend([(1.,'kg','mass-balance water-equivalent assumption'),(1.,'l','mass-balance water-equivalent assumption')])
        amount=reference['state']['whole_body_sweat_loss_l']['value']
        support.append((float(amount),'kg','water-equivalent sweat-loss mass'))
        state=reference['state'];pre=state.get('pre_mass_kg',{}).get('value');post=state.get('post_mass_kg',{}).get('value')
        if all(isinstance(v,(int,float)) and not isinstance(v,bool) for v in [pre,post]):
            delta=pre-post
            support.extend([(delta,'kg','pre minus post mass'),(delta,'l','water-equivalent pre minus post mass')])
    return support
def check(answer,question,reference):
    support=support_for(question,reference)
    ts=audit.numeric_tokens(answer)
    bad=[t[2] for t in ts if not audit.is_traceable(t,support)]
    return {'language':base.language_matches(answer,'English'),'numeric':not bad,'unsupported':bad,'recognized_numeric_tokens':len(ts)}
