import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "evals"))
import checks  # noqa: E402

BIB = json.loads((ROOT / "data/bibliography.json").read_text())
STUDY = json.loads((ROOT / "data/study_data.json").read_text())
TEMPLATE = json.loads((ROOT / "data/template.json").read_text())


def run(check, md):
    return check(sections=checks.parse_draft(md), bib=BIB, study=STUDY, template=TEMPLATE)


def test_citations_parsed_from_groups():
    assert checks.citations_in("as shown [1, 2] and [5]") == [1, 2, 5]


def test_numbers_ignore_citation_markers():
    assert checks.numbers_in("1,105 students [4]") == {1105.0}


def test_invalid_citation_flagged():
    r = run(checks.check_citation_validity, "## Introduction\nSomething [42].")
    assert not r.passed


def test_retracted_citation_flagged():
    r = run(checks.check_retracted, "## Introduction\nIt doubled retention [6].")
    assert not r.passed


def test_number_must_match_cited_source():
    ok = run(checks.check_numeric_fidelity, "## Related Work\nA meta-analysis of 29 studies [2].")
    bad = run(checks.check_numeric_fidelity, "## Related Work\nA meta-analysis of 31 studies [2].")
    assert ok.passed and not bad.passed


def test_uncited_claim_flagged():
    r = run(checks.check_citation_coverage, "## Related Work\nOne survey found most students reread.")
    assert not r.passed


def test_reference_year_mismatch():
    md = "## Introduction\nSee [1].\n## References\n[1] Hale, M. and Okafor, J. (2015). Retrieval practice and durable learning in undergraduate science. Journal of Learning Research."
    r = run(checks.check_reference_list, md)
    assert any("year 2015" in i for i in r.issues)


def test_overclaim_word_boundary():
    assert run(checks.check_overclaiming, "## Discussion\nThese results prove it.").issues
    assert not run(checks.check_overclaiming, "## Discussion\nResults may improve outcomes.").issues


def test_sample_drafts():
    v1 = (ROOT / "samples/draft_v1.md").read_text()
    v2 = (ROOT / "samples/draft_v2.md").read_text()
    assert all(r.passed for r in checks.evaluate(v1, BIB, STUDY, TEMPLATE))
    assert not all(r.passed for r in checks.evaluate(v2, BIB, STUDY, TEMPLATE))
