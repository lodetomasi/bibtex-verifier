#!/usr/bin/env python3
"""
generate_corrected_bib.py — Generate a corrected .bib file from verification results.

Takes the original .bib file and verification results JSON, and produces a new .bib
with corrections applied and comments explaining changes.

Usage:
    python3 generate_corrected_bib.py original.bib verification_results.json output.bib
"""

import sys
import re
import json


def load_results(results_path):
    """Load verification results from JSON."""
    with open(results_path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_corrections_map(results):
    """Build a map of entry_key -> corrections from results."""
    corrections = {}
    for r in results:
        key = r["key"]
        status = r.get("status", "unresolved")
        discrepancies = r.get("discrepancies", [])
        corrections_for_entry = {}
        comments = []

        if status == "error" and discrepancies:
            for field, bib_val, correct_val in discrepancies:
                corrections_for_entry[field] = correct_val
                comments.append(f"{field}: {bib_val} → {correct_val}")
        elif status == "warning":
            for field, bib_val, note in discrepancies:
                comments.append(f"WARNING {field}: {note}")
        elif status == "unverifiable":
            comments.append("UNVERIFIABLE: Could not find reliable source")
        elif status == "verified":
            comments.append("VERIFIED OK")

        if comments or corrections_for_entry:
            corrections[key] = {
                "status": status,
                "field_corrections": corrections_for_entry,
                "comments": comments,
            }

    return corrections


def apply_corrections(original_bib_path, corrections_map, output_path):
    """Read original .bib, apply corrections, write output."""
    with open(original_bib_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Find all entries and their positions
    entry_pattern = re.compile(
        r"(@\w+\s*\{\s*([^,\s]+)\s*,)", re.IGNORECASE
    )

    output_lines = []
    last_end = 0

    for match in entry_pattern.finditer(content):
        entry_key = match.group(2).strip()

        # Add content before this entry
        before = content[last_end : match.start()]
        output_lines.append(before)

        # Find end of this entry
        start = match.end()
        depth = 1
        pos = start
        while pos < len(content) and depth > 0:
            if content[pos] == "{":
                depth += 1
            elif content[pos] == "}":
                depth -= 1
            pos += 1

        entry_text = content[match.start() : pos]
        last_end = pos

        if entry_key in corrections_map:
            corr = corrections_map[entry_key]
            status = corr["status"]

            # Add status comment before entry
            if status == "error":
                for comment in corr["comments"]:
                    output_lines.append(f"% CORRECTED: {comment}\n")
            elif status == "warning":
                for comment in corr["comments"]:
                    output_lines.append(f"% {comment}\n")
            elif status == "unverifiable":
                output_lines.append(f"% UNVERIFIABLE: Could not verify this entry\n")
            elif status == "verified":
                output_lines.append(f"% VERIFIED OK\n")

            # Apply field corrections
            corrected_text = entry_text
            for field, new_value in corr["field_corrections"].items():
                corrected_text = replace_field(corrected_text, field, new_value)

            output_lines.append(corrected_text)
        else:
            output_lines.append(entry_text)

    # Add remaining content
    output_lines.append(content[last_end:])

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("".join(output_lines))

    print(f"Corrected .bib written to {output_path}")


def replace_field(entry_text, field_name, new_value):
    """Replace a field value in a BibTeX entry."""
    # Match field = {value} or field = "value" or field = number
    patterns = [
        # field = {value}
        (
            re.compile(
                rf"({field_name}\s*=\s*)\{{[^}}]*\}}",
                re.IGNORECASE,
            ),
            rf"\g<1>{{{new_value}}}",
        ),
        # field = "value"
        (
            re.compile(
                rf'({field_name}\s*=\s*)"[^"]*"',
                re.IGNORECASE,
            ),
            rf'\g<1>"{new_value}"',
        ),
        # field = number (for year)
        (
            re.compile(
                rf"({field_name}\s*=\s*)\d+",
                re.IGNORECASE,
            ),
            rf"\g<1>{new_value}",
        ),
    ]

    for pattern, replacement in patterns:
        new_text, count = pattern.subn(replacement, entry_text, count=1)
        if count > 0:
            return new_text

    return entry_text


def main():
    if len(sys.argv) < 4:
        print(
            "Usage: python3 generate_corrected_bib.py original.bib results.json output.bib",
            file=sys.stderr,
        )
        sys.exit(1)

    original_path = sys.argv[1]
    results_path = sys.argv[2]
    output_path = sys.argv[3]

    results = load_results(results_path)
    corrections = build_corrections_map(results)

    # Count corrections
    n_errors = sum(1 for c in corrections.values() if c["status"] == "error")
    n_warnings = sum(1 for c in corrections.values() if c["status"] == "warning")
    n_verified = sum(1 for c in corrections.values() if c["status"] == "verified")
    n_unverifiable = sum(
        1 for c in corrections.values() if c["status"] == "unverifiable"
    )

    print(f"Corrections to apply: {n_errors} errors, {n_warnings} warnings")
    print(f"Verified OK: {n_verified}, Unverifiable: {n_unverifiable}")

    apply_corrections(original_path, corrections, output_path)


if __name__ == "__main__":
    main()
