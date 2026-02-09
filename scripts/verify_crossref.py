#!/usr/bin/env python3
"""
verify_crossref.py — Verify BibTeX entries against CrossRef API.

Takes parsed entries JSON and queries CrossRef for each entry.
Handles API blocks gracefully (common in Claude.ai sandbox).

Usage:
    python3 verify_crossref.py parsed_entries.json crossref_results.json
"""

import sys
import json
import urllib.request
import urllib.parse
import urllib.error
import time
import re


CROSSREF_API = "https://api.crossref.org"
USER_AGENT = "BibTeXVerifier/1.0 (mailto:bibtex-verifier@example.com)"
TIMEOUT = 10  # seconds per request


def query_by_doi(doi):
    """Query CrossRef for a specific DOI."""
    url = f"{CROSSREF_API}/works/{urllib.parse.quote(doi, safe='')}"
    return _make_request(url)


def query_by_title_author(title, author=None):
    """Query CrossRef by title and optional author."""
    params = {"query.title": title, "rows": 3}
    if author:
        # Extract first author surname
        surname = extract_first_surname(author)
        if surname:
            params["query.author"] = surname

    query_string = urllib.parse.urlencode(params)
    url = f"{CROSSREF_API}/works?{query_string}"
    return _make_request(url)


def extract_first_surname(author_string):
    """Extract the first author's surname from a BibTeX author field."""
    # Handle "Surname, Name and Surname2, Name2" format
    first_author = author_string.split(" and ")[0].strip()
    if "," in first_author:
        return first_author.split(",")[0].strip()
    # Handle "Name Surname" format
    parts = first_author.strip().split()
    if parts:
        return parts[-1]
    return None


def _make_request(url):
    """Make an HTTP request to CrossRef API."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}", "blocked": False}
    except urllib.error.URLError as e:
        return {"error": str(e.reason), "blocked": True}
    except Exception as e:
        return {"error": str(e), "blocked": True}


def compare_fields(bib_entry, crossref_item):
    """Compare BibTeX fields against CrossRef data."""
    discrepancies = []
    matches = []
    cr = crossref_item

    bib = bib_entry["fields"]

    # Title comparison
    cr_title = ""
    if "title" in cr and cr["title"]:
        cr_title = cr["title"][0] if isinstance(cr["title"], list) else cr["title"]

    if cr_title and "title" in bib:
        bib_title_clean = re.sub(r"[{}]", "", bib["title"]).strip().lower()
        cr_title_clean = cr_title.strip().lower()
        if bib_title_clean == cr_title_clean:
            matches.append(("title", bib["title"], cr_title))
        elif _fuzzy_title_match(bib_title_clean, cr_title_clean):
            matches.append(("title", bib["title"], cr_title))
        else:
            discrepancies.append(("title", bib["title"], cr_title))

    # Year comparison
    cr_year = None
    for date_field in ["published-print", "published-online", "created"]:
        if date_field in cr and "date-parts" in cr[date_field]:
            parts = cr[date_field]["date-parts"]
            if parts and parts[0]:
                cr_year = str(parts[0][0])
                break

    if cr_year and "year" in bib:
        bib_year = str(bib["year"]).strip()
        if bib_year == cr_year:
            matches.append(("year", bib_year, cr_year))
        elif abs(int(bib_year) - int(cr_year)) <= 1:
            discrepancies.append(("year", bib_year, f"{cr_year} (±1 year)"))
        else:
            discrepancies.append(("year", bib_year, cr_year))

    # Author comparison
    if "author" in cr:
        cr_authors = []
        for a in cr["author"]:
            name_parts = []
            if "family" in a:
                name_parts.append(a["family"])
            if "given" in a:
                name_parts.append(a["given"])
            cr_authors.append(", ".join(name_parts))
        cr_author_str = " and ".join(cr_authors)

        if "author" in bib:
            matches.append(("authors_crossref", bib["author"], cr_author_str))

    # DOI comparison
    if "DOI" in cr and "doi" in bib:
        cr_doi = cr["DOI"].lower().strip()
        bib_doi = bib["doi"].lower().strip()
        if cr_doi == bib_doi:
            matches.append(("doi", bib["doi"], cr["DOI"]))
        else:
            discrepancies.append(("doi", bib["doi"], cr["DOI"]))

    # Volume
    if "volume" in cr and "volume" in bib:
        if str(bib["volume"]).strip() == str(cr["volume"]).strip():
            matches.append(("volume", bib["volume"], cr["volume"]))
        else:
            discrepancies.append(("volume", bib["volume"], cr["volume"]))

    # Pages
    if "page" in cr and "pages" in bib:
        cr_pages = cr["page"].replace("–", "--").replace("-", "--")
        bib_pages = bib["pages"].replace("–", "--").replace("-", "--")
        if cr_pages == bib_pages:
            matches.append(("pages", bib["pages"], cr["page"]))
        else:
            discrepancies.append(("pages", bib["pages"], cr["page"]))

    # Container title (journal/conference)
    if "container-title" in cr and cr["container-title"]:
        cr_venue = cr["container-title"][0] if isinstance(cr["container-title"], list) else cr["container-title"]
        bib_venue = bib.get("journal", bib.get("booktitle", ""))
        if bib_venue and cr_venue:
            matches.append(("venue_crossref", bib_venue, cr_venue))

    return {
        "matches": matches,
        "discrepancies": discrepancies,
        "crossref_data": {
            "title": cr_title,
            "year": cr_year,
            "doi": cr.get("DOI", ""),
            "venue": cr.get("container-title", [""])[0] if cr.get("container-title") else "",
        },
    }


def _fuzzy_title_match(a, b):
    """Check if two titles are close enough (ignoring minor differences)."""
    # Remove common noise
    for char in ".:;,!?'\"()[]{}":
        a = a.replace(char, "")
        b = b.replace(char, "")
    a = " ".join(a.split())
    b = " ".join(b.split())
    # Check if one contains the other or very high overlap
    if a in b or b in a:
        return True
    words_a = set(a.split())
    words_b = set(b.split())
    if len(words_a) == 0 or len(words_b) == 0:
        return False
    overlap = len(words_a & words_b) / max(len(words_a), len(words_b))
    return overlap > 0.85


def verify_entry(entry):
    """Verify a single BibTeX entry against CrossRef."""
    fields = entry["fields"]
    result = {
        "key": entry["key"],
        "type": entry["type"],
        "status": "unresolved",
        "method": None,
        "matches": [],
        "discrepancies": [],
        "crossref_data": None,
        "error": None,
    }

    # Strategy 1: Query by DOI
    if "doi" in fields and fields["doi"]:
        doi = fields["doi"].strip()
        resp = query_by_doi(doi)

        if "blocked" in resp and resp["blocked"]:
            result["error"] = "CrossRef API blocked"
            return result

        if "error" not in resp and "message" in resp:
            comparison = compare_fields(entry, resp["message"])
            result["method"] = "doi_lookup"
            result["matches"] = comparison["matches"]
            result["discrepancies"] = comparison["discrepancies"]
            result["crossref_data"] = comparison["crossref_data"]

            if comparison["discrepancies"]:
                result["status"] = "error"
            else:
                result["status"] = "verified"
            return result

    # Strategy 2: Query by title + author
    title = fields.get("title", "")
    author = fields.get("author", "")
    if title:
        time.sleep(0.5)  # Rate limiting
        resp = query_by_title_author(title, author)

        if "blocked" in resp and resp["blocked"]:
            result["error"] = "CrossRef API blocked"
            return result

        if "error" not in resp and "message" in resp:
            items = resp["message"].get("items", [])
            if items:
                # Take best match
                best = items[0]
                comparison = compare_fields(entry, best)
                result["method"] = "title_search"
                result["matches"] = comparison["matches"]
                result["discrepancies"] = comparison["discrepancies"]
                result["crossref_data"] = comparison["crossref_data"]

                # Check if the match is actually for our paper
                cr_title = comparison["crossref_data"].get("title", "").lower()
                bib_title = re.sub(r"[{}]", "", title).strip().lower()
                if _fuzzy_title_match(bib_title, cr_title):
                    if comparison["discrepancies"]:
                        result["status"] = "error"
                    else:
                        result["status"] = "verified"
                else:
                    result["status"] = "unresolved"
                    result["error"] = "CrossRef best match doesn't match title"
                return result

    result["error"] = "No DOI and no title to search"
    return result


def main():
    if len(sys.argv) < 3:
        print(
            "Usage: python3 verify_crossref.py parsed_entries.json results.json",
            file=sys.stderr,
        )
        sys.exit(1)

    input_path = sys.argv[1]
    output_path = sys.argv[2]

    with open(input_path, "r", encoding="utf-8") as f:
        entries = json.load(f)

    print(f"Verifying {len(entries)} entries against CrossRef...")

    results = []
    blocked = False

    for i, entry in enumerate(entries):
        if blocked:
            results.append(
                {
                    "key": entry["key"],
                    "type": entry["type"],
                    "status": "unresolved",
                    "method": None,
                    "matches": [],
                    "discrepancies": [],
                    "crossref_data": None,
                    "error": "CrossRef API blocked (skipping remaining)",
                }
            )
            continue

        print(f"  [{i+1}/{len(entries)}] {entry['key']}...", end=" ")
        result = verify_entry(entry)
        results.append(result)

        if result.get("error") == "CrossRef API blocked":
            blocked = True
            print("BLOCKED")
            print("  CrossRef API is blocked. Remaining entries will need web search.")
        else:
            print(result["status"].upper())

        time.sleep(0.3)  # Rate limiting

    # Summary
    statuses = {}
    for r in results:
        statuses[r["status"]] = statuses.get(r["status"], 0) + 1

    print(f"\nResults:")
    for status, count in sorted(statuses.items()):
        print(f"  {status}: {count}")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"Results written to {output_path}")


if __name__ == "__main__":
    main()
