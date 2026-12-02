"""Hafta jaanch ke niyam - sirf banavti data (asli data badhne se test nahi tootna chahiye)."""
import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import hafta_jaanch as h  # noqa: E402

D0 = dt.date(2025, 1, 1)
NUMS = set(range(30))


def make(days, hits_per_day):
    """har din 4 result, jisme hits_per_day(i) tokri ke andar."""
    return [(D0 + dt.timedelta(days=i), NUMS, [1] * hits_per_day(i) + [99] * (4 - hits_per_day(i))) for i in range(days)]


class HaftaTests(unittest.TestCase):
    def test_random_jaisa_aur_koi_alarm_nahi(self):
        items = make(500, lambda i: 1 if i % 5 else 2)                 # ausat 1.2 = 30 jodi ki umeed
        r = h.check(items, items[-1][0])
        self.assertEqual((r["haal"], r["alarm"]), ("random jaisa", []))
        self.assertAlmostEqual(r["haal_guna"], 1.0, delta=0.03)

    def test_achanak_girawat_par_alarm(self):
        items = make(500, lambda i: 0 if i >= 500 - h.NAYE_DIN else (1 if i % 5 else 2))
        r = h.check(items, items[-1][0])
        self.assertTrue(any("neeche" in w for w in r["alarm"]), r["alarm"])
        self.assertEqual(r["abhi"], -h.NAYE_DIN)

    def test_lagatar_aage_aur_data_kam(self):
        self.assertEqual(h.haal(make(300, lambda i: 2), D0 + dt.timedelta(days=299)), "AAGE")
        self.assertEqual(h.haal(make(30, lambda i: 2), D0 + dt.timedelta(days=29)), "data kam")

    def test_ladi(self):
        self.assertEqual(h.ladi([True, True, False, True, False, False, False]), (2, 3, -3))

    def test_computed_me_usi_din_ka_result_nahi(self):
        rows = [(D0 + dt.timedelta(days=i), [i % 100, 50, 60, 70], "t") for i in range(60)]
        rows[-1] = (rows[-1][0], [98, 98, 98, 98], "t")
        for name, items in h.computed(rows, D0).items():
            self.assertNotIn(98, items[-1][1], name)

    def test_late_pocket_din_ginti_me_nahi(self):
        rows = [(D0, [1, 2, 3, 4], "t")]
        out = h.locked(rows, {}, {"days": {D0.isoformat(): {"late": True, "lists": {"dost": [1]}}}})
        self.assertEqual(out, {})


class LockedTests(unittest.TestCase):
    """2 Dec 2026: locked() GitHub par crash karta tha (naam takraya); ab banavti window_log + pockets.json se chalta hai."""

    def test_locked_uses_window_log_and_pockets_and_skips_late(self):
        from lab import window as w
        rows = [(w.START + dt.timedelta(days=i), [1, 2, 3, 4], "t") for i in range(4)]
        d = [r[0].isoformat() for r in rows]
        wl = {"days": {d[0]: {"top30": [{"n": 1}, {"n": 50}]}, d[1]: {"top30": [{"n": 2}], "late": True},
                       (w.START - dt.timedelta(days=1)).isoformat(): {"top30": [{"n": 9}]}}}
        ps = {"days": {d[2]: {"lists": {"top30": [3, 60], "haal30": [4]}}, d[3]: {"late": True, "lists": {"top30": [4]}}}}
        out = h.locked(rows, wl, ps)
        self.assertEqual([x[0].isoformat() for x in out["lock: 30 jodi"]], [d[0], d[2]])      # late aur purani tarikh nahi
        self.assertEqual([x[0].isoformat() for x in out["lock: haal30"]], [d[2]])


if __name__ == "__main__":
    unittest.main()
