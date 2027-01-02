import unittest

from scripts.audit_logical_english import audit_assertion_unit, audit_outcome_first_ordering, audit_prose_paragraph


class TestAcademicLogicalEnglishAuditor(unittest.TestCase):
    def test_false_so_endogenous_sample_selection_on_slide2_fails(self):
        errs, _ = audit_assertion_unit(
            "S2",
            [
                "The food CPI rises only slowly until 2021 and much faster from 2022,",
                "so the sample through 2021 examines pass-through before the 2022 price rise.",
            ],
        )
        gates = {e["gate"] for e in errs}
        self.assertIn("L2_ENDOGENOUS_DESIGN_FALLACY", gates)

    def test_circular_which_measures_and_stacked_so_because_fail(self):
        errs6, _ = audit_assertion_unit(
            "S6",
            [
                "Gasoline price growth is weighted by the 1.93 percent household expenditure share,",
                "which measures the direct weight of gasoline changes in household spending.",
            ],
        )
        self.assertIn("L3_CIRCULAR_TAUTOLOGY", {e["gate"] for e in errs6})

        errs10, _ = audit_assertion_unit(
            "S10",
            [
                "A gasoline shock significantly raises fish and seafood, meats, and oils,",
                "while meals outside the home rise by 0.004 percent as prices stay unchanged.",
            ],
        )
        self.assertIn("L1_STACKED_CAUSAL_CONNECTIVES", {e["gate"] for e in errs10})

        errs12, _ = audit_assertion_unit(
            "S12",
            [
                "Imported beef rises more than domestic beef, while cheese shows the opposite,",
                "so H3 is not supported because domestic foods also use imported inputs.",
            ],
        )
        self.assertIn("L1_STACKED_CAUSAL_CONNECTIVES", {e["gate"] for e in errs12})

        errs_b3, _ = audit_assertion_unit(
            "B3",
            [
                "Structural shocks are unexpected monthly forecast errors rather than policy changes,",
                "so the gasoline shock measures retail changes orthogonal to current Brent in yen.",
            ],
        )
        self.assertIn("L2_ENDOGENOUS_DESIGN_FALLACY", {e["gate"] for e in errs_b3})

    def test_ledger_catches_missing_concepts_and_out_of_scope_leak(self):
        errs, _ = audit_assertion_unit(
            "B12",
            [
                "Monthly Brent and constant-tax gasoline growth rates fluctuate across the sample,",
                "and show no simple one-to-one monthly correlation with aggregate food CPI inflation.",
            ],
            ledger_entry={
                "load_bearing_keywords": ["monthly Brent growth", "constant-tax gasoline growth", "January 2022 subsidy"],
                "min_anchors": 3,
                "out_of_scope_terms": ["food CPI"],
            },
        )
        self.assertEqual(len([e for e in errs if e["gate"] == "L5_KEY_CONCEPT_WARRANT_LEDGER"]), 2)

    def test_pre_subject_adjusted_for_gerund_and_mid_subject_comma_fail_l6(self):
        errs_adj, _ = audit_assertion_unit(
            "S2",
            [
                "Adjusted for consumption tax increases, the food CPI rises slowly to 2021.",
                "The much faster rise from 2022 occurs after the estimation sample.",
            ],
        )
        self.assertIn("L6_SUBJECT_FIRST_SYNTAX", {e["gate"] for e in errs_adj})

        errs_ger, _ = audit_assertion_unit(
            "S7",
            [
                "Ordering Brent before retail gasoline separates oil from gasoline shocks.",
                "Bayesian shrinkage lowers variance across 201 observations.",
            ],
        )
        self.assertIn("L6_SUBJECT_FIRST_SYNTAX", {e["gate"] for e in errs_ger})

        errs_mid, _ = audit_assertion_unit(
            "S9",
            [
                "The total food CPI response to Brent, 0.0028 percent, is not significant,",
                "but the gasoline part is positive and becomes significant with inflation.",
            ],
        )
        self.assertIn("L6_SUBJECT_FIRST_SYNTAX", {e["gate"] for e in errs_mid})

    def test_vague_partially_supported_scorecard_fails_l8(self):
        errs_s13, _ = audit_assertion_unit(
            "S13",
            [
                "These results partially support H1 and H2, whereas they do not support H3.",
                "Higher crude oil prices before 2022 appear more clearly in farm input prices.",
            ],
        )
        self.assertIn("L8_NO_VAGUE_SCORECARD", {e["gate"] for e in errs_s13})

        errs_clean_s13, _ = audit_assertion_unit(
            "S13",
            [
                "Higher crude oil prices before 2022 significantly raise farm input and import prices,",
                "whereas the food CPI response stays below 0.017 percent and is not significant.",
            ],
        )
        self.assertEqual(errs_clean_s13, [])

    def test_clean_two_sentence_and_warranted_because_pass(self):
        errs2, _ = audit_assertion_unit(
            "S2",
            [
                "Japan's food CPI rises only slowly from 2005 through 2021.",
                "The much faster rise in food prices from 2022 occurs after the estimation sample.",
            ],
            ledger_entry={
                "load_bearing_keywords": ["food CPI", "2021", "estimation sample"],
                "relation": "two_declarative_facts",
                "warrant": "Descriptive timing shown directly in Figure 2(a); sample reason deferred to Slide 3.",
            },
        )
        self.assertEqual(errs2, [])

        errs3, _ = audit_assertion_unit(
            "S3",
            [
                "Constant-tax retail gasoline follows Brent in yen closely through 2021.",
                "The sample ends there because the petroleum subsidy began in January 2022.",
            ],
            ledger_entry={
                "load_bearing_keywords": ["constant-tax retail gasoline", "Brent in yen", "petroleum subsidy", "January 2022"],
                "relation": "exogenous_design_cause",
                "warrant": "Author's exogenous sample boundary rule motivated by the January 2022 government petroleum subsidy.",
            },
        )
        self.assertEqual(errs3, [])

    def test_no_prior_boast_and_unbalanced_abstract_paragraph_fail_l9(self):
        errs_boast, _ = audit_assertion_unit(
            "S2",
            [
                "No prior study splits how oil shocks reach food prices through gasoline.",
                "In Japan, oil shocks significantly raise farm inputs, not the food CPI.",
            ],
        )
        self.assertIn("L9_MEASURED_PROSE_AND_BALANCE", {e["gate"] for e in errs_boast})

        p_errs, _, _ = audit_prose_paragraph(
            "S2_BODY",
            [
                "Earlier studies find limited oil effects on retail food prices, and no study splits",
                "how an oil price shock reaches food prices through retail gasoline prices.",
                "Because Japan imports over 99 percent of its crude oil, I test this channel in Japan.",
                "From 2005 to 2021, I estimate a structural VAR with Brent in yen and gasoline prices,",
                "and apply Sims and Zha (2006) because the VAR alone gives only the total oil effect.",
                "Farm input and import prices rise significantly (0.08 to 0.31 percent), as do retail",
                "fish, meats, and oils, whereas the food CPI rises by 0.003 percent (not significant).",
            ],
        )
        self.assertGreaterEqual(len([e for e in p_errs if e["gate"] == "L9_MEASURED_PROSE_AND_BALANCE"]), 3)

    def test_outcome_first_ordering_forbids_secondary_vars_in_abstract_and_before_primary(self):
        policy = {
            "abstract_slide_id": "S2",
            "primary_outcome_terms": ["food prices", "food cpi"],
            "secondary_mechanism_terms": ["farm input", "import prices"],
        }
        e_abs = audit_outcome_first_ordering(
            "S2_BODY",
            ["Farm input and import prices rise significantly, whereas the food CPI does not."],
            policy,
        )
        self.assertEqual(len(e_abs), 1)
        self.assertEqual(e_abs[0]["gate"], "L10_OUTCOME_FIRST_ORDERING")

        e_inv = audit_outcome_first_ordering(
            "S12",
            ["Farm input and import prices rise significantly, whereas the food CPI is not significant."],
            policy,
        )
        self.assertEqual(len(e_inv), 1)

        e_ok = audit_outcome_first_ordering(
            "S12",
            ["The food CPI response is not significant, whereas upstream farm input and import prices rise."],
            policy,
        )
        self.assertEqual(e_ok, [])

    def test_telegraphic_omissions_with_inflation_and_food_cpi_not_significant_fail_l9(self):
        for bad in [
            ["A counterfactual separates the retail gasoline channel from other channels.",
             "The food CPI rise is positive in all models and significant with inflation."],
            ["The food CPI is not significant; fish, meats, oils, and upstream inputs rise."],
            ["In the model, the response is 0.0217 percent when inflation enters."],
        ]:
            errs, _ = audit_assertion_unit("T_OMIT", bad)
            self.assertIn("L9_MEASURED_PROSE_AND_BALANCE", {e["gate"] for e in errs})

    def test_claim_findings_first_flags_defeatist_opening_and_allows_method_gap(self):
        for defeatist in [
            ["In the main model, the total food CPI rise of 0.0028 percent is not significant,",
             "whereas the gasoline price part is significant in the model with inflation."],
            ["The total food CPI response is small and not significant in our main model,",
             "becoming significant only when the model includes inflation."],
        ]:
            errs, _ = audit_assertion_unit("S7_MODEST", defeatist)
            self.assertIn("L11_CLAIM_FINDINGS_FIRST", {e["gate"] for e in errs})

        # Positive-first empirical claiming + transparent caveat passes
        errs_pos, _ = audit_assertion_unit(
            "S7_POS",
            [
                "The food CPI rises significantly through gasoline in the model with inflation.",
                "However, the 90 percent intervals include zero in the model without inflation.",
            ],
        )
        self.assertEqual(errs_pos, [])

        # Situational explanation of why a standard baseline method alone is not enough MUST pass
        errs_method, _ = audit_assertion_unit(
            "S6_METHOD",
            [
                "A standard VAR gives only the total effect when oil and gasoline move together.",
                "The counterfactual holds retail gasoline at zero to separate the two channels.",
            ],
        )
        self.assertEqual(errs_method, [])


if __name__ == "__main__":
    unittest.main()
