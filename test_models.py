import unittest
from shadow_score import shadow
from alert_policy import classify
class TestModels(unittest.TestCase):
    def test_missing(self):
        self.assertIsNone(shadow({})["score"])
    def test_weights(self):
        self.assertEqual(sum(shadow({})["weights"].values()),100)
    def test_no_alert(self):
        self.assertEqual(classify({"analytics":{"alerts":[]},"diagnostics":{"signals":[]},"coverage":1})["level"],"no_observed_trigger")
    def test_priority(self):
        self.assertEqual(classify({"analytics":{"alerts":[]},"diagnostics":{"signals":["sofr_effr_bp","vix_term_spread"]},"coverage":1})["level"],"priority_review")
if __name__=="__main__": unittest.main()
