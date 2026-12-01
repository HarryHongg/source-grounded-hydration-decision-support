"""Prepare evidence-aware wording inputs while retaining the original inference engine."""
import math

def response_context(result):
    state=result.get('state',{})
    # Calculated negative flags are control defaults, not independently established clinical exclusions.
    visible={k:v for k,v in state.items() if not(isinstance(v,dict) and isinstance(v.get('value'),bool) and v.get('value') is False and v.get('source') not in ['实测','measured'])}
    visible={k:v for k,v in visible.items() if not(isinstance(v,dict) and isinstance(v.get('value'),bool))}
    context={'supported_state':visible,'activated_guidance':result.get('rule_outputs',[])}
    context['interpretation_boundaries']=[
        'Check extracted candidates against the actual case. An inferred flag is not a direct measurement.',
        'No activated rule or a low internal risk score does not establish absence of clinical risk.',
        'An unrecorded pre-exercise deficit remains unknown; lack of documentation does not prove absence.',
        'Body-mass change is an approximate indicator requiring context, not a standalone diagnosis.',
        'A gain suggests possible excess intake under the measurement assumptions; it does not prove measured total fluid balance or establish the pre-exercise state.',
        'An estimated loss rate is a planning reference with uncertainty, not an exact universally safe intake ceiling. Advise adjustment away from excess without inventing a rigid personalized target.',
    ]
    # Make the unit-preserving intermediate of the existing sodium-loss formula explicit.
    active=set(result.get('activated_rule_ids',[]))
    if 'HYE-014' in active:
        a=state.get('whole_body_sweat_loss_l',{}).get('value');b=state.get('whole_body_sweat_sodium_mmol_l',{}).get('value')
        if all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and x>=0 for x in [a,b]):
            context['calculation_steps']=[{'expression':'whole_body_sweat_loss_l * whole_body_sweat_sodium_mmol_l','value':a*b,'unit':'mmol','meaning':'Measured whole-body sodium amount before the existing mg conversion.'}]
    display=[]
    for name,item in state.items():
        if isinstance(item,dict) and item.get('unit')=='mg' and isinstance(item.get('value'),(int,float)) and not isinstance(item.get('value'),bool) and math.isfinite(item['value']):
            g=item['value']/1000.0
            display.append({'quantity':name,'value':g,'unit':'g','expression':name+' / 1000','display_approx_2dp':round(g,2)})
    if display:
        context['canonical_display_conversions']=display
        context['approved_mass_displays']=[{'quantity':v['quantity'],'value':round(v['value']*1000),'unit':'mg','approximate':True,'precision_mg':1} for v in display if abs(v['value']*1000)>=1000]
    return context

VERBALIZER='''Answer the user's single actual decision or requested calculation using the case, source evidence and computed state. Choose the minimum sufficient evidence before writing. Start with the direct answer or immediate action.

FOCUS: Routine yes/no questions normally need at most 90 words; a simple calculation at most 120; a risk interpretation at most 150; a complex emergency at most 180. These are upper guides, not targets: stop as soon as the answer is sufficient. Preserve essential safety and necessary calculation steps. Use at most three short paragraphs or a few action bullets. Avoid repeated conclusion/why/next-steps sections.
- When stating a mass-balance formula or sweat-test method, account for pre/post mass, fluid intake, urine output and duration. Urine output is measured or explicitly zero if none; if unmeasured, label any approximation rather than silently assuming zero.
- When distinguishing two options or rejecting one, name the relevant factual difference and why it matters, rather than merely saying they differ.
- State interim emergency advice for self-directed care pending professional assessment; do not imply a blanket prohibition of clinician-directed treatment.
- When rejecting a proposed plan, state its principal consequence and a concrete alternative, not merely that individualization is needed. Give the useful measurement method or conservative interim action if the question asks how to proceed.
- For a risk finding, distinguish what the observation establishes from what remains unknown, and finish with one proportionate practical recommendation. A definition plus a generic emergency warning is not sufficient if a routine action can be stated from the evidence.
- Treat body-mass gain as suggestive, not proof of a measured excess, unless the case independently reports intake versus total losses. If pre-exercise fluid status is undocumented, explicitly say it is unknown. A measured mass decrease suggests water loss under measurement assumptions; it is not an independently measured fluid deficit.
- When loss rate is explicitly an estimate, use it to explain why an existing excessive plan needs adjustment; do not turn that estimate into an exact safe drinking prescription.
- State cessation of the current excessive drinking plan plainly, not merely stopping further increases. For asymptomatic body-mass gain alone, stop the aggressive schedule and reassess; do not impose a categorical ban on all fluid. Reserve withholding further self-administered fluid for suspected hyponatremia with concerning symptoms pending urgent clinical care.
- In sodium-loss calculations explicitly show volume × concentration = mmol, then mmol × 22.99 mg/mmol = mg. Retain the exact computed mg value; put an approximation sign before rounded gram displays. Distinguish sodium mass from salt mass. Use only the supplied computed units and conversions; do not add fluid-ounce or other unsupplied conversions.
- Include no missing-data list or numerical-prescription disclaimer when the requested task does not need a personalized quantity.
- Mention a biochemical threshold when interpreting a reported laboratory value, rather than adding it to every hydration warning.
- In an emergency, give immediate actions and the diagnostic boundary. Future training plans belong only in a question asking about future planning.
- Explain an existing excessive plan with concrete action, without inventing a precise safe target.
- Treat body-mass change and guideline risk flags as contextual indicators. They do not prove a measured fluid balance, a pre-exercise state or a clinical diagnosis. Keep unknown pre-exercise status unknown.

EVIDENCE AND STATE:
- Case statements take priority over parser inferences. Describe absent documentation as unknown rather than absent. Do not turn a computed default into an established clinical negative.
- Use the supplied evidence only for the definitions, thresholds and applicability needed by the actual question. A reported laboratory value calls for its relevant biochemical boundary; an immediate-action emergency question without a laboratory value calls for urgent action and a suspected-versus-confirmed diagnostic boundary rather than a threshold lecture. Do not equate lack of rule activation with absence of risk. Keep biochemical definitions, suspicion, symptoms and confirmed diagnosis distinct.
- For numerical calculations use the computed values and unit-preserving steps. Evidence thresholds may be quoted with their source meaning; do not invent personalized quantities or perform unsupported conversions. Explain compatible required inputs if the requested calculation is blocked.
- Give concrete, usable next steps when the question asks how to plan or measure. In ordinary routine situations, answer directly without unrelated testing lists or emergency scenarios.
- When current intake is excessive, explicitly address the existing excessive plan, not only whether to increase it. When severe symptoms require emergency assessment, put that action first and avoid vague drinking adjustments or self-directed treatment instructions. Suspected hyponatremia with confusion or repeated vomiting requires emergency help rather than self-administered fluid or salt treatment.
- Use only limitations needed for this question. Avoid naming internal rules, activation status, internal risk scores or engine field names.
- Write in English. Preserve all essential safety actions and qualify physiological interpretations appropriately.

Case:
{case_text}

Evidence reference (shared with the rule-prompted comparator):
{rules_text}

Computed and provenance-aware context:
{result_json}
'''
