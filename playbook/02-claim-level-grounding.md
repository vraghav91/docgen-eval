# 2. Claim-level grounding

Grade sentences, not documents. Each sentence is a claim that can be traced to a source, or it can't.

## The method used here
1. **Parse** the draft into sections and sentences.
2. **Find claims:** a sentence is a factual claim if it has a number or a reporting word (found, reported, showed, survey, meta-analysis…).
3. **Check citations exist:** every `[n]` must be in the bibliography and not retracted.
4. **Check coverage:** claims in Introduction and Related Work must carry a citation.
5. **Check numbers:** every number in a sentence must appear in the sources it cites, or in the study's own data.
6. **Check the reference list:** it must match the bibliography (title, year) and the in-text citations both ways.

## Why deterministic first
These checks are exact, cheap, and the same every run. They catch the failures that are easiest to verify and most damaging: fabricated or retracted references and wrong numbers.

## What they can't catch
- A number that exists in the source but is attached to the wrong outcome
- A cited source that doesn't actually support the sentence's meaning
- Numbers written as words ("three-quarters")

These need an **LLM judge** that reads the claim and the cited source together and labels it *supported*, *partially supported* or *unsupported*. Calibrate that judge against 50+ human labels before you gate on it.
