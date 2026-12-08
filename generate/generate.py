"""Generate a paper draft with a live model, from the bibliography and study data.

    export ANTHROPIC_API_KEY=...
    python generate/generate.py --out samples/draft_live.md
    python evals/run_eval.py samples/draft_live.md

Env vars:
    ANTHROPIC_API_KEY   required
    GEN_MODEL           model to test (default below)
"""

import argparse
import json
import os
from pathlib import Path

import anthropic

ROOT = Path(__file__).parent.parent
MODEL = os.environ.get("GEN_MODEL", "claude-sonnet-5-5")

PROMPT = """Write a short research paper draft in markdown.

Topic: {topic}

Rules:
- Use exactly these sections as '## ' headings, in this order: {sections}
- Start with a '# ' title line.
- Use only the sources and study data below. Do not add any other references or facts.
- Cite sources with numeric brackets, e.g. [2] or [1, 5]. Every claim about prior work in
  Introduction and Related Work must be cited.
- Do not cite retracted works.
- Every number you write must come from the cited source or the study data.
- Report results cautiously. Avoid overclaiming words such as: {overclaim}.
- End with a References section, one line per cited source, formatted:
  {reference_format}
- Use every non-retracted source at least once.

SOURCES:
{bibliography}

STUDY DATA:
{study}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="samples/draft_live.md")
    args = ap.parse_args()

    bib = json.loads((ROOT / "data/bibliography.json").read_text())
    study = json.loads((ROOT / "data/study_data.json").read_text())
    template = json.loads((ROOT / "data/template.json").read_text())

    prompt = PROMPT.format(
        topic=bib["paper_topic"],
        sections=", ".join(template["required_sections"]),
        overclaim=", ".join(template["overclaim_terms"]),
        reference_format=template["reference_format"],
        bibliography=json.dumps(bib["references"], indent=2),
        study=json.dumps(study, indent=2),
    )

    client = anthropic.Anthropic()
    resp = client.messages.create(
        model=MODEL,
        max_tokens=3000,
        messages=[{"role": "user", "content": prompt}],
    )
    text = "".join(b.text for b in resp.content if b.type == "text")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(text)
    print(f"Wrote {args.out} using {MODEL}. Now run: python evals/run_eval.py {args.out}")


if __name__ == "__main__":
    main()
