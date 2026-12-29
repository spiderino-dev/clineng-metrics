import contextlib
import io
import unittest
from datetime import date
from pathlib import Path

from clineng_metrics import compute, device_metrics
from clineng_metrics.__main__ import main

START, END = date(2026, 1, 1), date(2026, 1, 11)  # 240 hours
EQ = {"id": "a", "name": "Pump", "install_date": "", "status": "working"}


def work(day, kind, hours, eq="a"):
    return {"equipment_id": eq, "date": f"2026-01-{day:02}", "type": kind, "downtime_hours": hours}


class MetricsTest(unittest.TestCase):
    def test_known_values(self):
        m = device_metrics(EQ, [work(2, "corrective", "10"), work(5, "corrective", "30"), work(6, "preventive", "8")], START, END)
        self.assertEqual((m.failures, m.downtime_hours), (2, 48))
        self.assertAlmostEqual(m.mttr_hours, 20)
        self.assertAlmostEqual(m.mtbf_hours, 100)
        self.assertAlmostEqual(m.availability, 0.8)

    def test_no_failures(self):
        m = device_metrics(EQ, [], START, END)
        self.assertIsNone(m.mtbf_hours)
        self.assertIsNone(m.mttr_hours)
        self.assertEqual(m.availability, 1)

    def test_missing_downtime_is_not_zero(self):
        m = device_metrics(EQ, [work(2, "corrective", "")], START, END)
        self.assertEqual((m.failures, m.missing_downtime), (1, 1))
        self.assertIsNone(m.mttr_hours)
        self.assertIsNone(m.availability)

    def test_period_and_other_devices(self):
        m = device_metrics(EQ, [work(1, "corrective", "1"), work(11, "corrective", "1"), work(3, "corrective", "1", "b")], START, END)
        self.assertEqual(m.failures, 1)

    def test_install_date(self):
        self.assertEqual(device_metrics({**EQ, "install_date": "2026-01-06"}, [], START, END).observed_hours, 120)
        self.assertIsNone(device_metrics({**EQ, "install_date": "2026-01-11"}, [], START, END))

    def test_invalid_input(self):
        for hours in ("-1", "nan", "inf", "241", "x"):
            with self.subTest(hours), self.assertRaises(ValueError):
                device_metrics(EQ, [work(2, "corrective", hours)], START, END)
        with self.assertRaises(ValueError):
            device_metrics(EQ, [], END, START)

    def test_retired_is_skipped(self):
        self.assertEqual(compute([{**EQ, "status": "retired"}], [], START, END), [])

    def test_command_line(self):
        ex = Path(__file__).parent.parent / "examples"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main([str(ex / "equipment.csv"), str(ex / "worklog.csv"), "--start", "2026-01-01", "--end", "2027-01-01"])
        self.assertEqual(code, 0)
        self.assertIn("ex1,Oxygen concentrator,2,50.00,4356.00,24.00,99.43,0", out.getvalue())


if __name__ == "__main__":
    unittest.main()
