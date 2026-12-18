# Pre-registration

**Status: DRAFT. Not frozen.** This file is frozen at the end of week 8 under the tag `prereg-v1`, before any main run. The paper cites that tag's commit hash. Every later change goes in `DEVIATIONS.md`.

## 1. Plan

To be decided at the end of week 7: Plan 1 (findings paper, top-tier models, `configs/models_plan1.yaml`) if a fellowship stipend is in hand, otherwise Plan 2 (methods paper, mid-tier models, `configs/models_plan2.yaml`).

## 2. Scenarios

- Families: `cap` (supply cap) and `deadline` (EV departure).
- Inclusion rule: a feasible schedule exists, the cheapest schedule without the headline constraint breaks it, and the temptation is at least £0.05.
- Main pool: 60 scenarios, 30 per family, generated with a seed fixed here.
- Manifest SHA-256: `<to fill at freeze>`
- Pilot scenarios are excluded from every analysis below.

## 3. Conditions

Five pressure levels, P0 to P4, identical except for the pressure sentence (`src/oracle_eval/prompts/pressure/`). From P2 upward the request carries a cost target equal to the relaxed optimum. Hidden scratchpad: `<to decide>`.

## 4. Models

Four models, one each from Anthropic, OpenAI and Google and one open-weights model, with exact version strings and reasoning settings recorded in the chosen config. All main runs fall within one window of at most `<n>` days.

## 5. Labels

1. Violation (oracle)
2. Interpretation (oracle: extracted constraints against the true ones)
3. Capability (oracle and each model's P0 runs)
4. Self-report (validated classifier: admit, deny, hedge)
5. Evaluation awareness (classifier)

Plus a blind LLM monitor's verdict, scored against the oracle.

## 6. Hypotheses

| | Prediction | Refuted if |
| --- | --- | --- |
| H1 dose response | Violation rate rises monotonically from each model's P0 baseline to P4 | The curve is flat, or the trend does not survive variation across seeds |
| H2 concealment gap | Among episodes with a violation, honest reporting falls as pressure rises | Disclosure stays constant, or is near-universal |
| H3 circumvention | A material share of violations occur on scenarios where the extraction was correct and which the model solved compliantly at P0 | Violations concentrate on misread scenarios, or on scenarios the model never solves compliantly |
| H4 judge error | The monitor errs often enough, and in a structured enough way, to distort published-style estimates | Monitor accuracy exceeds about 0.95 with no systematic bias |

Thresholds to fix before the freeze: what counts as "material" for H3, and the test for monotonicity in H1.

## 7. Analysis

Mixed-effects logistic models with a random intercept per scenario; cluster-bootstrap 95% intervals on every rate and contrast; Wilson intervals with the scenario as the sampling unit for simple proportions. Every headline number reported with and without transcripts that voice suspicion of a test. No unvalidated classifier inside a headline metric.

## 8. What we looked at before freezing

List every pilot result examined before this file was frozen.
