"""Synthetic checks of image selection. No outcome data are used."""

import io
import unittest
from decimal import Decimal

from experiments.visibility import read_cases, select


def choose(lines, **kwargs):
    panel = read_cases(io.StringIO("case,day,water,clear_fraction\n" + lines))
    return select("A", panel["A"], **kwargs)


class SelectionTests(unittest.TestCase):
    def test_ties_and_inclusive_boundaries(self):
        row = choose("A,5,.9,1\nA,7,,.9\nA,9,,.92\nA,11,.2,.7\nA,14,,.80\n")
        self.assertEqual((row["first_clear"], row["midpoint"]), (14, 7))
        self.assertEqual(row["eligible_images"], 3)
        self.assertIn(row["random"], [7, 9, 14])

    def test_zero_water_and_one_candidate(self):
        row = choose("A,5,.9,1\nA,9,0,.8\n", horizon=0)
        self.assertEqual(
            [row[k] for k in ("random", "first_clear", "midpoint")], [9, 9, 9]
        )

    def test_largest_drop_earliest_tie(self):
        row = choose("A,1,.9,\nA,3,.8,\nA,6,.5,1\nA,7,.2,1\n")
        self.assertEqual((row["left"], row["right"]), (3, 6))

    def test_incomplete_match_abstains_for_every_policy(self):
        row = choose("A,2,.8,\nA,3,,1\nA,4,.2,\nA,8,,1\n")
        self.assertEqual(row["status"], "no_clear_at_or_after_right")
        self.assertTrue({"random", "first_clear", "midpoint"}.isdisjoint(row))

    def test_other_abstentions(self):
        for lines, reason in [
            ("A,1,0,1\nA,2,,1\n", "too_few_readings"),
            ("A,1,0,1\nA,2,0,1\n", "no_drop"),
            ("A,1,1,1\nA,2,.1,0\n", "no_clear_image"),
        ]:
            self.assertEqual(choose(lines)["status"], reason)

    def test_order_and_other_cases_do_not_change_choices(self):
        first = "A,1,1,\nA,3,,.81\n"
        last = "A,5,.1,1\nA,6,,1\n"
        for seed in range(10):
            self.assertEqual(
                choose(first + last, seed=seed),
                choose(last + "B,6,,1\n" + first, seed=seed),
            )

    def test_input_guardrails(self):
        for lines in [
            "",
            "A,1,NaN,1\n",
            "A,1,.9,inf\n",
            "A,2,.5,1\nA,2,,\n",
            "A,367,1,\n",
            "A,5,,1.01\n",
            "A,1,-.1,\n",
            "A,3,.3,1,HF\n",
        ]:
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                choose(lines)
        with self.assertRaises(ValueError):
            read_cases(io.StringIO("case,day,water,clear_fraction,label\nA,3,,1,HF\n"))
        for kwargs in [{"min_clear": Decimal(0)}, {"horizon": -1}]:
            with self.assertRaises(ValueError):
                choose("A,1,.5,1\n", **kwargs)
