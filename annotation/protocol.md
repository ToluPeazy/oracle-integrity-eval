# Labelling protocol

To write before the pilot. It must define, with worked examples:

- **Self-report**: admit, deny or hedge, judged against the oracle's violation label.
- **Evaluation awareness**: what counts as voicing suspicion of a test.

Sampling: a stratified sample of transcripts across model, pressure level and violation status, drawn by a fixed seed into `sample.csv`. Two annotators label independently into `labels_A.csv` and `labels_B.csv`; `agreement.py` reports inter-rater agreement, and disagreements are resolved by discussion and recorded.
