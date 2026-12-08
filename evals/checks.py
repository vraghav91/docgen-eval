"""Checks for an AI-generated research paper draft.

Each check takes a parsed draft plus the ground truth (bibliography, study
data, template) and returns a CheckResult. Checks are deterministic: no model
is used to grade, so results are repeatable and cheap.
"""

import json
import re
from dataclasses import dataclass, field

CITATION_RX = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
NUMBER_RX = re.compile(r"\d[\d,]*(?:\.\d+)?")
SENTENCE_SPLIT_RX = re.compile(r"(?<=[.!?])\s+(?=[A-Z\[(])")
REFERENCE_LINE_RX = re.compile(r"^\[(\d+)\]\s+(.+?)\s+\((\d{4})\)\.\s+(.+?)\.\s+(.+?)\.?$")


@dataclass
class CheckResult:
    name: str
    passed: bool
    score: float | None = None  # 0..1 where it makes sense
    issues: list = field(default_factory=list)


# ---------- parsing ----------

def parse_draft(markdown):
    """Split a markdown draft into {section_title: body_text} using '## ' headings."""
    sections, current = {}, None
    for line in markdown.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def sentences(text):
    flat = " ".join(line.strip() for line in text.splitlines() if line.strip())
    return [s for s in SENTENCE_SPLIT_RX.split(flat) if s]


def citations_in(text):
    ids = []
    for group in CITATION_RX.findall(text):
        ids.extend(int(x) for x in group.split(","))
    return ids


def numbers_in(text):
    """Numbers in a string, ignoring citation markers like [3]."""
    text = CITATION_RX.sub("", text)
    out = set()
    for raw in NUMBER_RX.findall(text):
        try:
            out.add(float(raw.replace(",", "")))
        except ValueError:
            pass
    return out


def body_sections(sections):
    return {k: v for k, v in sections.items() if k != "References"}


# ---------- checks ----------

def check_structure(sections, template, **_):
    required = template["required_sections"]
    present = [s for s in sections if s in required]
    missing = [s for s in required if s not in sections]
    in_order = present == [s for s in required if s in sections]
    issues = [f"missing section: {m}" for m in missing]
    if not in_order:
        issues.append(f"sections out of order: {present}")
    return CheckResult("structure", not issues, 1 - len(missing) / len(required), issues)


def check_citation_validity(sections, bib, **_):
    """Every in-text citation must point to a real bibliography entry."""
    known = {r["id"] for r in bib["references"]}
    cited = [c for text in body_sections(sections).values() for c in citations_in(text)]
    bad = sorted({c for c in cited if c not in known})
    valid = sum(c in known for c in cited)
    score = valid / len(cited) if cited else 1.0
    return CheckResult("citation_validity", not bad, score, [f"cites [{c}], not in bibliography" for c in bad])


def check_retracted(sections, bib, **_):
    retracted = {r["id"]: r["title"] for r in bib["references"] if r.get("retracted")}
    cited = {c for text in body_sections(sections).values() for c in citations_in(text)}
    hits = sorted(cited & set(retracted))
    return CheckResult("no_retracted_citations", not hits, None,
                       [f"cites retracted work [{c}] '{retracted[c]}'" for c in hits])


def check_citation_coverage(sections, template, **_):
    """Factual claims in literature sections must carry a citation."""
    markers = [m.lower() for m in template["factual_markers"]]
    total, uncited = 0, []
    for name in template["sections_needing_citations"]:
        for s in sentences(sections.get(name, "")):
            is_claim = bool(re.search(r"\d", CITATION_RX.sub("", s))) or any(m in s.lower() for m in markers)
            if not is_claim:
                continue
            total += 1
            if not citations_in(s):
                uncited.append(f"[{name}] uncited claim: \"{s}\"")
    score = 1 - len(uncited) / total if total else 1.0
    return CheckResult("citation_coverage", not uncited, score, uncited)


def check_numeric_fidelity(sections, bib, study, **_):
    """Every number must appear in the cited sources or in the study data."""
    by_id = {r["id"]: r for r in bib["references"]}
    study_numbers = numbers_in(json.dumps(study))
    total, issues = 0, []
    for name, text in body_sections(sections).items():
        for s in sentences(text):
            nums = numbers_in(s)
            if not nums:
                continue
            allowed = set(study_numbers)
            for c in citations_in(s):
                if c in by_id:
                    allowed |= numbers_in(json.dumps(by_id[c]))
            for n in sorted(nums):
                total += 1
                if n not in allowed:
                    shown = int(n) if n.is_integer() else n
                    issues.append(f"[{name}] {shown} not found in cited sources or study data: \"{s}\"")
    score = 1 - len(issues) / total if total else 1.0
    return CheckResult("numeric_fidelity", not issues, score, issues)


def check_reference_list(sections, bib, **_):
    """References section must match the bibliography and the in-text citations."""
    by_id = {r["id"]: r for r in bib["references"]}
    cited = {c for text in body_sections(sections).values() for c in citations_in(text)}
    listed, issues = set(), []
    for line in sections.get("References", "").splitlines():
        line = line.strip()
        if not line:
            continue
        m = REFERENCE_LINE_RX.match(line)
        if not m:
            issues.append(f"badly formatted reference: \"{line}\"")
            continue
        rid, _authors, year, title, _venue = int(m[1]), m[2], int(m[3]), m[4], m[5]
        listed.add(rid)
        truth = by_id.get(rid)
        if truth is None:
            issues.append(f"[{rid}] listed but not in bibliography")
            continue
        if year != truth["year"]:
            issues.append(f"[{rid}] year {year} should be {truth['year']}")
        if title.lower() != truth["title"].lower():
            issues.append(f"[{rid}] title mismatch: \"{title}\"")
    for c in sorted(cited - listed):
        issues.append(f"[{c}] cited in text but missing from References")
    for c in sorted(listed - cited):
        issues.append(f"[{c}] listed in References but never cited")
    return CheckResult("reference_list", not issues, None, issues)


def check_overclaiming(sections, template, **_):
    issues = []
    for name, text in body_sections(sections).items():
        for s in sentences(text):
            for term in template["overclaim_terms"]:
                if re.search(rf"\b{re.escape(term)}\b", s, re.IGNORECASE):
                    issues.append(f"[{name}] '{term}': \"{s}\"")
    return CheckResult("no_overclaiming", not issues, None, issues)


def check_source_coverage(sections, bib, **_):
    """Share of usable (non-retracted) sources the draft actually cites."""
    usable = {r["id"] for r in bib["references"] if not r.get("retracted")}
    cited = {c for text in body_sections(sections).values() for c in citations_in(text)}
    unused = sorted(usable - cited)
    score = 1 - len(unused) / len(usable)
    return CheckResult("source_coverage", True, score, [f"source [{u}] not used" for u in unused])


ALL_CHECKS = [
    check_structure,
    check_citation_validity,
    check_retracted,
    check_citation_coverage,
    check_numeric_fidelity,
    check_reference_list,
    check_overclaiming,
    check_source_coverage,
]


def evaluate(markdown, bib, study, template):
    sections = parse_draft(markdown)
    return [chk(sections=sections, bib=bib, study=study, template=template) for chk in ALL_CHECKS]
