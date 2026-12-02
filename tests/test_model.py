import copy
from datetime import date, timedelta
import json
import unittest
from pathlib import Path
from model import Effort, backtest, predict, read_case

RAW = json.loads((Path(__file__).parents[1] / 'examples/synthetic.json').read_text())
END = date(2026, 2, 10)

class ModelTest(unittest.TestCase):
    def setUp(self):
        self.efforts = read_case(RAW)

    def test_replay(self):
        score = backtest(self.efforts)
        self.assertEqual(score['scored_checkpoints'], 2)
        self.assertEqual(score['checkpoints'][0]['last_benchmark'], 256)

    def test_unknown_only_is_floor_not_forecast(self):
        result = predict([e for e in self.efforts if e.kind == 'ordinary'], END)
        self.assertIsNone(result['forecast'])
        self.assertEqual(result['recent_observed_best'], 180)

    def test_weak_efforts_not_treated_as_failed_tests(self):
        anchors = [e for e in self.efforts if e.kind == 'benchmark']
        day = END - timedelta(days=2)
        low = Effort(day, day, 90, 'ordinary', 'low')
        self.assertAlmostEqual(predict(anchors + [low], END)['forecast'], predict(anchors, END)['forecast'], places=3)

    def test_strong_ordinary_effort_informs_forecast(self):
        self.assertGreater(predict(self.efforts, END)['forecast'], predict(self.efforts, END, False)['forecast'])

    def test_same_day_future_and_late_import_do_not_leak(self):
        extra = [Effort(END, END, 500, 'benchmark', 'same-day'),
                 Effort(END + timedelta(days=1), END + timedelta(days=1), 700, 'benchmark', 'future'),
                 Effort(END - timedelta(days=1), END + timedelta(days=1), 800, 'benchmark', 'late')]
        self.assertEqual(predict(self.efforts, END), predict(self.efforts + extra, END))

    def test_input_guardrails(self):
        for change in ('duplicate', 'protocol', 'real'):
            r = copy.deepcopy(RAW)
            if change == 'duplicate':
                r['efforts'].append(r['efforts'][0])
            elif change == 'protocol':
                r['efforts'][0]['protocol_id'] = 'other-device'
            else:
                r['synthetic'] = False
            with self.subTest(change=change), self.assertRaises(ValueError):
                read_case(r)

if __name__ == '__main__':
    unittest.main()
