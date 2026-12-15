#!/usr/bin/env python3
"""Flag duplicate gift rows across the Track 2 platform exports.

    python tools/export_duplicates.py [--pack DIR] [--out FILE]

Reads the two exports in <pack>/data/fundraising/track2/platform-exports/:
  actblue_charities_export.csv  (id: receipt_id,     time: date,       email: donor_email, amount: amount)
  betterunite_export.csv        (id: transaction_id, time: created_at, email: email,       amount: amount_usd)

Every row becomes a "gift row" keyed by (platform, platform_id, file_line), where
file_line counts the header as line 1. Rows are processed ActBlue first, then
BetterUnite, each in file order. The first row of each gift is canonical; every later
copy is written out once, pointing at the canonical row.

Rules (applied in this order; a row flagged by rule 1 is not re-checked by rule 2):

1. same_platform_id - the same platform id appears on more than one line of the same
   export. The platforms issue one id per payment, so a repeated id is a repeated row
   (e.g. a later export pasted under an earlier one; the copies may differ in fields
   that change over time, such as payout_date). The first line is canonical.

2. cross_platform_email_date_amount - a row on one platform has the same normalised
   donor email (trimmed, lower-cased), the same local calendar date (the YYYY-MM-DD
   part of the timestamp, read in its own America/Chicago offset) and the same amount
   (in cents) as a row on the *other* platform. Timestamps are deliberately ignored:
   a manual entry is typed in hours after the card payment. Each donor normally gives
   through one platform, so a cross-platform match on all three is one gift recorded
   twice. Each canonical row absorbs at most one copy per other platform.

Deliberately NOT flagged:
- Two rows on the same platform with different ids, even with the same email, date and
  amount: each id is a separate payment the platform processed.
- Monthly recurring payments: they have different ids and different dates.
- Same email and date with a different amount: two different gifts.

Output columns: platform, platform_id, file_line, duplicate_of_platform,
duplicate_of_id, duplicate_of_line, rule. This is the input format for the starter
pack's tools/score_dedupe.py.
"""
import argparse
import csv
import os
import sys
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
EXPORTS_SUBDIR = Path("data") / "fundraising" / "track2" / "platform-exports"
OUT_COLUMNS = ["platform", "platform_id", "file_line", "duplicate_of_platform",
               "duplicate_of_id", "duplicate_of_line", "rule"]

# platform -> (file name, id column, timestamp column, email column, amount column)
PLATFORMS = {
    "actblue": ("actblue_charities_export.csv", "receipt_id", "date", "donor_email", "amount"),
    "betterunite": ("betterunite_export.csv", "transaction_id", "created_at", "email", "amount_usd"),
}

RULE_SAME_ID = "same_platform_id"
RULE_CROSS = "cross_platform_email_date_amount"


def default_pack_dir():
    env = os.environ.get("QWELL_PACK_DIR")
    if env:
        return Path(env)
    return REPO_ROOT.parent / "claudeimpactlabATX"


def norm_email(s):
    return (s or "").strip().lower()


def local_date(ts):
    """Calendar date of an ISO timestamp in its own offset ('2026-10-09T14:00:00-05:00' -> '2026-10-09')."""
    return (ts or "").strip()[:10]


def amount_cents(s):
    try:
        return int((Decimal((s or "").strip().replace("$", "").replace(",", "")) * 100).to_integral_value())
    except (InvalidOperation, ValueError):
        return None


def read_export(path, platform):
    """Return a list of normalised row dicts for one export file."""
    _, id_col, ts_col, email_col, amt_col = PLATFORMS[platform]
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for line_no, r in enumerate(csv.DictReader(f), start=2):
            rows.append({
                "platform": platform,
                "platform_id": (r.get(id_col) or "").strip(),
                "file_line": line_no,
                "email": norm_email(r.get(email_col)),
                "date": local_date(r.get(ts_col)),
                "cents": amount_cents(r.get(amt_col)),
                "raw": r,
            })
    return rows


def find_duplicates(rows):
    """Given rows from all platforms (in processing order), return a list of output dicts."""
    out = []
    flagged = set()

    # Rule 1: same platform id repeated within a platform.
    first_by_id = {}
    for r in rows:
        key = (r["platform"], r["platform_id"])
        if not r["platform_id"]:
            continue
        if key in first_by_id:
            out.append(_dup(r, first_by_id[key], RULE_SAME_ID))
            flagged.add(id(r))
        else:
            first_by_id[key] = r

    # Rule 2: cross-platform email + calendar date + amount.
    # canonical rows per key, with which other platforms they've already absorbed
    canon = defaultdict(list)  # key -> list of [row, set(absorbed platforms)]
    for r in rows:
        if id(r) in flagged or not r["email"] or not r["date"] or r["cents"] is None:
            continue
        key = (r["email"], r["date"], r["cents"])
        match = None
        for entry in canon[key]:
            c, absorbed = entry
            if c["platform"] != r["platform"] and r["platform"] not in absorbed:
                match = entry
                break
        if match:
            match[1].add(r["platform"])
            out.append(_dup(r, match[0], RULE_CROSS))
            flagged.add(id(r))
        else:
            canon[key].append([r, set()])
    out.sort(key=lambda d: (list(PLATFORMS).index(d["platform"]), d["file_line"]))
    return out


def _dup(row, canonical, rule):
    return {
        "platform": row["platform"],
        "platform_id": row["platform_id"],
        "file_line": row["file_line"],
        "duplicate_of_platform": canonical["platform"],
        "duplicate_of_id": canonical["platform_id"],
        "duplicate_of_line": canonical["file_line"],
        "rule": rule,
    }


def load_pack(pack_dir):
    """Return (rows, counts) for every platform export in the pack."""
    exports = Path(pack_dir) / EXPORTS_SUBDIR
    rows, counts = [], {}
    for platform, (fname, *_rest) in PLATFORMS.items():
        prow = read_export(exports / fname, platform)
        counts[platform] = len(prow)
        rows.extend(prow)
    return rows, counts


def write_csv(dups, out_path):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=OUT_COLUMNS)
        w.writeheader()
        w.writerows(dups)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pack", default=str(default_pack_dir()), help="starter pack directory")
    ap.add_argument("--out", default=str(REPO_ROOT / "exports" / "duplicates.csv"), help="output CSV")
    args = ap.parse_args(argv)

    rows, counts = load_pack(args.pack)
    dups = find_duplicates(rows)
    write_csv(dups, args.out)

    for platform, n in counts.items():
        print(f"read {n} rows from {platform}")
    by_rule = Counter(d["rule"] for d in dups)
    for rule in (RULE_SAME_ID, RULE_CROSS):
        print(f"{rule}: {by_rule.get(rule, 0)} duplicate(s)")
    for d in dups:
        print(f"  {d['platform']} {d['platform_id']} line {d['file_line']} -> "
              f"{d['duplicate_of_platform']} {d['duplicate_of_id']} line {d['duplicate_of_line']} ({d['rule']})")
    print(f"wrote {len(dups)} row(s) to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
