# docgen-eval

> Claim-level evaluation for AI-generated research papers: catch made-up citations, retracted sources, wrong numbers and overclaiming before a draft reaches a reviewer.

![evals](https://github.com/vraghav91/docgen-eval/actions/workflows/evals.yml/badge.svg)

```
=== samples/draft_v2.md ===
Check                   Result    Score  Issues
----------------------------------------------------
structure               FAIL        89%  1
citation_validity       FAIL        91%  1
no_retracted_citations  FAIL          -  1
citation_coverage       FAIL        88%  1
numeric_fidelity        FAIL        91%  3
reference_list          FAIL          -  2
no_overclaiming         FAIL          -  4
source_coverage         PASS        86%  1

  - numeric_fidelity: [Results] 76.4 not found in cited sources or study data
  - citation_validity: cites [9], not in bibliography
  - no_retracted_citations: cites retracted work [6]
  ...
GATE: BLOCKED
```

## 🎯 Problem
LLMs write fluent, well-structured documents. Fluency hides the errors that matter: a citation to a paper that doesn't exist, a number that's slightly off, a retracted study, a conclusion stronger than the evidence. Reviewers can't check every sentence, and generic "quality scores" average these failures away.

## 💡 Solution
A test harness that checks a generated paper **sentence by sentence** against its ground truth:

- **Input pack:** a fictional university study, *"Spaced Retrieval Practice and Long-Term Retention in First-Year Statistics Students"* (Northbridge University), with an 8-paper bibliography (one retracted) and the study's own result data
- **8 deterministic checks:** template structure, citation validity, retracted sources, citation coverage for claims, numeric fidelity, reference-list accuracy, overclaiming language and source coverage
- **A release gate** (`evals/gate.json`): zero tolerance on fabrication, numbers and references, with thresholds on coverage
- **Two sample drafts:** `draft_v1.md` passes and `draft_v2.md` has 7 planted defect types and is blocked
- **Live generation** (`generate/generate.py`): draft the paper with a real model, then run the same gate
- **CI** that runs the gate on every push
- **A short playbook** on evaluating generated documents (`playbook/`)

> Everything in `data/` and `samples/` is fictional: the university, authors, papers and results. The sample drafts were written by hand to demonstrate the checks.

## 📏 How success is measured
| Check | Gate rule |
|---|---|
| Structure (all 9 sections, in order) | Must pass |
| Citation validity (no references outside the bibliography) | Must pass |
| No retracted citations | Must pass |
| Numeric fidelity (every number traceable) | Must pass |
| Reference list (matches bibliography and in-text citations) | Must pass |
| No overclaiming language | Must pass |
| Citation coverage of factual claims | ≥ 90% |
| Source coverage (usable sources cited) | ≥ 80% |

## ⚖️ Tradeoffs and decisions
| Decision | Options considered | Why |
|---|---|---|
| Grade claims, not documents | One holistic score, LLM rating 1–10 | One fabricated reference should fail the draft; averages hide it |
| Deterministic checks first | LLM-as-judge for everything | Fabrication and number errors are exact to verify; deterministic checks are free, fast and repeatable |
| Numbers must match cited source *or* study data | Cited source only | Results sections report the paper's own data without citations |
| Zero tolerance on fabrication | Thresholds for everything | A reviewer who finds one fake reference stops trusting the rest |
| Fictional data | Real papers | Safe to publish, no copyright issues, and the defects are known in advance |
| No dependencies to run checks | NLP libraries, eval frameworks | Easy to read, fork and run in seconds |

**Not built yet (on purpose):** semantic support checking (does the source actually say this?), numbers written as words, multi-document batches and reviewer dashboards. See the roadmap.

## 🛡️ Risks and limitations
- A number that exists in the source but is attached to the wrong outcome will pass. Semantic checking needs an LLM judge.
- Claim detection uses digits and reporting words, so some claims phrased without them will be missed.
- The overclaiming list is a starting point. Words like "always" can be legitimate in context.
- The input pack is small. Real use needs many papers and document types.

## ▶️ Run it
```bash
git clone https://github.com/vraghav91/docgen-eval.git
cd docgen-eval

# Evaluate the sample drafts: no install, no API key
python evals/run_eval.py samples/draft_v1.md samples/draft_v2.md

# Unit tests
pip install pytest && pytest -q

# Generate a draft with a live model, then evaluate it
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...          # optional: export GEN_MODEL=...
python generate/generate.py --out samples/draft_live.md
python evals/run_eval.py samples/draft_live.md --json results/live.json
```

## 📚 Playbook
1. [Why evaluating generated documents is different](playbook/01-why-documents-are-different.md)
2. [Claim-level grounding](playbook/02-claim-level-grounding.md)
3. [Release gates and human review](playbook/03-gates-and-human-review.md)

## 🗂️ Repo layout
```
data/
  bibliography.json    8 fictional papers (1 retracted)
  study_data.json      the paper's own fictional results
  template.json        required sections, overclaim terms, claim markers
samples/
  draft_v1.md          clean draft (passes)
  draft_v2.md          draft with planted defects (blocked)
evals/
  checks.py            the 8 checks
  gate.json            release rules
  run_eval.py          runner + gate (exit 1 = blocked)
generate/generate.py   live draft generation
playbook/              3 short chapters
tests/                 unit tests
```

## 🗺️ Roadmap
- [ ] LLM judge: does each cited source support its sentence? Calibrated on human labels
- [ ] Publish live results for 2–3 models, including first-try gate pass rate
- [ ] Detect numbers written as words
- [ ] Batch mode with an HTML report for reviewers
- [ ] More document types (grant proposal, systematic review)

---
Built by [RV](https://github.com/vraghav91), Senior PM working on GenAI safety and LLM evaluation. Companion to [llm-eval-playbook](https://github.com/vraghav91/llm-eval-playbook). Feedback welcome via Issues.

MIT License
