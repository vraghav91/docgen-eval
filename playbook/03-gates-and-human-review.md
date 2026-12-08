# 3. Release gates and human review

Automated checks don't replace reviewers. They decide **what reviewers spend time on**.

## Three tiers
| Tier | Who | What |
|---|---|---|
| 1. Automated gate | CI, every run | Hard failures: fake or retracted citations, wrong numbers, missing sections |
| 2. LLM judge | Every draft that passes tier 1 | Does each citation support its claim? Is the tone appropriately cautious? |
| 3. Human review | Sampled drafts, plus all flagged ones | Final judgement, and labels to recalibrate tiers 1 and 2 |

## When to run the gate
- Any prompt or template change
- Model or model-version change
- Changes to how sources are retrieved or formatted
- New document type

## Product metrics to track
- **Gate pass rate** on the first try (generation quality)
- **Reviewer edit rate:** share of sentences a human changes
- **Escaped defects:** issues found after sign-off; each one becomes a new check or test case
- **Time to approved draft**

## When the gate blocks
Read the issue list. Each issue names the section, the sentence and the reason, so the writer or the prompt can be fixed directly instead of re-generating blindly.
