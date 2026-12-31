# academic-logical-english

[![License: MIT](https://img.shields.io/badge/License-MIT-black.svg)](./LICENSE)

**Truth of the logical relation comes before surface fluency.**  
An MIT-licensed Agent Skill (`SKILL.md`) and deterministic 5-gate Python auditor (`scripts/audit_logical_english.py`) that eliminates **pseudo-logical AI connectives** (false `"so"`, endogenous sample-cutoff fallacies, circular `", which measures/shows..."` tails, stacked `"so ... because"` chains, cross-dimension `"whereas"` mismatches, and missing slide/paragraph key concepts) in English academic papers and research presentations.

---

## Why This Skill Exists

LLMs often generate fluent two-clause sentences whose individual facts are true while the **connective joining them is false**:

- **Broken (`FAIL — L2_ENDOGENOUS_DESIGN_FALLACY`)**:
  > *"The food CPI rises only slowly until 2021 and much faster from 2022, **so** the sample through 2021 examines pass-through before the 2022 price rise."*  
  *(False `"so"`: ending an estimation sample because the outcome variable `Y` rose would be endogenous sample truncation! The sample actually ends in December 2021 because an exogenous government petroleum subsidy started in January 2022.)*
- **Repaired (`PASS — Two Crisp Declarative Sentences + Per-Slide Key-Concept Anchors`)**:
  - **Slide 2 (Outcome fact)**: *"Adjusted for consumption tax increases, the food CPI rises slowly to 2021. The much faster rise from 2022 occurs after the estimation sample."*
  - **Slide 3 (Exogenous cutoff)**: *"Constant-tax retail gasoline follows Brent in yen closely through 2021. The sample ends there because the petroleum subsidy began in January 2022."*

---

## Open-Source Skills & Frameworks Synthesized

Synthesizes the strongest ideas of 9 open-source tools and classical argumentation canons into a unified machine-checked workflow:
1. `WenyuChiou/academic-writing-skills` (MIT) — Connective plain-words test (*"Never repair a gap by adding a connective"*).
2. `hanlulong/econ-slides-skill` (MIT) — Exhibit-bounded verb strength (*"If the evidence does not carry a causal verb, change the verb and keep the number"*).
3. `hanlulong/econ-writing-skill` (MIT) — Economist clarity rules (Cochrane, McCloskey, Shapiro, Head, Goldin & Katz).
4. `tyroneross/pyramid-principle` (Apache-2.0) — Zero invented causes; chronology-to-cause jump detection.
5. `millwright-labs/minto-pyramid-skill` (MIT) — Answer-first vertical & horizontal logic.
6. `K-Dense-AI/claude-scientific-writer` (MIT) — Claim provenance and IMRaD scope boundaries.
7. `vale-cli/vale` + `amperser/proselint` + `write-good` (MIT / BSD) — Deterministic prose linting.
8. Williams & Colomb (*Style: Lessons in Clarity and Grace*) — Old-to-New cohesion without fake conjunction glue.
9. Toulmin (*Claim–Data–Warrant–Qualifier*) — Explicit warrant verification and econometric fallacy checks.

---

## Quickstart

```bash
# Audit a PowerPoint deck's top explanations + per-slide key-concept & warrant ledger
python3 scripts/audit_logical_english.py deck.pptx --main-slides 13 --ledger logic_ledger.json

# Run unit tests
python3 -m unittest discover -s tests -v
```

## License

[MIT License](./LICENSE) (see [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md) for conceptual acknowledgments).
