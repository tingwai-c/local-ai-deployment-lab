# P1.4 - FP16 Model Quality Evaluation

**Date:** 2027-01-01 local (UTC-stamped session IDs 2027-01-02). **Status: Phase A PASS; Phase B inference and objective scoring PASS after documented offline transport-parser correction; subjective scoring PENDING HUMAN REVIEW.** One four-cell pilot and one 48-request formal session were run. No additional inference/retry, quality question change, protocol revision, or P2 work.

## Frozen provenance and workflow

- Protocol v1.1.0, config SHA-256 `d85d72c14fabeae0fb4609117c5872637c9eb9b6ab1267a6d1ccc8a0e7f130e4`, methodology SHA-256 `e7f98acfe32732d7fb7b91baca4ce8514b3c9da788c93c5b0efe5ec5b57a05cb`, frozen quality dataset `ladl-quality-v1`, SHA-256 of canonical sorted-key JSON items `bbcedd18ca559b901cc50b234341f5a7dd4cb05046672cef8769ec8e7aefe9e5`. No question, accepted answer, criterion, rating scale or scoring denominator altered.
- Same Qwen2.5-1.5B-Instruct FP16 GGUF, size 3,560,416,288 bytes, SHA-256 verified `fc89e330deb3fd8fa560f1c0f35a1e2b8da96d59e13445559ed190307a6f5649`; existing Windows CPU/CUDA llama-cli b13368 commit 7b923e60a, version/required flags verified. Built-in chat template, no additional system prompt, single-turn, normal EOS, cap 128, context 1024, batch and microbatch 128, 4 threads and 4 batch threads, F16 KV, flash off, temperature zero, requested seed 42, internal warmup, offline, timeout 180 s. CPU no GPU compute, GPU full 29/29 layer offloading. Effective RNG seed not independently verified.
- Harness additions: four-cell quality pilot, conservative pre-launch context bound (UTF-8 byte budget plus 256 tokens reserved for fixed template/role overhead plus 128 output tokens), native actual prompt/cap/no-truncation checks, native sampled-token events and streamed chat content cross-check against console, EOS and length cap verification, category summaries, per-response anonymous scoring cards, and formal pilot-evidence gate. No runtime configuration changed. Native actual evaluated prompt checks and no-input-truncation markers passed on all runs. Original native responses kept, with NFC/trim only for objective scoring. A bounded native 127-style eval assumption from performance was not used; quality native generation event counters separately checked.
- All 13 offline tests passed before pilot and after parser repair. Historical earlier P1.2 quality logs were inspected offline only; not reused as current pilot evidence.

## Phase A - quality pilot

Pilot session: `benchmarks/raw/20270102T045742Z-1.1.0-pilot-quality-78c31eee/`.

```powershell
.\.venv\Scripts\python.exe -B src/benchmark_harness.py pilot --track quality
```

The first frozen objective and subjective items (O01 and S01) were selected before testing, each on both backends in protocol-relative order. No pilot data enters formal results.

| Backend | Item | Prompt tokens | Native sampled tokens | EOS | Layers | Exit / cleanup | Objective score | Status |
| --- | --- | ---: | ---: | --- | --- | --- | --- | --- |
| CPU | O01 | 44 | 3 | yes | 0/29 | 0 / PASS | 1 | PASS |
| GPU | O01 | 44 | 3 | yes | 29/29 | 0 / PASS | 1 | PASS |
| CPU | S01 | 44 | 50 | yes | 0/29 | 0 / PASS | not scored | PASS |
| GPU | S01 | 44 | 50 | yes | 29/29 | 0 / PASS | not scored | PASS |

All four runtime controls, response extraction and prompt/cap checks passed; native EOS events observed on both backends and no truncation. Objective exact matching verified; two blind JSON responses and individual scoring cards generated, private mapping separate; fields contain only randomized response ID, item ID, prompt, criteria, original response and truncation flag. No subjective scores entered. Pilot harness exited 0; no residual llama processes. Explicit formal entry gate verified matching pilot evidence and blind export.

## Phase B - formal inference

Session: `benchmarks/raw/20270102T045918Z-1.1.0-formal-quality-836d5dab/`.

```powershell
.\.venv\Scripts\python.exe -B src/benchmark_harness.py run --track quality --authorize-formal --pilot-evidence benchmarks/raw/20270102T045742Z-1.1.0-pilot-quality-78c31eee/trials.jsonl
```

All 48 scheduled requests (16 objective + 8 subjective per backend) launched exactly once in the defined O01-O16/S01-S08 order, alternating CPU/GPU based on item index. All process exit codes 0, no timeouts, cleanup verified, appropriate layer offloading and native generation budget/actual prompt verified. The original live ledger had 42 PASS and six FAIL, all caused by response-extraction validation. Those records and initial partial exports are immutable; no attempt was removed or repeated.

### Offline validation correction (no additional inference)

The six failures (two O07, two S07, two S08) were diagnosed as Windows stdout CRLF transport representation versus LF in the native chat stream. Offline comparison confirmed only CRLF-vs-LF differences, with all other control checks passing and native EOS present for all six. This was an extraction cross-check defect, not a model runtime failure. Corrected comparison normalizes CRLF to LF only when checking the console against native content; the canonical original native stream is retained verbatim for scoring (NFC/trim rule unchanged, no punctuation/format forgiveness). Also flag any response reaching the generation cap, including one native EOS at exactly 128 tokens, per the protocol. Added offline regression tests. Original trial ledger SHA-256 `45a237f2dfad399b2e91f97760abd233eb13ae78e78392accb4afbcfce1917fb`.

```powershell
.\.venv\Scripts\python.exe -B src/benchmark_harness.py review-quality --track quality --quality-evidence benchmarks/raw/20270102T045918Z-1.1.0-formal-quality-836d5dab/trials.jsonl
```

Derived directory: `reviewed-quality-3087bb08/` under the formal session. Original status/reason, original ledger hash, parser hash and source log/stdout hashes are preserved per reviewed row. The offline review produced 48 PASS, 0 FAIL; original 42/6 ledger and incomplete 12-card export remain stored separately, not overwritten. No retry, model launch or data substitution. All 48 valid results checked against exact plan, artifact paths, native stop, token counts, cap, backend and cleanup. 47 native EOS stops, one length stop; two responses reached the 128-token cap (one EOS at cap, one length stop). Those two are marked capped/truncated for manual scoring of returned text only. All subjective responses have now been exported after review.

## Objective evaluation (reviewed formal results only)

| Category | CPU correct/scheduled | GPU correct/scheduled |
| --- | ---: | ---: |
| Arithmetic | 2/4 (50%) | 2/4 (50%) |
| Logic | 2/4 (50%) | 2/4 (50%) |
| Reading/extraction | 4/4 (100%) | 4/4 (100%) |
| Instruction/formatting | 1/4 (25%) | 1/4 (25%) |
| **Overall** | **9/16 (56.25%)** | **9/16 (56.25%)** |

Coverage 16/16 valid per backend after review and 7 incorrect per backend. Intent-to-test and valid-only accuracy are both 56.25%. Original ledger had 15 valid objective items per backend and 9 correct, valid-only accuracy 60%; the corrected coverage restores the denominator without changing correct count. Each score independently recomputed using Unicode NFC, strip outer whitespace, case-sensitive exact accepted string; wrong answers and format mismatches remain incorrect. Small, synthetic fixed sample; equal aggregate accuracy is not proof of equal model behavior or general capability. Keep objective scores separate from subjective rubric scores.

## Subjective evaluation - pending blinded human review

16 valid formal responses (8 questions on each backend) and 64 binary criteria per reviewer are ready, zero scores entered. Use only the reviewed directory's `manual-review/` numbered TXT cards, in recorded shuffled order, one card at a time. Each card contains anonymous ID, frozen question, exact native response, cap flag, four frozen rubric criteria, blank score and reason fields. Save each rating before revealing the next card; use a reviewer pseudonym; prefer two independent reviewers (separate copies of blank cards) and record agreement/adjudication, otherwise label single-rater. All copies must remain within project. Private run-ID mapping stays outside human scoring view; do not open raw session ledger/mapping while scoring. A randomized JSON export is also available but use the one-card workflow to avoid revealing other answers before rating. No model/backend identifiers or timings were included in cards; keyword check found no obvious self-identifying model/backend metadata in reviewed response texts. No actual subjective score, normalized aggregate, agreement or quality conclusion is available until human ratings are supplied. Do not combine these with objective accuracy.

Reviewer scale: each of four criteria is 0 or 1 (no partial credit); sum 0-4 per item. After review, compute per-backend intent-to-test normalized score = total points / 32 * 100; valid-only score using rated valid coverage (report missing ratings and do not treat unreviewed responses as failures). Follow original failure/truncation policy. Do not use external AI services for scoring. Retain raw and adjudicated ratings separately.

## Resource and safety validation

All 48 resource gates passed unchanged. Entry CPU mean 2.24-6.02%, GPU mean 2.59-6.00%, GPU temp 42-44 C, free VRAM 6988-7026 MiB, available RAM 20.41-20.72 GiB, disk free 798.82-798.85 GiB, AC connected. Finish-to-next-start gaps 20.11-20.17 s (>=15 s). Final five-second snapshot: available RAM 20.60 GiB, disk free 798.82 GiB, CPU mean 4.04%, GPU mean 4.94%, GPU last temperature 42 C, VRAM used 881 MiB, reported free 7011 MiB, AC connected. Both harness sessions exited 0; post-session zero residual llama processes. Existing power profile, full-system snapshot and unintended external writes beyond observed evidence NOT VERIFIED. No intentional/observed external project writes, drivers/Windows/system settings changes, administrator actions, dependencies, WSL/Docker execution, device power changes, quantization, external AI, commit or push.

Raw pilot and formal ledgers, CSV, native logs/stdout/stderr/telemetry, original and reviewed exports and private mappings remain in Git-ignored locations. Dataset/model/config/protocol immutable. Review is a separate derived interpretation rather than a replacement of measured raw data. P1.4 inference and objective evaluation complete; **manual subjective rating remains pending**. P1.5 and P2 not executed.


---

## Finalization - 2027-01-02 (local), protocol v1.1.1

**P1.4 COMPLETE / PASS.** Formal inference and objective scores remain the v1.1.0 results above. Human ratings were completed while blinded, then the user explicitly authorized v1.1.1 before CPU/GPU unblinding. This minor post-scoring, pre-unblinding revision changes only justification documentation: score 0 requires a short reason; score 1 does not. Rationale: reduce clerical burden without changing any binary score, question, criterion, rubric, raw response, measurement, denominator or experimental treatment. Apply identically to FP16 and all future quantized models. The chronology is recorded to disclose this post-scoring protocol change rather than imply the rule was preregistered. All existing scores and reasons remain untouched.

Current config SHA-256: `749aae02b8884d8be5901d66ae8f593494bae960d61cb2980d09c7f93cd17c7b`; current methodology SHA-256: `ce6fba93a3332f965ae77b653b249e1aff4a75970cd18eb9b21747799cbc3a2b`. Original v1.1.0 config/methodology hashes and inference provenance remain above and in the original manifests. No historical data was rewritten. All 13 offline harness tests pass; no additional inference, quantization or model modification.

### Manual review validation (before unblinding)

- 16/16 unique response IDs and original prompt/response/rubric integrity verified against the reviewed blind export.
- 64/64 binary scores validated, including underscores surrounding score digits; all 62 score-1 values and 2 score-0 values preserved. Both required zero-score reasons present; 62 optional positive reasons blank. One consistent reviewer pseudonym; no missing required fields or identical-response scoring conflicts found. No automatic adjustment, no fabricated reasons or scores.
- Validation and raw-field blind ratings written to the ignored `manual-ratings-v1.1.1/` directory under `reviewed-quality-3087bb08/` **before** resolving the mapping. The 16 original card file SHA-256 values were preserved and rechecked after unblinding. Mapping is one-to-one to all 16 valid formal subjective responses; 8 per backend. Original failure/parser records, pilot, formal responses and raw scores remain separate.

### Final quality metrics (do not combine into one score)

| Metric | CPU | GPU |
| --- | ---: | ---: |
| Objective accuracy | 9/16 (56.25%) | 9/16 (56.25%) |
| Objective valid coverage | 16/16 | 16/16 |
| Subjective rubric points | 30/32 | 32/32 |
| Subjective normalized percentage | 93.75% | 100.00% |
| Subjective valid-only percentage | 93.75% | 100.00% |
| Subjective rated coverage | 8/8 | 8/8 |

| Subjective category | CPU | GPU |
| --- | ---: | ---: |
| Explanation | 8/8 (100.00%) | 8/8 (100.00%) |
| Summarization | 7/8 (87.50%) | 8/8 (100.00%) |
| Translation | 8/8 (100.00%) | 8/8 (100.00%) |
| Practical instructions/writing | 7/8 (87.50%) | 8/8 (100.00%) |

Individual item-specific rubric scores (C1-C4 in frozen order; criteria with the same number in different questions are not assumed equivalent):

| Item | CPU C1 | C2 | C3 | C4 | CPU total | GPU C1 | C2 | C3 | C4 | GPU total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| S01 | 1 | 1 | 1 | 1 | 4 | 1 | 1 | 1 | 1 | 4 |
| S02 | 1 | 1 | 1 | 1 | 4 | 1 | 1 | 1 | 1 | 4 |
| S03 | 1 | 1 | 1 | 0 | 3 | 1 | 1 | 1 | 1 | 4 |
| S04 | 1 | 1 | 1 | 1 | 4 | 1 | 1 | 1 | 1 | 4 |
| S05 | 1 | 1 | 1 | 1 | 4 | 1 | 1 | 1 | 1 | 4 |
| S06 | 1 | 1 | 1 | 1 | 4 | 1 | 1 | 1 | 1 | 4 |
| S07 | 1 | 1 | 1 | 0 | 3 | 1 | 1 | 1 | 1 | 4 |
| S08 | 1 | 1 | 1 | 1 | 4 | 1 | 1 | 1 | 1 | 4 |

Both deductions occurred on CPU S03 C4 and S07 C4 (format/fidelity and sentence/subject-line requirements respectively). The original human reasons are retained privately in the scored cards and JSONL; not replaced with generated explanations. Aggregate criterion positions C1/C2/C3/C4: CPU 8/8, 8/8, 8/8, 6/8; GPU 8/8, 8/8, 8/8, 8/8. These positions are bookkeeping only, not common capability categories. The GPU score is 6.25 percentage points higher for these subjective items; the sample is tiny and does not establish a causal GPU quality advantage. The objective score is unchanged and separate. Two capped outputs were flagged and assessed on visible text only; no inference failure after documented offline CRLF review. No missing ratings or missing output.

### Reviewer limitations and provenance

Single human rater with user-reported translation assistance during manual review; exact translation provider, scope and effects were not independently verified. Translation assistance is a potential interpretation influence, not an automatically assigned score or a second independent reviewer. No inter-rater reliability estimate or adjudication is available. The 0-only justification change occurred after ratings were entered and before unblinding; even though scores/rubrics were frozen, this makes documentation less exhaustive for positive scores. Report this limitation in future comparisons; use the same scoring/justification rule and preferably the same rater/translation approach for P2. No external AI scoring was performed in this finalization. Do not generalize beyond this finite synthetic dataset.

Original cards, blind and unblinded rating JSONL (including raw score/reason fields and pseudonym), pre-unblinding validation JSON, private mapping provenance, criterion CSV and quality summary JSON are stored in ignored `benchmarks/raw/20270102T045918Z-1.1.0-formal-quality-836d5dab/reviewed-quality-3087bb08/manual-ratings-v1.1.1/` (original cards remain in sibling `manual-review/`). No raw personal details or reasons copied into tracked documentation. All work confined to the repository; no intentional or observed external writes, system changes, dependency installs, extra inference, quantization, admin operations or commit/push. Full-system comparison not performed. P1.4 is finalized; P1.5 and P2 not executed.
