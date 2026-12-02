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

    def test_outlier_is_flagged_not_fitted_and_good_same_day_effort_survives(self):
        as_of = date(2026, 2, 1)
        day = date(2026, 1, 30)
        good = Effort(day, day, 270, 'ordinary', 'good')
        spike = Effort(day, day, 500, 'ordinary', 'spike')
        base = predict(self.efforts, as_of)
        good_result = predict(self.efforts + [good], as_of)
        result = predict(self.efforts + [good, spike], as_of)
        self.assertGreater(good_result['forecast'], base['forecast'])
        self.assertEqual(result['forecast'], good_result['forecast'])
        self.assertEqual(result['recent_observed_best'], 500)
        self.assertTrue(result['observed_best_is_unverified'])
        self.assertEqual(result['ordinary_review_required'][0]['source'], 'spike')

    def test_many_easy_days_do_not_dilute_informative_work(self):
        as_of = date(2026, 2, 1)
        days = [as_of - timedelta(days=i) for i in range(2, 28)]
        extra = [Effort(d, d, 100, 'ordinary', f'easy-{d}') for d in days]
        self.assertEqual(predict(self.efforts + extra, as_of)['forecast'],
                         predict(self.efforts, as_of)['forecast'])

    def test_average_baseline_uses_earlier_anchors_only(self):
        checkpoints = backtest(self.efforts)['checkpoints']
        self.assertEqual(checkpoints[0]['recent_average'], 253)
        self.assertEqual(checkpoints[1]['recent_average'], 260)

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
