import unittest
from orb import session, replay

BASE = [[100, 101, 99, 100], [100, 102, 100, 102],
        [102, 104, 101, 103], [103, 105, 102, 104]]


class OpeningRangeTests(unittest.TestCase):
    def test_signal_uses_completed_bar_then_next_open(self):
        result = session("day", BASE, 100, 0)
        self.assertEqual(result["fills"][0][1:4], [2, "Buy", 102])
        prefix = session("day", BASE[:2], 100, 0, complete=False)
        self.assertEqual(prefix["fills"], [])
        partial = session("day", BASE[:3], 100, 0, complete=False)
        self.assertEqual(partial["fills"][0], result["fills"][0])

    def test_no_breakout_has_no_trade(self):
        bars = [[100, 101, 99, 100]] * 4
        self.assertEqual(session("day", bars, 100, .002)["fills"], [])

    def test_high_wick_alone_does_not_signal(self):
        bars = [[100, 101, 99, 100], [100, 110, 100, 100],
                [100, 110, 100, 100], [100, 110, 100, 100]]
        self.assertEqual(session("day", bars, 100, 0)["fills"], [])

    def test_stop_sizing_fees_and_one_entry(self):
        bars = [*BASE[:2], [102, 103, 98, 100], [102, 104, 100, 103],
                [104, 106, 103, 105], [105, 106, 104, 105]]
        result = session("day", bars, 100, .002)
        self.assertEqual(len(result["fills"]), 2)
        self.assertEqual(result["fills"][1][3], 99)
        self.assertAlmostEqual(result["value"], 99.5)
        self.assertGreaterEqual(result["fills"][0][4], 0)

    def test_gap_stop_uses_opening_price(self):
        bars = [*BASE[:3], [95, 97, 94, 96], BASE[-1]]
        result = session("day", bars, 100, 0)
        self.assertEqual(result["fills"][1][3], 95)
        self.assertLess(result["value"], 99.5)

    def test_session_close_liquidates_and_charges_both_sides(self):
        result = session("day", BASE, 100, .002)
        units = .5 / (3 + .002 * (102 + 99))
        self.assertAlmostEqual(result["value"], 100 + units * (104 * .998 - 102 * 1.002))
        self.assertEqual(result["units"], 0)
        self.assertEqual(result["fills"][-1][6], "Session close")

    def test_open_gap_below_stop_skips_entry(self):
        bars = [*BASE[:2], [98, 100, 97, 100], [100, 101, 99, 100]]
        self.assertEqual(session("day", bars, 100, 0)["fills"], [])

    def test_cash_cap(self):
        bars = [[100, 100.001, 100, 100], [100, 100.002, 100, 100.002],
                [100.002, 100.004, 100.001, 100.003], [100.003, 100.004, 100.002, 100.003]]
        result = session("day", bars, 100, 0)
        self.assertGreaterEqual(result["fills"][0][4], -1e-12)

    def test_invalid_candles_fail(self):
        with self.assertRaises(ValueError):
            session("day", [[100, 99, 101, 100]], 100, 0)

    def test_replay_contract(self):
        result = replay(["day"], {"day": [0, BASE]}, .002)
        self.assertEqual(len(result["history"]), 1)
        self.assertEqual(result["rows"][0][3], 2)
        self.assertEqual(result["entries"]["Opening range breakout"], 1)


if __name__ == "__main__":
    unittest.main()
