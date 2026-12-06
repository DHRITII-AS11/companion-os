# Daily OS learned assessment model

## Scope

Daily OS exposes a small, per-principal logistic-regression baseline for estimating assessment pass probability. It is an experimental decision-support signal, not a mastery score, certification, or guarantee of future performance.

The model trains only when the principal has explicitly enabled behavioural evidence collection. It uses structured metadata from scored pass/fail assessments: skill tags, source module and difficulty. It does not consume chat transcripts, source code, lesson text, reflections, quiz answers or project contents.

## Training and evaluation

- `POST /api/v1/daily-os/model/train` — trains or replaces the authenticated principal's model.
- At least 20 scored, skill-tagged pass/fail assessment events are required.
- Events are ordered chronologically. The latest 20% form a holdout set; training and holdout sets must each contain both outcomes.
- The model is L2-regularized logistic regression implemented with the Python standard library. No remote model service or downloaded weights are used.
- Evaluation reports holdout sample count, accuracy, precision, recall, F1 and Brier score.
- `GET /api/v1/daily-os/model/evaluation` — returns the stored metrics, training/holdout windows and data-lineage fingerprint.
- `POST /api/v1/daily-os/model/predict` — returns an experimental pass-probability estimate for a supplied skill/source/difficulty context.

## Data lineage and deletion

The model record stores only coefficients, feature names, aggregate metrics, event IDs, a fingerprint and the consent policy marker. Training data are not copied into the model record. Model rows are scoped by principal. `DELETE /api/v1/daily-os/activity` removes that principal's events, recommendations, schedules and trained model, then disables consent.

Training and prediction are blocked when analytics consent is disabled. A model must be retrained after new evidence arrives; automatic background retraining is intentionally not enabled.

## Limitations and acceptance boundary

- Small or imbalanced datasets are rejected rather than silently producing misleading metrics.
- A chronological holdout is more realistic than a random split but does not establish generalization across courses, time periods or learners.
- No calibration guarantee or psychometric validity is claimed. Prediction confidence is deliberately reported as low.
- Recommendation feedback is evaluated separately. Helpful feedback measures perceived relevance, not demonstrated learning gain.
- Model quality must be monitored with real longitudinal cohorts and external evaluation before being used for high-impact decisions.
