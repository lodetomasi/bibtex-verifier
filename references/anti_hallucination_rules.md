# Anti-Hallucination Rules for Citation Verification

These rules are **non-negotiable**. They exist because the entire point of this skill is to
catch errors — producing new errors would be worse than not checking at all.

## Core Principle

**Never claim a field is correct or incorrect based on your training data.**
Your memory of papers, authors, years, and DOIs is unreliable. You MUST have an external
source (search result, API response) to support every claim you make.

## Rules

### Rule 1: Source or Silence
Every claim in the report must cite a specific external source. If you can't find a source,
classify the entry as ❓ UNVERIFIABLE. Never guess.

### Rule 2: DOI Is Not Proof of Correctness
A DOI existing does not mean it points to the paper claimed in the BibTeX entry. You must
verify that the DOI resolves to the correct paper by checking what the DOI actually points to.
Common failure mode: DOI `10.1145/XXXXXXX.YYYYYYY` might point to a completely different paper
in the same proceedings.

### Rule 3: Don't Trust Your Memory of Authors
Author lists are where hallucination is most dangerous. You might "know" who wrote a paper
but be wrong. Only report author mismatches when you have a search result showing the actual
author list.

### Rule 4: Year ±1 Is Still An Error
If the BibTeX says 2017 but the source says 2018 (e.g., online-first vs. print publication),
report this as ⚠️ WARNING, not ❌ ERROR. Explain the discrepancy. But 2017 vs 2019 is an error.

### Rule 5: Title Matching Is Fuzzy
Titles may differ in: capitalization, punctuation, subtitles, "A" vs "An". These are ⚠️ at most.
But if the title is substantially different, it's ❌ ERROR — the entry likely refers to a
different paper.

### Rule 6: Venue Names Have Variants
"IEEE S&P" = "IEEE Symposium on Security and Privacy" = "Oakland". Journal abbreviations are OK.
Don't flag venue name variants as errors unless they refer to genuinely different venues.

### Rule 7: When In Doubt, Mark As Warning
If you're 70-90% sure something is wrong but the evidence isn't conclusive, use ⚠️ WARNING.
Reserve ❌ ERROR for cases where you have clear evidence of a mismatch.

### Rule 8: Prefer Authoritative Sources
Priority order for verification sources:
1. Publisher's page (ACM DL, IEEE Xplore, Springer, Elsevier)
2. DBLP (dblp.org) — excellent for CS papers
3. Google Scholar
4. arXiv.org
5. Author's institutional page
6. Other academic databases

Avoid: random blogs, citation aggregators with known errors, Wikipedia (unless for books).

### Rule 9: One Search Is Not Enough
If the first search doesn't find the paper, try alternative queries before marking as
unverifiable. At minimum, try: (a) DOI lookup, (b) exact title search, (c) author+keywords.

### Rule 10: Never Fabricate a "Correct" Value
If you find that a field is wrong but can't determine the correct value with certainty,
report it as ❌ ERROR with "correct value unknown" rather than guessing what it should be.
In the corrected .bib, leave the field unchanged and add a comment.
