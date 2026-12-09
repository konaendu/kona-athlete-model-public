import unittest

from athlete_lab import make_fictional, prepare, render_unified


class TrainingChoicesTests(unittest.TestCase):
    def test_every_profile_has_distinct_coaching_routes_before_the_charts(self):
        cases=make_fictional()
        out=prepare(cases)
        self.assertEqual(len({a["coaching"]["limiter"] for a in out}),5)
        self.assertEqual(len({r["name"] for a in out for r in a["coaching"]["routes"]}),15)
        page=render_unified(cases,fiction=True)
        self.assertLess(page.index("Likely limiter:"),page.index("Change the stimulus:"))
        self.assertLess(page.index("Change the stimulus:"),page.index("Optional: hypothetical fitness"))
        self.assertIn("What else could explain it",page)
        self.assertIn("When to switch",page)

    def test_shift_workers_overcap_route_does_not_gain_power(self):
        a=prepare(make_fictional())[3]
        s=a["plans"][2]["seasons"][0]
        self.assertIn("Over allowed hard days",s["flags"])
        self.assertIsNone(s["state"]["ftp_w"])

    def test_import_without_coach_evidence_does_not_auto_infer_it(self):
        p=make_fictional()
        del p["athletes"][0]["coaching_review"]
        self.assertIn("No coach-entered limiter",render_unified(p))
        p["athletes"][1]["coaching_review"]["routes"].pop()
        with self.assertRaisesRegex(ValueError,"one coaching rationale"):
            prepare(p)
