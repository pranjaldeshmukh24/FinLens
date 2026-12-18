import unittest
from unittest.mock import patch
import models

class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.result={"status":"answer","text":"Demand grew by 5% in the period.","citations":[{"slot":"TCS-2024-25-FY-AR","page":10,"quote":"Demand grew by 5% in the period. The company discussed customer demand and growth."}]}
    def execute(self,claim):
        with patch.object(models,"configuration",return_value={"generator":"local-model"}),patch.object(models,"_complete",return_value=({"claims":[claim]},{"input":100,"output":30})):
            return models.run_model({"action":"synthesize","question":"What changed in demand?","result":self.result})
    def test_synthesis(self):
        out=self.execute({"source":1,"text":"During the period, demand grew by 5%.","quote":"Demand grew by 5% in the period."})
        self.assertEqual(out["text"],"During the period, demand grew by 5%. [1]")
        self.assertFalse(out["semanticVerified"])
    def test_reject_invalid(self):
        for update in [{"source":2},{"source":True},{"text":"Demand grew by 99%."},{"quote":"The company achieved amazing results."},{"text":"You should buy TCS shares."},{"text":"Demand grew by 5%. [2]"},{"text":"Completely unrelated medical discovery."}]:
            claim={"source":1,"text":"During the period, demand grew by 5%.","quote":"Demand grew by 5% in the period."}
            claim.update(update)
            with self.subTest(update=update),self.assertRaises(models.ModelError): self.execute(claim)
    def test_no_financial_generation(self):
        self.result["values"]=[{"value":5}]
        with patch.object(models,"configuration",return_value={"generator":"local-model"}),patch.object(models,"_complete") as call:
            with self.assertRaises(models.ModelError):models.run_model({"action":"synthesize","question":"What changed in demand?","result":self.result})
            call.assert_not_called()
if __name__=='__main__':unittest.main()
