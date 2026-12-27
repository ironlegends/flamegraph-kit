"""Keep prompts blind and scores reproducible without any model calls."""

import runpy
import unittest
from pathlib import Path

EVAL = runpy.run_path(str(Path(__file__).resolve().parents[1] / "evals/evaluate.py"))


class EvaluationTests(unittest.TestCase):
    def test_comparable_prompts(self):
        baseline = EVAL["prompt"](False)
        guided = EVAL["prompt"](True)
        self.assertNotIn("## Define the experiment", baseline)
        self.assertIn("## Define the experiment", guided)
        self.assertEqual(baseline.rsplit("\n1.", 1)[1], guided.rsplit("\n1.", 1)[1])

    def test_wrong_or_incomplete_responses(self):
        expected = list("CABCABCA")
        score = EVAL["score"]
        self.assertEqual(sum(score(expected).values()), 8)
        expected[0] = "B"
        self.assertEqual(sum(score(expected).values()), 7)
        with self.assertRaises(ValueError):
            score(expected[1:])
