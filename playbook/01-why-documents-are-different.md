# 1. Why evaluating generated documents is different

Chat evals grade one short answer. A generated document is long, structured, cited and read by people who will act on it. A single wrong number in paragraph six can sink the whole thing, however good the rest reads.

## Failure modes that matter most
| Failure | Example | Why it's dangerous |
|---|---|---|
| Fabricated citation | Cites [9], a paper that doesn't exist | Destroys trust in every other citation |
| Bad source | Cites a retracted study | Looks legitimate; reviewers often miss it |
| Number drift | Writes 76.4 when the data says 74.2 | Plausible, so it survives a skim |
| Uncited claim | "Surveys report that few students self-test." | Can't be checked |
| Reference list errors | Wrong year, a reference never cited | Signals carelessness to reviewers |
| Overclaiming | "These results prove…" | Misstates the evidence |
| Missing section | No Limitations | Fails the template or journal rules |

## Score the document by its weakest claim
An average hides the one fabricated reference. So in this repo:
- **Must pass (zero tolerance):** structure, citation validity, retracted works, numbers, reference list, overclaiming
- **Thresholds:** citation coverage ≥ 90%, source coverage ≥ 80%

## Ground truth comes first
You can't check grounding without the sources. Every generation run needs a fixed input pack (here `data/bibliography.json` and `data/study_data.json`) that the evaluator also reads.
