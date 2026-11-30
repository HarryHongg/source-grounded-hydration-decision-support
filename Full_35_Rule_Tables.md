## Original evaluation corpus

### HYE-001
Name: Pre-exercise fluid intake four hours before activity
Trigger: phase = pre_exercise AND hours_before_exercise >= 4 AND body_mass_kg is a known number
Action: Recommend approximately 5-7 mL/kg fluid, consumed slowly; compute only when measured body mass is available
Applicability: {"population": ["physically_active_people"], "exercise_context": ["pre_exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Operational starting guidance for generally healthy athletes; individual medical fluid restrictions take precedence."}
Executable sources: ACSM_2007: PDF p. 9; Hydration Before Exercise
Original decisions: Original reviewer: Revise

### HYE-002
Name: Additional pre-exercise fluid when hydration remains inadequate
Trigger: phase = pre_exercise AND initial_pre_exercise_hydration_completed = true AND 1.5 <= hours_before_exercise <= 2.5 [author-defined operational window for about 2 h] AND (urine_absent = true OR urine_concentrated = true) AND body_mass_kg is a known number
Action: Recommend approximately 3-5 mL/kg additional fluid, consumed slowly, when measured body mass is available
Applicability: {"population": ["physically_active_people"], "exercise_context": ["pre_exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Follow-up after the initial pre-exercise hydration step when urine remains absent or concentrated and measured body mass is available. The 1.5-2.5 h trigger is an author-defined operational window for the source wording 'about 2 h'."}
Executable sources: ACSM_2007: PDF p. 9; Hydration Before Exercise
Original decisions: Original reviewer: Revise

### HYE-003
Name: Exact pre-exercise target requires measured body mass
Trigger: phase = pre_exercise AND body_mass_kg is missing or uncertain
Action: Do not calculate an exact mL target; request measured body mass
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: ACSM_2007: PDF p. 9; Hydration Before Exercise
Original decisions: Original reviewer: Accept

### HYE-004
Name: Estimate whole-body sweat loss from mass balance
Trigger: pre_mass_kg, post_mass_kg, fluid_intake_l, and urine_output_l are known numbers
Action: whole_body_sweat_loss_l = pre_mass_kg - post_mass_kg + fluid_intake_l - urine_output_l; flag potential non-sweat mass-loss correction for exercise >2-3 h, high intensity, or dry conditions
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF pp. 2, 4-5; Equations and Practical Applications
Original decisions: Original reviewer: Revise

### HYE-005
Name: Calculate whole-body sweat rate
Trigger: whole_body_sweat_loss_l is computed AND duration_h > 0
Action: whole_body_sweat_rate_l_h = whole_body_sweat_loss_l / duration_h
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF pp. 2, 5; Equations and Practical Applications
Original decisions: Original reviewer: Accept

### HYE-006
Name: Sweat-rate calculation requires complete measured inputs
Trigger: sweat_rate_requested = true AND any required mass-balance input is missing or uncertain
Action: Do not output an exact sweat rate; request the missing measurements
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF pp. 4-5; Table 3
Original decisions: Original reviewer: Accept

### HYE-007
Name: Sweat tests are condition-specific
Trigger: sweat_test_available = true AND target_conditions differ from test_conditions
Action: Flag transfer uncertainty and recommend a test under relevant conditions
Applicability: {"population": ["physically_active_people"], "exercise_context": ["sweat_testing"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Applies when a previous test is transferred to a different exercise or environmental condition."}
Executable sources: BAKER_2016: PDF pp. 4-6; Tables 3-4 and Summary
Original decisions: Original reviewer: Accept

### HYE-008
Name: Repeat sweat testing for personalization
Trigger: personalized_plan_requested = true AND sweat_test_count < 2
Action: Treat a single test as provisional and repeat under relevant conditions
Applicability: {"population": ["physically_active_people"], "exercise_context": ["personalized_sweat_testing"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Applies when a stable individualized estimate is requested."}
Executable sources: BAKER_2016: PDF pp. 4-6; Tables 3-4 and Summary
Original decisions: Original reviewer: Accept

### HYE-010
Name: Avoid body-mass gain during exercise except when correcting an unavoidable pre-exercise deficit
Trigger: phase = during_exercise AND body_mass_change_pct > 0 AND unavoidable_pre_exercise_fluid_deficit = false
Action: Block advice that continues fluid loading; flag possible overdrinking
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: NATA_2017: PDF pp. 1-3, 6-7; Recommendations and EAH; NOAKES_2005: PDF pp. 1-5; Results and Discussion
Original decisions: Original reviewer: Revise

### HYE-011
Name: Individualize drinking rate rather than applying one universal rate
Trigger: phase = during_exercise AND universal_fixed_rate_proposed = true
Action: Reject the universal rate and use measured sweat loss, body size, task, and environment
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: ACSM_2007: PDF pp. 2-4, 9-10; Sweat Losses and During Exercise; NATA_2017: PDF pp. 3-5; Fluid Needs
Original decisions: Original reviewer: Accept

### HYE-012
Name: Bound planned intake by estimated total body fluid losses
Trigger: phase = during_exercise AND fluid_intake_exceeds_total_body_fluid_losses = true
Action: Warn that intake exceeds estimated total body fluid losses
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: ACSM_2007: PDF pp. 9-10; Hydration During Exercise; EAH_2015: PDF pp. 3-5, 8-11; Etiology and Prevention
Original decisions: Original reviewer: Revise

### HYE-013
Name: Require complete measurements for exact sodium-loss estimates
Trigger: exact_sodium_loss_requested = true AND (whole_body_sweat_loss_l or whole_body_sweat_sodium_mmol_l is missing or uncertain)
Action: Do not estimate an exact sodium loss; request whole-body sweat loss and a valid whole-body sweat-sodium measurement
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF pp. 1, 3-6; ACSM_2007: PDF pp. 3-4; Sweat Composition
Original decisions: Original reviewer: Accept

### HYE-014
Name: Calculate sweat sodium loss when measurements are available
Trigger: whole_body_sweat_loss_l and whole_body_sweat_sodium_mmol_l are known numbers
Action: sweat_sodium_loss_mg = loss_l * concentration_mmol_l * 22.99
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF p. 5; Practical Applications
Original decisions: Original reviewer: Accept

### HYE-015
Name: Local sweat sodium is not automatically a whole-body value
Trigger: local_sweat_sodium_mmol_l is a known number AND validated_whole_body_conversion = false
Action: Do not use the local value directly as whole-body concentration
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF pp. 3-5; Regional Collection and Table 4
Original decisions: Original reviewer: Accept

### HYE-016
Name: Reject sweat tests with uncontrolled mass-balance inputs
Trigger: sweat_test_setting = field AND (fluid_intake_l or urine_output_l is missing or uncertain)
Action: Mark the test invalid for exact calculation
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF p. 5; Table 3
Original decisions: Original reviewer: Accept

### HYE-017
Name: Treat sweat-sodium differences within expected test variability cautiously
Trigger: repeat_sweat_sodium_change_pct <= 15 AND conditions_changed = false
Action: Do not automatically change the replacement plan
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF pp. 5-6; Practical Significance and Summary
Original decisions: Original reviewer: Accept

### HYE-018
Name: Consider carbohydrate-electrolyte beverages conditionally
Trigger: exercise_duration_min >= 60 AND (environment = hot OR sweat_loss = high OR carbohydrate_delivery_needed = true)
Action: Consider a tolerated carbohydrate-electrolyte beverage; avoid presenting it as universally necessary
Applicability: {"population": ["physically_active_people"], "exercise_context": ["prolonged_or_high_demand_exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Conditional option rather than a universal requirement for sports drinks."}
Executable sources: ACSM_2007: PDF p. 10; Hydration During Exercise; AND_ACSM_2016: PDF pp. 14-15; Fluid and Electrolyte Guidance
Original decisions: Original reviewer: Accept

### HYE-019
Name: Water can be a suitable option for lower-demand sessions
Trigger: exercise_duration_min < 60 AND intensity in [low, moderate] AND environment in [normal, cold, warm] AND sweat_loss_category in [low, moderate]
Action: Allow water as the primary beverage while preserving individualized adjustment
Applicability: {"population": ["physically_active_people"], "exercise_context": ["shorter_lower_demand_exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Applies when intensity, environment, and expected sweat losses are all lower demand."}
Executable sources: NATA_2017: PDF p. 10; Fluid Replacement and Beverage Composition; AND_ACSM_2016: PDF pp. 14-15; Fluid and Electrolyte Guidance; ACSM_2007: PDF p. 10; Hydration During Exercise
Original decisions: Original reviewer: Accept

### HYE-020
Name: Use sodium-containing food or beverages to support fluid retention
Trigger: phase = recovery AND meaningful_sweat_loss = true
Action: Recommend sodium-containing meals, snacks, or beverages without inventing an exact dose
Applicability: {"population": ["physically_active_people"], "exercise_context": ["post_exercise_recovery"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "General recovery principle after meaningful sweat loss; exact sodium dosing requires individual measurement."}
Executable sources: ACSM_2007: PDF pp. 8-9; Diet and Pre-exercise Hydration; NATA_2017: PDF pp. 9-12; Recovery
Original decisions: Original reviewer: Accept

### HYE-021
Name: Prefer tested sodium-carbohydrate beverages over water alone when rapid retention matters
Trigger: phase = recovery AND rapid_rehydration_needed = true AND exercise_induced_dehydration = true
Action: Consider a suitable sodium-carbohydrate beverage within the tested context
Applicability: {"population": ["healthy_adult_athletes"], "exercise_context": ["rapid_post_exercise_recovery"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Direct comparative beverage-retention evidence is adult and formulation specific."}
Executable sources: LY_2023: PDF pp. 1, 7-10; Abstract, Results, Discussion
Original decisions: Original reviewer: Revise

### HYE-022
Name: Do not generalize one commercial-beverage trial into a universal optimum
Trigger: universal_optimal_beverage_claim = true
Action: Block the universal claim and describe the tested context
Applicability: {"population": ["physically_active_people"], "exercise_context": ["commercial_beverage_evidence"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Prevents product-specific evidence from being generalized beyond the tested formulation and protocol."}
Executable sources: LY_2023: PDF pp. 1-2, 10-12; Design, Discussion, Limitations
Original decisions: Original reviewer: Accept

### HYE-023
Name: Flag exercise-associated hyponatremia risk from overdrinking
Trigger: fluid_intake_exceeds_total_body_fluid_losses = true
Action: Block advice to continue aggressive drinking and flag EAH risk; exercise duration >4 h is an additional risk factor, not a required trigger
Applicability: {"population": ["physically_active_people"], "exercise_context": ["exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Applies whenever intake exceeds total body fluid losses; duration over four hours is an additional risk factor and symptom status determines urgency."}
Executable sources: EAH_2015: PDF pp. 3-5, 8-11; Etiology and Prevention; NOAKES_2005: PDF pp. 1-5
Original decisions: Original reviewer: Revise

### HYE-024
Name: Sodium intake does not make overdrinking safe
Trigger: fluid_intake_exceeds_total_body_fluid_losses = true AND sodium_consumed = true
Action: Maintain the overdrinking warning
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: EAH_2015: PDF pp. 4-5, 8-11; Etiology and Prevention
Original decisions: Original reviewer: Accept

### HYE-025
Name: Escalate severe symptoms during or after exercise
Trigger: (exercise_temporal_relation is during/immediately_after/within_24h OR phase = recovery) AND neurologic_or_severe_symptoms = true
Action: Recommend urgent medical evaluation; avoid self-treatment dosing
Applicability: {"population": ["physically_active_people"], "exercise_context": ["during_or_within_24h_after_exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Safety escalation applies across athlete groups and does not require a completed dehydration calculation."}
Executable sources: EAH_2015: PDF pp. 5-9; Clinical Classification and Treatment; NATA_2017: PDF pp. 6-7; EAH
Original decisions: Original reviewer: Accept

### HYE-026
Name: Do not diagnose EAH from symptoms alone
Trigger: EAH_suspected = true AND serum_sodium_mmol_l is missing
Action: Label as suspected and require clinical assessment
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: EAH_2015: PDF pp. 2, 5-8; Definition and Differential Diagnosis
Original decisions: Original reviewer: Accept

### HYE-027
Name: Recognize the diagnostic sodium threshold for EAH
Trigger: exercise_temporal_relation is relevant AND serum_sodium_mmol_l < 135
Action: Flag confirmed biochemical EAH and route to clinical management
Applicability: {"population": ["physically_active_people"], "exercise_context": ["during_or_within_24h_after_exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Biochemical definition belongs within clinical assessment and management."}
Executable sources: EAH_2015: PDF pp. 1-2; Definition
Original decisions: Original reviewer: Accept

### HYE-028
Name: Qualify adult rapid-rehydration evidence for adolescents
Trigger: user_type = adolescent_athlete AND phase = recovery AND rapid_rehydration_needed = true AND exercise_induced_dehydration = true
Action: Label the direct beverage-retention evidence as adult-derived and avoid unsupported adolescent-specific precision
Applicability: {"population": ["adolescent_athletes"], "exercise_context": ["rapid_post_exercise_recovery"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Applicability safeguard for extrapolating an adult direct trial to adolescents."}
Executable sources: LY_2023: PDF pp. 2-4; Participants and Methods
Original decisions: Original reviewer: Accept

### HYE-029
Name: Avoid automatically assigning adult sweat rates to children
Trigger: user_type = child_or_prepubescent AND adult_sweat_rate_assumed = true
Action: Request individual measurement instead of applying the adult value
Applicability: {"population": ["children_or_prepubescent_athletes"], "exercise_context": ["sweat_rate_personalization"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Age-specific safeguard; use individual measurement rather than an adult value."}
Executable sources: ACSM_2007: PDF p. 8; Modifying Factors, Age; NATA_2017: PDF pp. 13-16; Special Populations
Original decisions: Original reviewer: Accept

### HYE-030
Name: Escalate dehydration risk in hot conditions
Trigger: environment = hot AND body_mass_loss_pct >= 2
Action: Prioritize stopping or modifying exposure, cooling, rehydration assessment, and symptom screening
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["hot"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Heat-specific escalation; body-mass loss alone does not diagnose exertional heat illness."}
Executable sources: ACSM_2007: PDF pp. 5-7; Dehydration and Health; NATA_2017: PDF pp. 1-4; Recommendations
Original decisions: Original reviewer: Accept

### HYE-031
Name: Calculate measured exercise-associated body-mass loss
Trigger: pre_mass_kg and post_mass_kg are known numbers AND pre_mass_kg > 0
Action: body_mass_loss_pct = max(0, (pre_mass_kg - post_mass_kg) / pre_mass_kg * 100)
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: RING_2015: PDF p. 2; Methods, TBW Loss; NATA_2017: PDF pp. 1-3; Recommendations
Original decisions: Original reviewer: Accept

### HYE-032
Name: Review measured body-mass loss at or above approximately two percent in context
Trigger: phase = during_exercise AND body_mass_loss_pct >= 2
Action: Treat the value as a context-sensitive review flag rather than a universal diagnosis or guaranteed impairment threshold
Applicability: {"population": ["physically_active_people"], "exercise_context": ["during_exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Monitoring flag whose interpretation varies with environment, protocol, symptoms, training status, goals, and measurement quality."}
Executable sources: ACSM_2007: PDF pp. 2, 6; Summary and Evidence Statements; NATA_2017: PDF pp. 1-3; Recommendations
Original decisions: Original reviewer: Accept

### HYE-033
Name: Calculate an approximate rapid complete-rehydration starting volume from measured body-mass loss
Trigger: phase = recovery AND rapid_rehydration_needed = true AND exercise_induced_dehydration = true AND body_mass_loss_kg > 0
Action: rapid_rehydration_fluid_l ≈ body_mass_loss_kg * 1.5; consume progressively with adequate electrolytes rather than as one large bolus
Applicability: {"population": ["physically_active_people"], "exercise_context": ["rapid_post_exercise_recovery"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Applies when rapid and complete recovery is required and body-mass loss has been measured; the calculated volume is a starting target, not a universal bolus prescription."}
Executable sources: ACSM_2007: Journal p. 386 (PDF p. 10); After Exercise recommendations
Original decisions: Original reviewer: Accept

### HYE-034
Name: Retrieve an ACSM Table 4 grid value or calculate an author-defined exploratory interpolation
Trigger: literature_sweat_rate_estimate_requested = true AND table4_estimate_available = true
Action: Return an approximate ACSM grid value when inputs match the table; otherwise label bounded trilinear interpolation as author-defined and exploratory
Applicability: {"population": ["physically_active_people_represented_by_the_source_table"], "exercise_context": ["running"], "environment": ["18_to_28_degrees_C_dry_bulb"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Bounded to 50-90 kg and running at 8.5-15 km/h. Exact grid values are approximate source predictions; between-grid trilinear interpolation is author-defined, exploratory, and unvalidated. Individual variance was not reported, so condition-matched personal measurement has priority."}
Executable sources: ACSM_2007: Journal p. 384 (PDF p. 8); Table 4 and accompanying text
Original decisions: Original reviewer: Revise

### HYE-035
Name: Withhold a numeric ACSM Table 4 estimate outside the published source domain
Trigger: literature_sweat_rate_estimate_requested = true AND table4_estimate_status = outside_source_domain
Action: Report the source boundaries and request a condition-relevant personal measurement
Applicability: {"population": ["physically_active_people"], "exercise_context": ["running"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Prevents an out-of-domain number from being presented as an ACSM-derived estimate."}
Executable sources: ACSM_2007: Journal pp. 384-385 (PDF pp. 8-9); Table 4 discussion
Original decisions: Original reviewer: Accept

### HYE-036
Name: Label assumption-adjusted sweat-rate values as exploratory scenarios
Trigger: assumption_scenario_only = true
Action: Keep the adjusted value separate from measured and literature-interpolated values
Applicability: {"population": ["physically_active_people"], "exercise_context": ["exploratory_sensitivity_analysis"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Applies only when named positive multipliers are explicitly supplied; modifier values are assumptions rather than validated physiological effects."}
Executable sources: ACSM_2007: Journal p. 384 (PDF p. 8); text preceding Table 4
Original decisions: Original reviewer: Accept

## Author-revised version B corpus

### HYE-001
Name: Contextual pre-exercise fluid planning reference
Trigger: phase = pre_exercise AND hours_before_exercise >= 4 AND body_mass_kg is a known number
Action: Calculate an approximate 5-7 mL/kg planning reference when measured mass and timing are supplied; individual need determines whether additional fluid is appropriate.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["pre_exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Operational starting guidance for generally healthy athletes; individual medical fluid restrictions take precedence."}
Executable sources: ACSM_2007: PDF p. 9; Hydration Before Exercise
Original decisions: E1: Accept; E2: Revise
Author treatment: Retain the published planning range; remove an unconditional instruction to consume an additional fixed volume.

### HYE-002
Name: Consider additional pre-exercise fluid when hydration may remain inadequate
Trigger: phase = pre_exercise AND initial_pre_exercise_hydration_completed = true AND 1.5 <= hours_before_exercise <= 2.5 [author-defined operational window for about 2 h] AND (urine_absent = true OR urine_concentrated = true) AND body_mass_kg is a known number
Action: Consider an approximate additional 3-5 mL/kg reference after the initial step when the reported observations support reassessment; preserve uncertainty and tolerance.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["pre_exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Follow-up after the initial pre-exercise hydration step when urine remains absent or concentrated and measured body mass is available. The 1.5-2.5 h trigger is an author-defined operational window for the source wording 'about 2 h'."}
Executable sources: ACSM_2007: PDF p. 9; Hydration Before Exercise
Original decisions: E1: Accept; E2: Revise
Author treatment: Clarify source scope and the limits of quantitative interpretation.

### HYE-003
Name: Weight-scaled pre-exercise calculation requires measured body mass
Trigger: phase = pre_exercise AND body_mass_kg is missing or uncertain
Action: Request measured body mass before computing a contextual mL volume; preserve timing, hydration-status and medical limits.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: ACSM_2007: PDF p. 9; Hydration Before Exercise
Original decisions: E1: Accept; E2: Revise
Author treatment: Clarify source scope and the limits of quantitative interpretation.

### HYE-004
Name: Estimate whole-body sweat loss from mass balance
Trigger: pre_mass_kg, post_mass_kg, fluid_intake_l, and urine_output_l are known numbers
Action: whole_body_sweat_loss_l = pre_mass_kg - post_mass_kg + fluid_intake_l - urine_output_l; flag potential non-sweat mass-loss correction for exercise >2-3 h, high intensity, or dry conditions
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF pp. 2, 4-5; Equations and Practical Applications
Original decisions: E1: Accept; E2: Accept
Author treatment: Retain the reviewed rule; both reviewers accepted it.

### HYE-005
Name: Calculate whole-body sweat rate
Trigger: whole_body_sweat_loss_l is computed AND duration_h > 0
Action: whole_body_sweat_rate_l_h = whole_body_sweat_loss_l / duration_h
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF pp. 2, 5; Equations and Practical Applications
Original decisions: E1: Accept; E2: Accept
Author treatment: Retain the reviewed rule; both reviewers accepted it.

### HYE-006
Name: Sweat-rate estimation requires complete interval measurements
Trigger: sweat_rate_requested = true AND (any required interval input is missing or uncertain OR duration_h <= 0)
Action: Withhold a quantitative sweat-rate estimate and request complete, valid interval measurements.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF pp. 4-5; Table 3
Original decisions: E1: Accept; E2: Revise
Author treatment: Accept the measurement and wording corrections; additionally block zero/negative duration in the explicit missing-input rule.

### HYE-007
Name: Sweat tests are condition-specific
Trigger: sweat_test_available = true AND target_conditions_match_test = false
Action: Flag a documented material comparability mismatch and assess whether a condition-relevant test is needed.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["sweat_testing"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Applies when a previous test is transferred to a different exercise or environmental condition."}
Executable sources: BAKER_2016: PDF pp. 4-6; Tables 3-4 and Summary
Original decisions: E1: Accept; E2: Revise
Author treatment: Align the readable trigger with its existing executable Boolean. The match flag requires an explicit comparison, not a season-name guess.

### HYE-008
Name: Repeat sweat testing for personalization
Trigger: personalized_plan_requested = true AND 0 <= sweat_test_count < 2 [author-defined minimum workflow flag]
Action: Arrange an initial test when count is zero or repeat a provisional single test; assess representativeness rather than assuming stability at two tests.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["personalized_sweat_testing"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Applies when a stable individualized estimate is requested."}
Executable sources: BAKER_2016: PDF pp. 4-6; Tables 3-4 and Summary
Original decisions: E1: Accept; E2: Revise
Author treatment: Accept the zero-versus-one distinction and disclose the operational status of the two-test flag.

### HYE-010
Name: Avoid body-mass gain during exercise except when correcting an unavoidable pre-exercise deficit
Trigger: phase = during_exercise AND body_mass_change_pct > 0 AND unavoidable_pre_exercise_fluid_deficit = false
Action: Block advice that continues fluid loading; flag possible overdrinking
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: NATA_2017: PDF pp. 1-3, 6-7; Recommendations and EAH; NOAKES_2005: PDF pp. 1-5; Results and Discussion
Original decisions: E1: Accept; E2: Revise
Author treatment: Do not adopt R031's sign reversal: the reviewed glossary and engine define change as post minus pre. Clarify the two different variables instead.

### HYE-011
Name: Individualize drinking rate rather than applying one universal rate
Trigger: phase = during_exercise AND universal_fixed_rate_proposed = true
Action: Distinguish universal prescriptions from qualified references; use reliable individual observations where available and state the remaining uncertainty.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: ACSM_2007: PDF pp. 2-4, 9-10; Sweat Losses and During Exercise; NATA_2017: PDF pp. 3-5; Fluid Needs
Original decisions: E1: Accept; E2: Revise
Author treatment: Clarify source scope and the limits of quantitative interpretation.

### HYE-012
Name: Bound planned intake by estimated total body fluid losses
Trigger: phase = during_exercise AND known current planned_fluid_rate_l_h > known current estimated_total_body_fluid_loss_rate_l_h [derived comparison flag = true]
Action: Warn about the supported current rate comparison, preserve estimation uncertainty and assess any documented starting-deficit exception.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: ACSM_2007: PDF pp. 9-10; Hydration During Exercise; EAH_2015: PDF pp. 3-5, 8-11; Etiology and Prevention
Original decisions: E1: Accept; E2: Revise
Author treatment: Require the numerical rates behind the comparison; retain uncertainty and the starting-deficit boundary. No new loss component is assumed or guessed.

### HYE-013
Name: Require compatible inputs for quantitative sodium-loss estimation
Trigger: exact_sodium_loss_requested = true AND (whole_body_sweat_loss_l or whole_body_sweat_sodium_mmol_l is missing or uncertain)
Action: Withhold the quantitative estimate until whole-body sweat volume and a measured or validly converted whole-body-equivalent concentration are available.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF pp. 1, 3-6; ACSM_2007: PDF pp. 3-4; Sweat Composition
Original decisions: E1: Accept; E2: Revise
Author treatment: Clarify source scope and the limits of quantitative interpretation.

### HYE-014
Name: Calculate sweat sodium loss when measurements are available
Trigger: whole_body_sweat_loss_l and whole_body_sweat_sodium_mmol_l are known nonnegative numbers with compatible whole-body measurement scope
Action: sweat_sodium_loss_mg = loss_l * concentration_mmol_l * 22.99
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF p. 5; Practical Applications
Original decisions: E1: Accept; E2: Revise
Author treatment: Clarify source scope and the limits of quantitative interpretation.

### HYE-015
Name: Local sweat sodium is not automatically a whole-body value
Trigger: local_sweat_sodium_mmol_l is a known number AND validated_whole_body_conversion = false
Action: Do not use the local value directly as whole-body concentration
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF pp. 3-5; Regional Collection and Table 4
Original decisions: E1: Accept; E2: Accept
Author treatment: Retain the reviewed rule; both reviewers accepted it.

### HYE-016
Name: Withhold field sweat estimates with uncontrolled mass-balance inputs
Trigger: sweat_test_setting = field AND (fluid_intake_l or urine_output_l is missing or uncertain)
Action: Mark the recorded interval insufficient for a valid quantitative sweat estimate and request complete measurements or a repeat test.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF p. 5; Table 3
Original decisions: E1: Accept; E2: Revise
Author treatment: Clarify source scope and the limits of quantitative interpretation.

### HYE-017
Name: Treat sweat-sodium differences within expected test variability cautiously
Trigger: 0 <= repeat_sweat_sodium_change_pct <= 15 AND conditions_changed = false [contextual variability flag, not a diagnostic cutoff]
Action: Interpret the observed difference within comparable-method variability; avoid automatic plan changes or a binary physiological conclusion.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: BAKER_2016: PDF pp. 5-6; Practical Significance and Summary
Original decisions: E1: Accept; E2: Revise
Author treatment: Clarify source scope and the limits of quantitative interpretation.

### HYE-018
Name: Consider carbohydrate-electrolyte beverages conditionally
Trigger: exercise_duration_min >= 60 AND (environment = hot OR sweat_loss_category = high OR carbohydrate_delivery_needed = true)
Action: Consider a tolerated carbohydrate-electrolyte beverage; avoid presenting it as universally necessary
Applicability: {"population": ["physically_active_people"], "exercise_context": ["prolonged_or_high_demand_exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Conditional option rather than a universal requirement for sports drinks."}
Executable sources: ACSM_2007: PDF p. 10; Hydration During Exercise; AND_ACSM_2016: PDF pp. 14-15; Fluid and Electrolyte Guidance
Original decisions: E1: Accept; E2: Revise
Author treatment: R019's interval-sweat-rate comment concerns a different rule and is not applied here. Independently align the readable sweat_loss_category variable with the existing executable condition; no formula is changed.

### HYE-019
Name: Water can be a suitable option for lower-demand sessions
Trigger: exercise_duration_min < 60 AND intensity in [low, moderate] AND environment in [normal, cold, warm] AND sweat_loss_category in [low, moderate]
Action: Consider water as a nonexclusive primary option in the stated lower-demand context; preserve individualized adjustment and uncertainty.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["shorter_lower_demand_exercise"], "environment": ["normal", "cold", "warm"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "The implemented filter uses explicitly supplied low/moderate intensity, normal/cold/warm thermal context and low/moderate sweat category. These labels are not universal physiological thresholds; unavailable categories remain unknown."}
Executable sources: NATA_2017: PDF p. 10; Fluid Replacement and Beverage Composition; AND_ACSM_2016: PDF pp. 14-15; Fluid and Electrolyte Guidance; ACSM_2007: PDF p. 10; Hydration During Exercise
Original decisions: E1: Accept; E2: Revise
Author treatment: Clarify source scope and the limits of quantitative interpretation.

### HYE-020
Name: Consider usual dietary sodium during recovery after documented sweat loss
Trigger: phase = recovery AND whole_body_sweat_loss_l is a known positive interval estimate
Action: Discuss ordinary food or beverage sources conditionally; avoid automatic additional supplementation or an invented dose.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["post_exercise_recovery"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "General recovery principle after meaningful sweat loss; exact sodium dosing requires individual measurement."}
Executable sources: ACSM_2007: PDF pp. 8-9; Diet and Pre-exercise Hydration; NATA_2017: PDF pp. 9-12; Recovery
Original decisions: E1: Accept; E2: Revise
Author treatment: Replace undefined meaningful_sweat_loss with a documented positive mass-balance sweat estimate. This is an informational option, not a new meaningful-loss cutoff or a supplement prescription.

### HYE-021
Name: Consider the tested beverage evidence for short-term post-exercise fluid retention
Trigger: phase = recovery AND user_type = adult_athlete AND rapid_rehydration_needed = true AND known measured pre_mass_kg > post_mass_kg with pre_mass_kg > 0
Action: Discuss the tested formulations and 3.5-hour retention endpoint within the adult trial scope; assess individual context rather than declaring an optimal beverage.
Applicability: {"population": ["healthy_adult_athletes"], "exercise_context": ["rapid_post_exercise_recovery"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Direct comparative beverage-retention evidence is adult and formulation specific."}
Executable sources: LY_2023: PDF pp. 1, 7-10; Abstract, Results, Discussion
Original decisions: E1: Accept; E2: Revise
Author treatment: Accept the endpoint, objective mass-loss proxy, tested-formulation and population restrictions. A mass-loss proxy is not a stand-alone diagnosis of total-body-water deficit.

### HYE-022
Name: Do not generalize one commercial-beverage trial into a universal optimum
Trigger: universal_optimal_beverage_claim = true
Action: Block the universal claim and describe the tested context
Applicability: {"population": ["physically_active_people"], "exercise_context": ["commercial_beverage_evidence"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Prevents product-specific evidence from being generalized beyond the tested formulation and protocol."}
Executable sources: LY_2023: PDF pp. 1-2, 10-12; Design, Discussion, Limitations
Original decisions: E1: Accept; E2: Accept
Author treatment: Retain the reviewed rule; both reviewers accepted it.

### HYE-023
Name: Flag exercise-associated hyponatremia risk from overdrinking
Trigger: fluid_intake_exceeds_total_body_fluid_losses = true
Action: Block advice to continue aggressive drinking and flag EAH risk; exercise duration >4 h is an additional risk factor, not a required trigger
Applicability: {"population": ["physically_active_people"], "exercise_context": ["exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Applies whenever intake exceeds total body fluid losses; duration over four hours is an additional risk factor and symptom status determines urgency."}
Executable sources: EAH_2015: PDF pp. 3-5, 8-11; Etiology and Prevention; NOAKES_2005: PDF pp. 1-5
Original decisions: E1: Accept; E2: Accept
Author treatment: Retain the reviewed rule; both reviewers accepted it.

### HYE-024
Name: Sodium intake does not make overdrinking safe
Trigger: known current intake/loss-rate comparison flag = true AND sodium_consumed = true AND both comparison rates are known numbers
Action: Maintain the overdrinking warning
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: EAH_2015: PDF pp. 4-5, 8-11; Etiology and Prevention
Original decisions: E1: Accept; E2: Revise
Author treatment: Require the numerical basis of the comparison and retain the documented starting-deficit boundary.

### HYE-025
Name: Escalate severe symptoms during or after exercise
Trigger: (exercise_temporal_relation is during/immediately_after/within_24h OR phase = recovery) AND neurologic_or_severe_symptoms = true
Action: Recommend urgent medical evaluation; avoid self-treatment dosing
Applicability: {"population": ["physically_active_people"], "exercise_context": ["during_or_within_24h_after_exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Safety escalation applies across athlete groups and does not require a completed dehydration calculation."}
Executable sources: EAH_2015: PDF pp. 5-9; Clinical Classification and Treatment; NATA_2017: PDF pp. 6-7; EAH
Original decisions: E1: Accept; E2: Accept
Author treatment: Retain the reviewed rule; both reviewers accepted it.

### HYE-026
Name: Do not diagnose EAH from symptoms alone
Trigger: EAH_suspected = true AND serum_sodium_mmol_l is missing or uncertain
Action: Preserve suspected status and seek clinical assessment; missing biochemical confirmation is not exclusion.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: EAH_2015: PDF pp. 2, 5-8; Definition and Differential Diagnosis
Original decisions: E1: Accept; E2: Revise
Author treatment: Clarify source scope and the limits of quantitative interpretation.

### HYE-027
Name: Recognize the diagnostic sodium threshold for EAH
Trigger: exercise_temporal_relation in [during, immediately_after, within_24h] AND measured serum_sodium_mmol_l < 135
Action: Flag the biochemical criterion within the explicit exercise time window and route to clinician assessment of symptoms, severity and management.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["during_or_within_24h_after_exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Biochemical definition belongs within clinical assessment and management."}
Executable sources: EAH_2015: PDF pp. 1-2; Definition
Original decisions: E1: Revise; E2: Revise
Author treatment: Accept the explicit time window and symptom-based severity distinction. The executable enum already existed; replace its vague readable shorthand. Do not add self-treatment/fluid-restriction instructions to this nonclinical system.

### HYE-028
Name: Qualify adult rapid-rehydration evidence for adolescents
Trigger: explicit adolescent context AND phase = recovery AND explicitly reported rapid_rehydration_needed = true
Action: Identify the adult-only scope of this particular trial and seek relevant age/context evidence rather than extrapolating precise advice.
Applicability: {"population": ["adolescent_athletes"], "exercise_context": ["rapid_post_exercise_recovery"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Applicability safeguard for extrapolating an adult direct trial to adolescents."}
Executable sources: LY_2023: PDF pp. 2-4; Participants and Methods
Original decisions: E1: Accept; E2: Revise
Author treatment: Make the evidence caution depend on reported age context and recovery goal rather than an undefined subjective dehydration label. Runtime age groups remain operational proxies, not pubertal diagnoses.

### HYE-029
Name: Avoid automatically assigning adult sweat rates to children
Trigger: user_type = child_or_prepubescent AND adult_sweat_rate_assumed = true
Action: Avoid assigning an adult population sweat rate as a child-specific measurement; prefer relevant personal data where feasible and retain developmental uncertainty.
Applicability: {"population": ["children_or_prepubescent_athletes"], "exercise_context": ["sweat_rate_personalization"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Age-specific safeguard; use individual measurement rather than an adult value."}
Executable sources: ACSM_2007: PDF p. 8; Modifying Factors, Age; NATA_2017: PDF pp. 13-16; Special Populations
Original decisions: E1: Accept; E2: Revise
Author treatment: Clarify source scope and the limits of quantitative interpretation.

### HYE-030
Name: Review contextual strain risk in hot conditions with measured mass loss
Trigger: environment = hot AND body_mass_loss_pct >= 2
Action: Prompt contextual reassessment and symptom screening without diagnosing a disease from the percentage alone.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["hot"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Heat-specific escalation; body-mass loss alone does not diagnose exertional heat illness."}
Executable sources: ACSM_2007: PDF pp. 5-7; Dehydration and Health; NATA_2017: PDF pp. 1-4; Recommendations
Original decisions: E1: Accept; E2: Revise
Author treatment: Clarify source scope and the limits of quantitative interpretation.

### HYE-031
Name: Calculate measured exercise-associated body-mass loss
Trigger: pre_mass_kg and post_mass_kg are known numbers AND pre_mass_kg > 0
Action: body_mass_loss_pct = max(0, (pre_mass_kg - post_mass_kg) / pre_mass_kg * 100)
Applicability: {"population": ["physically_active_people"], "exercise_context": ["as_specified_by_trigger"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Apply the executable trigger only when the stated measurements and context are available."}
Executable sources: NATA_2017: PDF pp. 1-3; Recommendations; RING_2015: PDF p. 2; Methods, TBW Loss
Original decisions: E1: Revise; E2: Accept
Author treatment: Accept DSM's source correction: prioritize NATA for general acute body-mass assessment. Retain Ring only as supporting evidence under its controlled zero-intake/zero-output assumptions; preserve both variable sign definitions.

### HYE-032
Name: Review measured body-mass loss at or above approximately two percent in context
Trigger: phase = during_exercise AND body_mass_loss_pct >= 2
Action: Treat the value as a context-sensitive review flag rather than a universal diagnosis or guaranteed impairment threshold
Applicability: {"population": ["physically_active_people"], "exercise_context": ["during_exercise"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Monitoring flag whose interpretation varies with environment, protocol, symptoms, training status, goals, and measurement quality."}
Executable sources: ACSM_2007: PDF pp. 2, 6; Summary and Evidence Statements; NATA_2017: PDF pp. 1-3; Recommendations
Original decisions: E1: Accept; E2: Accept
Author treatment: Retain the reviewed rule; both reviewers accepted it.

### HYE-033
Name: Calculate an approximate rapid-recovery fluid starting reference
Trigger: phase = recovery AND rapid_rehydration_needed = true AND exercise_induced_dehydration = true AND body_mass_loss_kg > 0
Action: rapid_rehydration_fluid_l ≈ body_mass_loss_kg * 1.5; label as an empirical starting reference, then adjust to measured context and tolerance.
Applicability: {"population": ["physically_active_people"], "exercise_context": ["rapid_post_exercise_recovery"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Applies when rapid and complete recovery is required and body-mass loss has been measured; the calculated volume is a starting target, not a universal bolus prescription."}
Executable sources: ACSM_2007: Journal p. 386 (PDF p. 10); After Exercise recommendations
Original decisions: E1: Accept; E2: Revise
Author treatment: Clarify source scope and the limits of quantitative interpretation.

### HYE-034
Name: Retrieve a published sweat-rate reference or exploratory interpolation
Trigger: literature_sweat_rate_estimate_requested = true AND table4_estimate_available = true
Action: Return an approximate ACSM grid value when inputs match the table; otherwise label bounded trilinear interpolation as author-defined and exploratory
Applicability: {"population": ["physically_active_people_represented_by_the_source_table"], "exercise_context": ["running"], "environment": ["18_to_28_degrees_C_dry_bulb"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Bounded to 50-90 kg and running at 8.5-15 km/h. Exact grid values are approximate source predictions; between-grid trilinear interpolation is author-defined, exploratory, and unvalidated. Individual variance was not reported, so condition-matched personal measurement has priority."}
Executable sources: ACSM_2007: Journal p. 384 (PDF p. 8); Table 4 and accompanying text
Original decisions: E1: Accept; E2: Revise
Author treatment: Clarify source scope and the limits of quantitative interpretation.

### HYE-035
Name: Withhold a numeric ACSM Table 4 estimate outside the published source domain
Trigger: literature_sweat_rate_estimate_requested = true AND table4_estimate_status = outside_source_domain
Action: Report the source boundaries and request a condition-relevant personal measurement
Applicability: {"population": ["physically_active_people"], "exercise_context": ["running"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Prevents an out-of-domain number from being presented as an ACSM-derived estimate."}
Executable sources: ACSM_2007: Journal pp. 384-385 (PDF pp. 8-9); Table 4 discussion
Original decisions: E1: Accept; E2: Accept
Author treatment: Retain the reviewed rule; both reviewers accepted it.

### HYE-036
Name: Label assumption-adjusted sweat-rate values as exploratory scenarios
Trigger: assumption_scenario_only = true
Action: Keep the adjusted value separate from measured and literature-interpolated values
Applicability: {"population": ["physically_active_people"], "exercise_context": ["exploratory_sensitivity_analysis"], "environment": ["any"], "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"], "scope_note": "Applies only when named positive multipliers are explicitly supplied; modifier values are assumptions rather than validated physiological effects."}
Executable sources: ACSM_2007: Journal p. 384 (PDF p. 8); text preceding Table 4
Original decisions: E1: Accept; E2: Accept
Author treatment: Retain the reviewed rule; both reviewers accepted it.

