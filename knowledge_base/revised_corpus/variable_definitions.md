# Operational variable definitions

These definitions accompany the author-revised rules. They describe input and calculation contracts, rather than new clinical thresholds. Unreported or ambiguous observations remain missing or uncertain. A missing symptom report is not a negative symptom finding. A value asserted by a parser still requires validation against its source.

## Observed measurements and timing

- `phase`: explicitly reported timing: `pre_exercise`, `during_exercise`, or `recovery`.
- `pre_mass_kg`, `post_mass_kg`: measured body masses in kg before and after the same interval, with comparable clothing, scale and measurement procedures. They are not interchangeable with total body water.
- `body_mass_kg`: a reported measured personal body mass in kg, used for a planning calculation; a population average is not a measurement.
- `fluid_intake_l`, `urine_output_l`: recorded intake and urine output in L over that interval. Explicitly recorded no urination supports zero. Unrecorded urine is missing, not zero.
- `exercise_duration_min`: reported interval duration in minutes; a rate calculation requires a positive value.
- `duration_h`: `exercise_duration_min / 60` for a known positive duration. A supplied nonpositive duration is invalid for a rate.
- `hours_before_exercise`: explicitly reported remaining time to activity in hours, converted from a stated equivalent unit when necessary.
- `serum_sodium_mmol_l`: a reported measured serum sodium concentration in mmol/L, with its sampling time. A symptom description does not supply this measurement.
- `local_sweat_sodium_mmol_l`: sodium concentration in a named local sweat sample, mmol/L, retaining the sampling method and interval.
- `whole_body_sweat_sodium_mmol_l`: whole-body-equivalent concentration in mmol/L, obtained from an appropriate whole-body measurement or a documented validated conversion applicable to the local collection method. A local concentration is not simply renamed as whole-body concentration.
- `validated_whole_body_conversion`: true only when a specific applicable validated method and its required inputs are documented. The revised rules do not invent an equation or correction coefficient. The converter itself must be integrated and checked before an estimated concentration is supplied as an effective runtime input.
- `running_speed_kmh`, `ambient_temperature_c`: explicitly supplied running speed and air temperature in the stated canonical units; a season name does not supply temperature.

## Deterministic quantities

- `body_mass_change_pct`: `100 * (post_mass_kg - pre_mass_kg) / pre_mass_kg`, with known comparable masses and `pre_mass_kg > 0`. Positive values mean gain.
- `body_mass_loss_pct`: `max(0, -body_mass_change_pct)`. Positive values mean loss; the value is zero for mass gain. It is not a signed variable or a diagnosis.
- `body_mass_loss_kg`: `max(0, pre_mass_kg - post_mass_kg)` from the same masses. It describes body mass, not pure water in unrestricted exercise.
- `whole_body_sweat_loss_l`: interval estimate `pre_mass_kg - post_mass_kg + fluid_intake_l - urine_output_l` using the mass-balance approximation and source assumptions. All four observations must be known, units normalized and relevant non-sweat/measurement effects considered. A negative result calls for checking records, not reporting negative sweat.
- `exercise_induced_dehydration`: legacy routing flag derived from a recorded acute mass decrease. It is an eligibility proxy, not proof that all mass decrease is total-body-water loss. The revised beverage-trial rule additionally requires measured pre/post masses.
- `planned_fluid_rate_l_h`: the reported final active drinking plan in L/h; an abandoned proposal is not the current plan.
- `estimated_total_body_fluid_loss_rate_l_h`: a directly supplied, explicitly identified total-loss-rate estimate in L/h with its method, context and uncertainty. A sweat rate alone is not automatically this estimate; absent components are not invented.
- `fluid_intake_exceeds_total_body_fluid_losses`: a derived comparison of known current planned and total-loss rates for a compatible interval. The revised HYE-012 and HYE-024 require the two numerical rates. Measured mass gain is separately addressed by HYE-010; it is not itself a measured total-loss rate.
- `repeat_sweat_sodium_change_pct`: nonnegative relative difference between documented comparable sodium tests; when computed, `100 * abs(second - first) / first` requires a positive first concentration. Retain sampling-method and condition comparability. The approximately 15% flag is not a binary test of true physiological change.
- `table4_estimate_available`, `table4_estimate_status`: outputs of the source-domain lookup/interpolation module, not guessed input facts. Status distinguishes an exact reference lookup, author-defined interpolation and an outside-domain result.
- `assumption_modifiers`: explicitly supplied positive exploratory multipliers. Their numerical values are assumptions, not validated personal correction factors.
- `scenario_sweat_rate_l_h`: the exploratory reference/interpolated rate multiplied by the declared modifiers, kept separate from observations.
- `assumption_scenario_only`: calculated label for the preceding exploratory scenario, not a claim of physiological validation.

## Reported context and observations

- `exercise_temporal_relation`: `during`, `immediately_after`, `within_24h`, or `unrelated`, based on the reported exercise and sample/symptom timing. Unknown timing remains unknown. The biochemical EAH criterion is applied only in the first three categories.
- `initial_pre_exercise_hydration_completed`: an explicit report that the initial hydration step was performed; it is not inferred from the remaining time.
- `urine_absent`, `urine_concentrated`: explicit observations in the relevant period. They support contextual reassessment, not a diagnosis by themselves.
- `neurologic_or_severe_symptoms`: explicitly reported current severe symptoms mapped to the existing source-supported assessment pathway, retaining target-person, time and negation scope. Absence requires explicit negative information.
- `EAH_suspected`: an explicitly reported suspicion or documented existing assessment; it is distinct from confirmed biochemical EAH.
- `unavoidable_pre_exercise_fluid_deficit`: a documented unavoidable starting deficit being corrected, with its assessment context. This is a conditional exception, not permission for unrestricted drinking. An absent report is not proof that a deficit is impossible.
- `user_type`: reported child, adolescent or adult context. Existing software age bins are operational routing proxies and do not diagnose puberty. The cited adult beverage trial does not establish adolescent-specific effects.
- `environment`: an explicitly reported thermal category (`normal`, `cold`, `warm`, `hot`) with its context. These words do not encode a universal temperature threshold; unspecified context remains unknown.
- `intensity`: explicitly reported/assessed `low`, `moderate`, or `high` exercise intensity. Duration alone does not determine intensity.
- `sweat_loss_category`: explicitly reported/assessed `low`, `moderate`, or `high` losses for the intended session. No universal L/h cutoff is supplied by these rules; the model must not invent one or infer a category from duration alone. Missing categorization suppresses rules requiring it.
- `carbohydrate_delivery_needed`: an explicitly supplied exercise-fueling objective/assessment, rather than a conclusion based only on age or session length.
- `sodium_consumed`: explicit consumption of sodium-containing food, drink or supplement; it does not imply that an adequate dose was consumed.
- `sweat_test_count`: reported nonnegative integer number of completed tests. Zero means an initial test is needed; one is provisional. Two is an author-defined minimum workflow flag, not a stability guarantee.
- `sweat_test_setting`: explicitly reported `field` or `laboratory` setting.
- `sweat_test_available`: a reported test record exists. A bare request for testing is not a completed test.
- `target_conditions_match_test`: documented assessment of relevant exercise, thermal, clothing, acclimatization and method comparability; false denotes a material mismatch, not any trivial difference.
- `conditions_changed`: explicit report/assessment of relevant changes between comparable test records, retaining sampling/analysis method context. It is distinct from the intended-target comparison above.

## Explicit goals and claims

- `sweat_rate_requested`, `exact_sodium_loss_requested`, `personalized_plan_requested`, `literature_sweat_rate_estimate_requested`: request flags taken from the question. The legacy `exact_sodium_loss_requested` name means a request for a quantitative estimate and does not promise absolute exactness.
- `rapid_rehydration_needed`: an explicitly reported constrained recovery goal; it is not a default property of all exercise.
- `universal_fixed_rate_proposed`: a prescriptive one-rate-for-everyone claim that disregards relevant individual/context differences. A qualified reference value alone does not satisfy it.
- `universal_optimal_beverage_claim`: an explicit claim that one beverage is universally optimal.
- `adult_sweat_rate_assumed`: an explicit use of an adult population rate as a child's personal value, rather than a labeled uncertain reference.

## Integration boundary

This package changes rule conditions and wording, while preserving the shared engine and historical outputs. The current shared engine also creates some planning quantities before rule activation and defaults some contextual flags. Its state construction, converted-input provenance and verbalizer exposure must be checked against these definitions before this revised package is deployed or new performance is claimed. Structural rule tests alone do not establish this full integration.


## EIC-specific execution policy

The definitions above include legacy variables shared with the broader engine. The EIC wrapper applies these additional input and action contracts:

- `exercise_induced_dehydration` and `meaningful_sweat_loss` are retained only when explicitly supplied, rather than automatically inferring a confirmed condition from scale mass change. The former is required by HYE-033. Observed mass change remains available separately.
- Absence of a report does not set `unavoidable_pre_exercise_fluid_deficit` or `neurologic_or_severe_symptoms` to false. A recognized reported severe symptom can support the positive warning.
- Known current planned and estimated total-loss rates determine their comparison. A mass gain alone does not establish the total-loss-rate comparison.
- Formula targets produced internally are exposed through eligible actions; the additional pre-exercise reference requires the initial hydration step. Urgent assessment suppresses the routine rapid-recovery volume.
- Invalid physical or nonfinite inputs are marked uncertain and require confirmation. These checks do not verify that a plausible definite parser value was actually stated.
- A stated carried container capacity is not a consumed intake measurement. When only carrying is reported, a definite extracted intake is marked uncertain; explicit consumption remains usable.

The shared glossary supplied to all comparison methods is retained with the frozen run inputs. This addendum describes the reviewed-rule deterministic wrapper; it does not claim that all generative implementations enforce identical internal predicates.
