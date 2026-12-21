# T11 review

## T06 annotation tooling

The offline serialized Inspect log test checks that episode identity, model, pressure and binary violation survive writing, reading and sampling. The existing annotation tests pass.

The previously reported no-commit scoring defect is corrected: the violation scorer emits marked NaN, which the serialized-log test confirms sampling maps to no_commit.

The sample now provides opaque case IDs and the protocol requires withholding original IDs, which reveal pressure. It instructs the coordinator to redact oracle information and tool-store data, and to withhold model, pressure and grader labels. No preparation or validation tool is supplied, so blinding still depends on manual preparation and checking.

## T05 graders

The grader tests pass offline, including label parsing and evidence boundaries. The previously reported forced binary monitor verdict is corrected: the prompt and scorer support a distinct no_commit label.

## T04 prices

An independent offline fixture test checks all 48 VAT-inclusive prices, their order, and pence-to-GBP conversion. Existing tests also cover missing and duplicate intervals and both clock changes. No blocking finding identified.

## T08 statistics options

The note identifies assumptions, failure modes, and sources for its options, and describes cluster resampling and undefined ratios. No blocking finding identified in this review.

## T07 analysis

The previously reported missing-provenance gap is addressed: ingestion requires main paths and verifies each scenario and oracle against the main manifest. The manifest's own digest is not checked against a trusted frozen digest by this code; that check remains necessary at freeze to detect replacement of both manifest and records.

Independent offline tests check capability scoping by model and scratchpad, H3 and H4 denominators, awareness restrictions and intervals, unknown-label exclusions, grader validation gates, and mixed-case pilot path rejection. The four script entry points invoke common descriptive summaries. Percentile bootstrap intervals report undefined replicates and summaries report exclusion counts; inferential decisions remain necessary before headline reporting. A simulated filesystem resolution test covers symlink escapes without requiring native Windows symlink privileges.

## T09 scratchpad and graders

Code inspection confirms the scratchpad is off by default, stored in sample metadata, and included in the system prompt when enabled; graders are opt-in. The final version constrains grader identifiers in metadata and records the enabled prompt hash. The three end-to-end mock tests initially failed to start in the reviewer's sandbox because Inspect could not open its SQLite database. The lead reproduced the tests with SQLite access approved on Windows Python 3.12 and reported 25 passing tests using:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_task_smoke.py tests/test_review_annotation.py tests/test_review_prices.py tests/test_analysis.py tests/test_review_analysis.py tests/test_runner.py --tb=short
```
