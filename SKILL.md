---
name: academic-logical-english
description: Write, audit, and repair English academic assertions, slide headlines, abstracts, and empirical paragraphs so every clause, connective (so, therefore, because, whereas, while, which shows, consistent with), and key-concept anchor satisfies strict propositional, causal, and econometric logic. Synthesizes 9 OSS writing/logic skills with Toulmin Claim-Data-Warrant, Williams & Colomb cohesion, Minto vertical/horizontal logic, and Cochrane/Shapiro empirical inference bounds.
---

# Academic Logical English (`academic-logical-english`)

**Truth of the logical relation comes before surface fluency.**  
Large language models routinely write smooth two-clause sentences whose individual facts are true while the **connective joining them (`so`, `therefore`, `because`, `as`, `which shows`, `which means`, `which explains`, `whereas`) is false, circular, or econometrically invalid**.

A slide or paragraph does **not** need to explain the entire paper at once, **but every unit must carry its own load-bearing keywords and key concepts (`2–4` anchors)** and connect them only with relations that the exhibit or research design actually warrants. When two facts belong on the same slide without a valid deductive or causal link between them, **write two crisp declarative sentences (`Sentence 1. Sentence 2.`) instead of inventing a connective**.

---

## 1. Open-Source Skills Synthesized (Why Each Alone Is Necessary but Insufficient)

| OSS Skill / Linter | License | Core Strength Adopted | Logical Blind Spot Closed Here |
| :--- | :---: | :--- | :--- |
| **`WenyuChiou/academic-writing-skills`** | MIT | Connective test (`structure-and-flow-review.md`): state both propositions and their relation in plain words; *"Never repair a gap by adding a connective."* | Designed for body paragraphs where missing premises can be inserted; 2-line slide headlines have no room for extra premises and need the **Two-Sentence Split Rule**. |
| **`hanlulong/econ-slides-skill`** | MIT | Economist headline truth test (`slide-rules.md`): *"If the evidence does not carry a causal verb, change the verb and keep the number."* | Checks the headline against the exhibit, but not **Clause 1 against Clause 2** (both clauses can be true while `"so"` between them is false). |
| **`hanlulong/econ-writing-skill`** | MIT | Synthesizes 50+ economist guides (Cochrane, McCloskey, Shapiro, Head, Goldin & Katz): concrete magnitudes, active verbs, zero throat-clearing. | Stylistic push for punchy active verbs can turn descriptive co-movement or an untested cost share into an unwarranted causal claim unless gated by a warrant check first. |
| **`tyroneross/pyramid-principle`** | Apache-2.0 | `pyramid-audit` rule: never invent a motive or cause to fill a gap; flag unsupported jumps from chronology to cause. | Lacks econometric design rules (e.g., endogenous sample truncation on `Y`, recursive ordering vs. lag forecast errors, precision vs. effect size). |
| **`millwright-labs/minto-pyramid-skill`** | MIT | Answer-first Minto Pyramid, SCQA, vertical logic (support answers the question raised) and horizontal logic (peers share one dimension). | Executive persuasion favors one sweeping verdict, which can accidentally suppress insignificant main estimates or mixed results in academic defenses. |
| **`K-Dense-AI/claude-scientific-writer`** | MIT | Strict claim-to-source provenance and IMRaD scope boundaries. | Paper-wide provenance confirms a fact exists *somewhere* in the manuscript, not that *this specific exhibit* shows it (preventing cross-slide variable leaks). |
| **`vale-cli/vale` + `proselint` + `write-good`** | MIT / BSD | Deterministic CI linting for weasel words, redundant pairs, and empty adverbs. | Surface pattern matching cannot distinguish valid exogenous `"because"` from endogenous `"so"` without a structured **Connective & Concept Warrant Ledger**. |
| **`econ-journal-writing`** | Local | Williams & Colomb (*Style*) Old-to-New cohesion, pre-2021 economist lexicon, zero dashes and zero participial `-ing` tails (`", showing..."`). | **Cohesion is not coherence**: two clauses can relay words smoothly while committing a *non sequitur* or circular restatement. |
| **Formal Argumentation Canon** *(Toulmin; standard textbook logic)* | Public domain concepts | Explicit `Premise (Data) -> Warrant -> Claim (with Qualifier)` reconstruction and checking for *non sequitur*, *post hoc*, and *petitio principii* (circularity). | Adapted specifically to empirical & econometric research designs (exogenous cutoffs, identification vs. estimation, tested vs. untested mechanisms). |

---

## 2. The 5-Step Pre-Connective Authoring Protocol

Never draft a multi-clause sentence first and hope the connective works. Work strictly in this order:

1. **Lock the Unit's Key Concepts (`2–4` Load-Bearing Anchors)**:
   - List the `2–4` keywords or concepts that a listener/reader **must** register on *this* specific slide or paragraph (e.g., on a motivating outcome chart: *consumption-tax adjustment*, *food CPI*, *slow pre-2021 rise vs. post-2022 rise*, *estimation sample boundary*). Do **not** drag in explanations that belong to the next slide.
2. **Write Atomic Declarative Facts First**:
   - Write one plain, standalone sentence for each top concept (`Fact A.` / `Fact B.`). Verify every number, unit, shock size, and statistical significance label against the exhibit.
3. **Classify the True Logical Relation & Name Its Warrant**:
   - Ask: what is the true relation between `Fact A` and `Fact B`? (`Cause`, `Deductive Result`, `Same-Dimension Contrast`, `Same-Unit Comparison`, `Definition`, `Parallel Addition`, or **`None / Separate Choices`**).
   - Name where the warrant lives: *(a) visible in this exhibit*, *(b) true by mathematical definition or author's exogenous research design*, or *(c) untested mechanism / evidence on another slide*.
4. **Choose Grammar to Match the Warrant (The Two-Sentence Default)**:
   - If the relation is **`None / Separate Choices`** (e.g., Slide 2 shows timing of food CPI while Slide 3 shows the subsidy cutoff; or Sentence 1 states Cholesky identification while Sentence 2 states Bayesian estimation), **keep two crisp declarative sentences (`Fact A. Fact B.`)**!
   - Join with a connective **only** when the connective's truth condition in Section 3 holds without unstated premises.
5. **Run the Deletion & Reversal Tests**:
   - **Deletion Test**: Delete the second clause (`which means...`, `which shows...`). If no concrete new concept or fact is lost, the clause was circular filler — replace it with a real key concept.
   - **Reversal / Hostile-Examiner Test**: Ask *"Could a referee read `A, so B` or `A because B` as claiming that we selected the sample on the outcome, proved an untested mechanism, or deduced orthogonality from lag length?"* If yes, split or re-qualify (`is consistent with`).

---

## 3. Connective Truth-Table Contract (8 Rules)

| Connective Group | Valid **ONLY** When | Classic AI / Student Fallacy (`FAIL`) | Mandatory Repair |
| :--- | :--- | :--- | :--- |
| **1. Deductive / Causal Result** (`so`, `therefore`, `thus`, `hence`) | Clause 1 alone (plus mathematical definition) entails Clause 2 with zero unstated empirical premises. | *"The food CPI rises faster from 2022, **so** the sample through 2021 examines pass-through before 2022."* (Implies endogenous sample selection on `Y`!) | State two factual sentences on Slide 2; state the true exogenous `"because the petroleum subsidy began in January 2022"` on Slide 3. |
| **2. Direct Cause** (`because`, `since`, `as`, `explains why`) | The cause is an **exogenous design rule**, institutional statute, mathematical identity, or **directly tested** estimate on this slide. | *"Consumer food rises by 0.012 percent **because** direct energy is 1.8 percent."* (Price stickiness also matters, and neither mechanism is estimated in that table.) | Reserve `"because"` for design/algebra (`"orthogonal to Brent because Brent is ordered first"`). For untested mechanisms, use `"is consistent with"` or a descriptive modifier (`"consumer food, with little direct energy, rises..."`). |
| **3. Relative Comment** (`which means`, `which shows`, `which explains`, `which reflects`, `which measures`) | `"Which"` has one unambiguous antecedent and introduces a **genuinely new** implication rather than restating Clause 1 in synonyms. | *"Gasoline growth is weighted by the 1.93% expenditure share, **which measures** its weight in spending."* / *"SD is 0.65%, **which explains** smaller monthly moves."* | Fails the Deletion Test (100% circular). Replace Clause 2 with a distinct key concept (`"The VAR uses monthly growth in Brent, constant-tax gasoline, and food CPI. Gasoline growth is weighted by its expenditure share (mean 1.93 percent)."`). |
| **4. Contrast** (`whereas`, `while`, `but`, `although`) | Both sides are compared along **the exact same dimension** (size vs. size, speed vs. speed, significance vs. significance). | *"Fruits have wide intervals, **whereas** beverages show small responses."* (Compares *precision* on the left with *point-estimate magnitude* on the right!) | Either compare on one shared dimension, or split into two clean sentences (`"After an oil price shock, fruits have wide intervals over 24 months. Cooked food, beverages, and alcoholic beverages show small responses."`). |
| **5. Comparative** (`more than`, `less than`, `compared with`, `wider than`) | Both compared items, the shock unit (`1%` vs `1 SD`), and the horizon are explicit and visible on the slide. | *"Imported food prices rise **much more** after an oil shock, whereas freight rises much less."* (`"much more"` dangles before its target, and compares twice.) | Make the comparison once with an explicit target (`"Imported food prices rise clearly after an oil price shock, whereas road freight and consumer food rise much less."`). |
| **6. Parallel Addition** (`and`, `also`, `;`) | Two peer facts belong to the same level of analysis and neither is smuggled in as proof of the other. | *"Ordering Brent first separates shocks, **and** Bayesian shrinkage estimates 37 parameters."* (Conflates structural identification with finite-sample estimation.) | Use two declarative sentences so identification and estimation stand cleanly as distinct methodological choices. |
| **7. Stacked Connectives** (`so ... because`, `therefore ... as`, `which ... when`) | **Almost never valid** in a 2-line headline or topic assertion: blurs what proves the verdict vs. what explains the mechanism. | *"Cheese shows the opposite, **so** H3 is not supported **because** domestic foods use imported inputs."* (Mixes empirical refutation with an untested mechanism.) | Keep **one** logical step per assertion (`"Imported beef rises more than domestic beef, but cheese shows the opposite. H3 on import dependence is therefore not supported."`) and explain the imported-feed mechanism in speech or table notes. |
| **8. Temporal Sequence** (`before`, `after`, `until`, `through`, `from`) | Descriptive plots use timing prepositions without smuggling causal verbs; causal verbs (`raises`, `moves`) appear only for identified shock responses. | Treating descriptive time-series co-movement or post-2022 timing as a structural shock estimate. | Use `"follows"`, `"stays within"`, `"occurs after"` on descriptive plots; use `"raises"`, `"response to"` on identified IRF/SVAR exhibits. |

---

## 4. Eight Machine Gates + Local RTX 5090 Neural Prose Critics (`scripts/audit_logical_english.py`)

Run `audit_logical_english.py` on any `.pptx` slide deck, `.md` text, or JSON assertion manifest (with optional `--ledger logic_ledger.json` and `--neural-critics`):

1. **`L1_STACKED_CAUSAL_CONNECTIVES`**: Rejects assertions stacking two causal/deductive/explanatory connectives (`so ... because`, `therefore ... because`, `which shows ... because`, `rise ... as ... unchanged`).
2. **`L2_ENDOGENOUS_DESIGN_FALLACY`**: Rejects assertions linking an outcome movement (`rises`, `falls`, `faster`, `slower`, `inflation`) via `so` / `therefore` / `thus` / `explains why` to a research design boundary (`sample`, `estimation sample`, `ordering`, `lags`).
3. **`L3_CIRCULAR_TAUTOLOGY`**: Tokenizes content stems on both sides of `which (means|shows|explains|measures|reflects|implies)` or `because / as` and rejects circular restatements (`weighted ... share -> measures ... weight`, `significant at 24 months -> support 24-month effects`, `volatility/SD -> explains smaller moves`, `rise -> as prices stay unchanged`).
4. **`L4_COMPARATIVE_AND_SENTENCE_FORM`**: Verifies clean sentence punctuation (either `Sentence 1. Sentence 2.` with proper initial capitals on both sentences, or `Clause 1,/; clause 2.`) and flags dangling comparatives (`more`/`less` without `than`/`compared` or cross-clause target).
5. **`L5_KEY_CONCEPT_AND_WARRANT_LEDGER`**: When `--ledger logic_ledger.json` is supplied, machine-verifies for every slide/unit that:
   - At least `2` declared `load_bearing_keywords` appear on the slide,
   - Zero `out_of_scope_terms` (variables belonging exclusively to another exhibit) leak into the assertion,
   - Every causal/result/contrastive connective (`so`, `therefore`, `because`, `whereas`, `while`, `but`, `consistent with`) matches the slide's verified `relation` and `warrant` record.
6. **`L6_SUBJECT_FIRST_SYNTAX`** *(calibrated on `4.47M` pre-2021 economics words + `aer-manuscript-craft` `Law 2 / D05 / BS2`)*:
   - **Zero pre-subject past-participial modifiers**: Never open with `"Adjusted for consumption tax increases, the food CPI..."` or `"Weighted by..., gasoline..."` (`0.000 / 1,000` sentence-opening rate in pre-2021 published economics; delays and obscures the subject). Put the concrete subject (`Japan's food CPI`, `The retail gasoline price`, `I`, `Brent`) at Word 1–2!
   - **Zero gerund-clause subjects**: Never open with `"Ordering Brent before retail gasoline separates..."` or `"Holding gasoline on its path measures..."`; write `"Brent enters the VAR before retail gasoline prices..."` or `"The counterfactual holds..."`.
   - **Zero mid-subject comma interruptions**: Never split a grammatical subject from its finite verb with commas (`"The total response, 0.0028 percent, is..."` or `"consumer food, with little direct energy, rises..."`).
   - **Entity-vs-Variable Parallelism**: Match ontological categories across cause and effect — write `"Gasoline prices can affect food prices..."` rather than `"Gasoline can affect food prices..."` (a price change moves a price index, not the physical commodity itself).
7. **`L7_NEURAL_PROSE_CRITICS` (`--neural-critics`)**: Directly bridges to the local RTX 5090 `econ-journal-writing` & `aer-manuscript-craft` neural models (`sentence_critic_v1 >= 0.85`, `first_pass_clarity_v2 >= 0.80`, `register_roberta_v1 >= 0.90`) when installed on the machine, guaranteeing published-journal English naturalness and first-pass comprehension!
8. **`L8_NO_VAGUE_SCORECARD`**: Bans vague hypothesis-scorecard hedging (`"partially support(ed)"`, `"partly supported"`, `"mixed support"`, `"mixed evidence"`). Preview and conclusion assertions must state **explicitly what is genuinely statistically significant across models, what is not statistically significant (or specification-dependent), and what the single core substantive message of the paper is**.
9. **`L9_MEASURED_PROSE_AND_BALANCE`**: Bans promotional novelty boasts (`"No prior study..."`, `"first study to..."`), bans telegraphic shorthand omissions (`"significant with inflation"` instead of `"in the model with inflation"`, `"when inflation enters"`, `"The food CPI is not significant"` omitting `"response"`, `"meals out"`, `"(0.055 main)"`, `"to 24"` omitting `"months"`), and audits any multi-sentence body paragraph (`>= 35` words, e.g., an upfront `Slide 2` Abstract overview) **both sentence-by-sentence and as a whole paragraph** using `L1–L9` + all three RTX 5090 neural models (`sentence_critic_v1`, `first_pass_clarity_v2`, `register_roberta_v1`), enforcing consistent sentence lengths (`16–30` words, `min / mean >= 0.72`, `range <= 11`), zero clumsy within-sentence proper-noun self-echo (`"Because Japan..., ... in Japan."`), zero inline year citations, and zero parenthetical stat/significance smuggling (`"(not significant)"`, `"(0.08 to 0.31 percent)"`).
10. **`L10_OUTCOME_FIRST_ORDERING`**: When the ledger declares `primary_outcome_terms` (e.g., `food prices`, `food CPI`, retail food categories), `secondary_mechanism_terms` (e.g., `farm input`, `import prices`), and `abstract_slide_id` (`S2`), forbids abrupt secondary/upstream mechanism variables on the upfront Abstract slide (`S2`) and requires the primary outcome to appear **before** any secondary upstream variable across comparative and summary assertions (`H1 -> H2 -> H3`).
11. **`L11_CLAIM_FINDINGS_FIRST` (Default Against Excessive Modesty on Findings vs. Preserving Methodological-Gap Motivation)**:
    - **Claim Legitimate Empirical Findings First**: Presenters (especially modest students/authors) and LLMs often lead results, conclusions, or Q&A answers with self-deprecating framing (*"The response is small and not significant in our main model, becoming significant only when..."*, *"Consumer prices rise by only 0.01%"*, *"Pass-through is modest/limited"*). Never disparage your own findings with `"small"`, `"modest"`, or `"only"`, and never open a result or conclusion summary with `"is not significant"` when positive/significant findings exist. **State the statistically significant or substantively meaningful discovery FIRST** (e.g., `"The food CPI rises significantly through gasoline in the model with inflation. However, the 90 percent intervals include zero in the model without inflation."`; or when a naive hypothesis is rejected, state the positive structural insight uncovered), and let the audience judge magnitude.
    - **Crucial Boundary — Preserve Crisp Methodological-Limitation Motivation (`"Why Method X Alone Is Not Enough"`)**: Never confuse *excessive modesty about results* with *explaining what a standard baseline method cannot do on its own* (e.g., *"Why is a standard SVAR alone not enough? Because oil and gasoline move together, a standard SVAR gives only their combined total effect"*, `「ただ、通常のSVARだけでは経路を分けることができません」`). Explicitly stating the baseline method's boundary is essential situational problem-setting that justifies why your counterfactual or identification step exists!

### CLI Usage

```bash
# Audit a PowerPoint deck + its Slide Logic & Key-Concept Warrant Ledger
uv run python3 scripts/audit_logical_english.py deck.pptx --ledger logic_ledger.json --json logic_audit.json

# Run self-tests
python3 -m unittest discover -s tests -v
```
