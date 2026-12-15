import csv
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import export_duplicates as ed  # noqa: E402

AB_HEADER = ["receipt_id", "date", "amount", "recurring", "recurrence_number", "donor_first_name",
             "donor_last_name", "donor_email", "donor_zip", "designation", "reference_code",
             "receipt_status", "payout_date"]
BU_HEADER = ["transaction_id", "created_at", "donor_name", "email", "amount_usd", "fund",
             "campaign_page", "recurring", "receipt_emailed"]


def ab(rid, ts, amt, email, recurring="one-time", n="", payout=""):
    return [rid, ts, amt, recurring, n, "F", "L", email, "78701", "General support", "", "sent", payout]


def bu(tid, ts, amt, email, page="main", recurring="No"):
    return [tid, ts, "F L", email, amt, "General Fund", page, recurring, "Yes"]


class ExportDuplicatesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pack = Path(self.tmp.name)
        (self.pack / ed.EXPORTS_SUBDIR).mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, fname, header, rows):
        with open(self.pack / ed.EXPORTS_SUBDIR / fname, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)

    def run_pack(self, ab_rows, bu_rows):
        self.write("actblue_charities_export.csv", AB_HEADER, ab_rows)
        self.write("betterunite_export.csv", BU_HEADER, bu_rows)
        rows, counts = ed.load_pack(self.pack)
        return ed.find_duplicates(rows), counts

    def test_same_receipt_twice_flags_later_copy_once(self):
        dups, counts = self.run_pack(
            [ab("AB1", "2026-12-01T09:00:00-06:00", "25.00", "a@x.org", "monthly", "2"),
             ab("AB2", "2026-12-02T09:00:00-06:00", "10.00", "b@x.org"),
             ab("AB1", "2026-12-01T09:00:00-06:00", "25.00", "a@x.org", "monthly", "2", payout="2026-12-15")],
            [])
        self.assertEqual(counts["actblue"], 3)
        self.assertEqual(len(dups), 1)
        d = dups[0]
        self.assertEqual((d["platform"], d["platform_id"], d["file_line"]), ("actblue", "AB1", 4))
        self.assertEqual((d["duplicate_of_id"], d["duplicate_of_line"]), ("AB1", 2))
        self.assertEqual(d["rule"], ed.RULE_SAME_ID)

    def test_cross_platform_email_date_amount_ignores_time(self):
        dups, _ = self.run_pack(
            [ab("AB9", "2026-10-09T10:15:00-05:00", "20.00", "Darnell@Example.net")],
            [bu("BU-1", "2026-10-09T13:20:00-05:00", "20", " darnell@example.net", page="manual-entry")])
        self.assertEqual(len(dups), 1)
        d = dups[0]
        self.assertEqual((d["platform"], d["platform_id"], d["file_line"]), ("betterunite", "BU-1", 2))
        self.assertEqual((d["duplicate_of_platform"], d["duplicate_of_id"]), ("actblue", "AB9"))
        self.assertEqual(d["rule"], ed.RULE_CROSS)

    def test_recurring_payments_not_flagged(self):
        dups, _ = self.run_pack(
            [ab("AB1", "2026-10-03T09:00:00-05:00", "25.00", "m@x.org", "monthly", "1"),
             ab("AB2", "2026-11-03T09:00:00-06:00", "25.00", "m@x.org", "monthly", "2"),
             ab("AB3", "2026-12-03T09:00:00-06:00", "25.00", "m@x.org", "monthly", "3")],
            [bu("BU-1", "2026-10-05T09:00:00-05:00", "25.00", "m@x.org", recurring="Yes")])
        self.assertEqual(dups, [])

    def test_different_amount_same_day_not_flagged(self):
        dups, _ = self.run_pack(
            [ab("AB1", "2026-10-09T09:00:00-05:00", "20.00", "d@x.org")],
            [bu("BU-1", "2026-10-09T12:00:00-05:00", "50.00", "d@x.org")])
        self.assertEqual(dups, [])

    def test_same_platform_different_ids_not_flagged(self):
        dups, _ = self.run_pack(
            [ab("AB1", "2026-10-09T09:00:00-05:00", "20.00", "d@x.org"),
             ab("AB2", "2026-10-09T18:00:00-05:00", "20.00", "d@x.org")],
            [])
        self.assertEqual(dups, [])

    def test_output_csv_columns(self):
        out = self.pack / "out" / "dups.csv"
        self.write("actblue_charities_export.csv", AB_HEADER,
                   [ab("AB1", "2026-12-01T09:00:00-06:00", "25.00", "a@x.org")] * 2)
        self.write("betterunite_export.csv", BU_HEADER, [])
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ed.main(["--pack", str(self.pack), "--out", str(out)]), 0)
        with open(out, encoding="utf-8", newline="") as f:
            r = list(csv.DictReader(f))
        self.assertEqual(list(r[0].keys()), ed.OUT_COLUMNS)
        self.assertEqual(r[0]["file_line"], "3")


if __name__ == "__main__":
    unittest.main()
