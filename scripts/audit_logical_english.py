#!/usr/bin/env python3
"""
audit_logical_english.py — Deterministic Propositional, Causal-Connective & Key-Concept
Auditor for Academic English Prose and Slide Assertions (.pptx, .md, .json).

Enforces 5 machine-verifiable gates derived from formal argumentation (Toulmin Claim-Data-Warrant),
econometric identification discipline (Cochrane; Shapiro), and synthesized MIT/Apache-2.0 OSS writing
skills (WenyuChiou/academic-writing-skills, hanlulong/econ-slides-skill, tyroneross/pyramid-principle,
millwright-labs/minto-pyramid-skill):

  L1_STACKED_CAUSAL_CONNECTIVES : Bans stacked causal/result connectives in one 1-2 line assertion
                                  (e.g., 'so ... because', 'therefore ... because', 'rise ... as ... unchanged').
  L2_ENDOGENOUS_DESIGN_FALLACY  : Bans attributing research design boundaries (estimation sample cutoff,
                                  lag count, variable ordering) to outcome movements ('rises ... so the sample ...').
  L3_CIRCULAR_TAUTOLOGY         : Detects circular relative/explanatory clauses ('weighted ... share, which
                                  measures ... weight', 'SD is 0.65, which explains smaller moves',
                                  'significant at 24 months and support 24-month effects').
  L4_COMPARATIVE_AND_FORM       : Verifies clean 1-or-2 sentence punctuation/capitalization and checks for
                                  dangling comparatives ('much more' without explicit comparison target).
  L5_KEY_CONCEPT_WARRANT_LEDGER : Against an optional JSON ledger, verifies >=2 load-bearing key concepts
                                  are anchored on each slide/unit, 0 out-of-scope exhibit variables leak,
                                  and every connective has an explicit documented relation & warrant.
  L6_SUBJECT_FIRST_SYNTAX       : Enforces published-journal subject-first sentence openings (0.000/1k pre-2021
                                  rate on 'Adjusted for..., [subject]' or gerund subjects 'Ordering/Holding/Excluding...';
                                  0 mid-subject pre-verb comma interruptions like 'The response, 0.0028%, is...').
  L7_NEURAL_PROSE_CRITICS       : Optional local GPU bridge (--neural-critics) to econ-journal-writing /
                                  aer-manuscript-craft neural models (sentence_critic_v1, first_pass_clarity_v2,
                                  register_roberta_v1) enforcing published-journal sentence naturalness & clarity.
  L8_NO_VAGUE_SCORECARD         : Bans vague hypothesis-scorecard hedging ('partially supported', 'partly support',
                                  'mixed support/evidence') so opening preview and conclusion assertions state
                                  explicitly what is statistically significant, what is not, and the core message.
  L9_MEASURED_PROSE_AND_BALANCE : Bans novelty boasts ('No prior study...', 'first study to...'), audits body
                                  prose paragraphs (>=35 words) sentence-by-sentence and paragraph-wide for
                                  consistent sentence lengths, zero inline citations or parenthetical stat
                                  smuggling, zero clumsy country/entity self-echo, and bridges to econ-journal-writing.
  L10_OUTCOME_FIRST_ORDERING    : Enforces primary-outcome-first variable ordering when ledger specifies
                                  primary_outcome_terms and secondary_mechanism_terms: forbids secondary/upstream
                                  mechanism terms (e.g. farm inputs, import prices) on the upfront Abstract slide
                                  and requires primary outcome terms (e.g. food prices, food CPI) to appear
                                  before secondary mechanism terms across assertions.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
EMU_PER_INCH = 914400.0

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "so", "for", "nor", "yet", "to", "of", "in", "on", "at",
    "by", "with", "without", "from", "into", "through", "over", "after", "before", "until", "within",
    "across", "between", "against", "under", "as", "is", "are", "was", "were", "be", "been", "being",
    "it", "its", "this", "that", "these", "those", "their", "they", "them", "which", "while", "whereas",
    "because", "since", "therefore", "thus", "hence", "also", "only", "both", "each", "all", "one", "two",
    "three", "more", "most", "much", "less", "little", "clear", "clearly", "mainly", "very", "than",
    "compared", "percent", "months", "month", "monthly",
}

STACKED_CONNECTIVE_PATTERNS = [
    (re.compile(r"\b(?:so|therefore|thus|hence)\b[^?!;]*?\b(?:because|since)\b", re.I),
     "Stacked result + cause connectives ('so/therefore ... because') conflate empirical verdict with mechanism; split into two sentences or keep one relation"),
    (re.compile(r"\b(?:because|since)\b[^?!;]*?\b(?:so|therefore|thus|hence)\b", re.I),
     "Stacked cause + result connectives ('because ... so/therefore') in one clause chain"),
    (re.compile(r"\bwhich\s+(?:shows?|means?|explains?|implies?|reflects?)\b[^?!;]*?\b(?:because|when\s+prices?\s+(?:stay|remain)\s+unchanged)\b", re.I),
     "Stacked relative inference + secondary cause/restatement ('which shows/reflects ... because/when...')"),
    (re.compile(r"\brises?\b[^?!;]*?\bas\s+prices?\s+(?:stay|remain)\s+unchanged\b", re.I),
     "Self-contradictory / circular clause ('rises ... as prices stay unchanged')"),
]

ENDOGENOUS_DESIGN_PATTERNS = [
    (re.compile(
        r"\b(?:cpi|prices?|inflation|food|output|wages?)\b.*?\b(?:rises?|falls?|increases?|decreases?|faster|slower|sharply)\b"
        r".*?,\s*(?:so|therefore|thus|hence)\s+.*?\b(?:sample|estimation\s+sample)\b",
        re.I,
    ),
     "Endogenous sample-selection fallacy: outcome movement ('rises/faster') linked via 'so/therefore' to sample choice"),
    (re.compile(
        r"\b(?:sample|estimation\s+sample)\s+(?:ends?|stops?|begins?)\b.*?\b(?:because|since|as)\b"
        r".*?\b(?:food\s+cpi|consumer\s+food|outcome)\s+(?:rises?|falls?|accelerates?|jumps?)\b",
        re.I,
    ),
     "Endogenous sample-cutoff fallacy: sample boundary attributed to outcome variable movement rather than exogenous policy/design"),
    (re.compile(
        r"\bforecast\s+errors?\b.*?,\s*(?:so|therefore|thus)\s+.*?\borthogonal\s+to\b",
        re.I,
    ),
     "Econometric non sequitur: forecast-error property (from lags) does not entail contemporaneous orthogonality (which comes from ordering/identification)"),
]

CIRCULAR_PATTERNS = [
    (re.compile(r"\bweighted\s+by\b.*?\bshare\b.*?,\s*which\s+measures\b.*?\bweight\b", re.I),
     "Circular definition: 'weighted by [share], which measures the weight...' repeats Clause 1 without adding a new concept"),
    (re.compile(r"\b(?:volatility|standard\s+deviation|sd)\b.*?,\s*which\s+explains\s+(?:smaller|larger|wider|narrower)\s+.*?\b(?:moves?|movements?|changes?|swings?)\b", re.I),
     "Circular explanation: lower/higher standard deviation IS smaller/larger movement, not its causal explanation"),
    (re.compile(r"\bsignificant(?:ly)?\s+at\s+(\d+\s+\w+)\b.*?\band\s+supports?\s+\1\s+effects?\b", re.I),
     "Tautological restatement: 'significant at X and supports X effects' states the same fact twice"),
    (re.compile(r"\bprice\s+stickiness\s+when\s+prices?\s+(?:stay|remain)\s+unchanged\b", re.I),
     "Redundant definition tail: 'price stickiness when prices stay unchanged'"),
]

SUBJECT_DELAY_PATTERNS = [
    (re.compile(r"^(?:Adjusted|Weighted|Measured|Scaled|Calculated|Normalized|Evaluated|Estimated|Computed)\s+(?:for|by|in|at|with|from)\b[^.?!]*,", re.I),
     "Pre-subject past-participial modifier ('Adjusted for..., [subject]') delays and obscures the grammatical subject (0.000/1k in pre-2021 economics); start directly with the subject"),
    (re.compile(r"^(?:Ordering|Holding|Excluding|Adding|Including|Removing|Using|Controlling|Comparing|Combining|Setting|Putting)\s+[A-Za-z]", re.I),
     "Gerund/participial clause opening ('Ordering/Holding/Excluding...') obscures who/what acts; start directly with a concrete noun or 'I / We / The VAR / The counterfactual'"),
    (re.compile(r"^(?:The|A|An)\s+[A-Za-z0-9\s'-]{3,45},\s*(?:\d+(?:\.\d+)?\s+percent|with\s+[a-z\s]{3,30})\s*,\s*(?:is|are|rises?|falls?|moves?|shows?)\b", re.I),
     "Mid-subject comma interruption splits the grammatical subject from its finite verb ('The response, 0.0028 percent, is...'); keep subject and verb adjacent"),
]

VAGUE_SCORECARD_PATTERNS = [
    (re.compile(r"\b(?:partially|partly|somewhat)\s+support(?:s|ed|ing)?\b", re.I),
     "Vague hypothesis-scorecard hedging ('partially/partly supported') hides what is genuinely statistically significant vs. not significant and obscures the core message; name the exact significant and insignificant findings directly"),
    (re.compile(r"\bmixed\s+(?:support|evidence)\b", re.I),
     "Vague scorecard hedging ('mixed support/evidence') obscures which concrete estimates are statistically significant vs. not significant; state the exact contrast directly"),
]

NOVELTY_BOAST_PATTERNS = [
    (re.compile(r"\b(?:no|zero)\s+(?:prior|previous|earlier|existing)\s+(?:study|studies|paper|papers|research|work|literature)\b", re.I),
     "Novelty boast ('No prior study...') is overly strong and promotional for measured economics prose; state concretely what this study examines or name the specific closest paper"),
    (re.compile(r"\bfirst\s+(?:study|paper|work|analysis)\s+to\b", re.I),
     "Novelty boast ('first study to...'); state the concrete identification or decomposition directly"),
]

TELEGRAPHIC_OMISSION_PATTERNS = [
    (re.compile(r"\bsignificant\s+(?:only\s+)?with(?:out)?\s+inflation\b", re.I),
     "Truncated model specification ('significant with(out) inflation'); write 'significant in the model with(out) inflation' or 'when the model includes inflation'"),
    (re.compile(r"\bwhen\s+inflation\s+enters\b", re.I),
     "Truncated shorthand ('when inflation enters') omits 'the model'; write 'in the model with inflation' or 'when the model includes inflation and expected inflation'"),
    (re.compile(r"\bthe\s+(?:aggregate\s+)?(?:food\s+)?(?:cpi|index|prices?)\s+(?:is|are)\s+(?:not\s+)?(?:statistically\s+)?significant\b", re.I),
     "Omitted 'response/rise/effect' ('The food CPI is [not] significant'); a price index itself is not significant, its response or rise is"),
    (re.compile(r"\bmeals\s+out\b(?!\s*side)", re.I),
     "Clipped phrase 'meals out'; write full 'meals outside the home' or 'eating out'"),
    (re.compile(r"\(\d+(?:\.\d+)?%?\s+main\)", re.I),
     "Telegraphic parenthetical '(0.055 main)'; write 'in the main model'"),
    (re.compile(r"\bat\s+\d+\s+months?\s+and\b[^.?!]{1,40}\bto\s+\d+\s*[,.;]", re.I),
     "Omitted unit 'months' ('at 12 months and ... to 24,'); write 'months' explicitly"),
]

CLAIM_FINDINGS_FIRST_PATTERNS = [
    (re.compile(r"\b(?:response|effect|rise|pass-through|impact)s?\s+(?:is|are)\s+small\s+and\s+not\s+(?:statistically\s+)?significant\b", re.I),
     "Self-deprecating result framing ('small and not significant'); claim positive/significant findings first and report non-significance in other specifications transparently without disparaging your own estimates"),
    (re.compile(r"\bbecoming\s+(?:statistically\s+)?significant\s+only\s+(?:when|in|if)\b", re.I),
     "Apologetic result framing ('becoming significant only when/in...'); lead positively with the specification where the finding is significant, then state the boundary in other models"),
    (re.compile(
        r"^(?:(?!\.\s)[^?!])*?\b(?:response|effect|rise|impact)\b(?:(?!\.\s)[^?!])*?\bis\s+not\s+(?:statistically\s+)?significant\b"
        r"(?:(?!\.\s)[^?!])*?,\s*(?:whereas|while|but)\b(?:(?!\.\s)[^?!])*?\b(?:is\s+(?:statistically\s+)?significant|rises?\s+significantly)\b",
        re.I,
    ),
     "Negative-first result opening leads with 'is not significant' before the positive finding; flip clause order so the statistically significant discovery leads and the non-significant boundary follows"),
]

CONNECTIVE_EXTRACT_RE = re.compile(
    r"\b(therefore|thus|hence|because|since|whereas|while|consistent\s+with|which\s+(?:means|shows|explains|implies|reflects|measures))\b"
    r"|(?<=,\s)(so|but)\b",
    re.I,
)


def _stem(word: str) -> str:
    w = word.lower()
    for suf in ("ingly", "edly", "ments", "ment", "tions", "tion", "ings", "ing", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def _content_stems(text: str) -> set[str]:
    toks = re.findall(r"[A-Za-z]{3,}", text.lower())
    return {_stem(t) for t in toks if t not in STOPWORDS}


def audit_assertion_unit(
    unit_id: str,
    lines: list[str],
    ledger_entry: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Audit a 1-to-3 line academic assertion unit (e.g. a slide's top explanation)."""
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    clean_lines = [ln.strip() for ln in lines if ln and ln.strip()]
    joined = " ".join(clean_lines)

    if not clean_lines:
        errors.append({"gate": "L4_COMPARATIVE_AND_FORM", "unit": unit_id, "msg": "Empty assertion unit"})
        return errors, warnings

    # L1: Stacked causal/result connectives
    for pat, msg in STACKED_CONNECTIVE_PATTERNS:
        if pat.search(joined):
            errors.append({"gate": "L1_STACKED_CAUSAL_CONNECTIVES", "unit": unit_id, "msg": f"{msg}: '{joined}'"})

    # L2: Endogenous design / econometric non-sequitur fallacies
    for pat, msg in ENDOGENOUS_DESIGN_PATTERNS:
        if pat.search(joined):
            errors.append({"gate": "L2_ENDOGENOUS_DESIGN_FALLACY", "unit": unit_id, "msg": f"{msg}: '{joined}'"})

    # L3: Circular tautologies (explicit patterns + generic 'which <verb>' novel-stem check)
    for pat, msg in CIRCULAR_PATTERNS:
        if pat.search(joined):
            errors.append({"gate": "L3_CIRCULAR_TAUTOLOGY", "unit": unit_id, "msg": f"{msg}: '{joined}'"})

    m_which = re.split(r",\s*which\s+(?:means|shows|explains|measures|reflects|implies)\b", joined, maxsplit=1, flags=re.I)
    if len(m_which) == 2:
        stems_a = _content_stems(m_which[0])
        stems_b = _content_stems(m_which[1])
        novel_b = stems_b - stems_a
        if len(novel_b) < 2:
            errors.append({
                "gate": "L3_CIRCULAR_TAUTOLOGY",
                "unit": unit_id,
                "msg": f"', which ...' tail adds fewer than 2 novel content concepts ({sorted(novel_b)}); use two sentences or add a genuine key concept: '{joined}'",
            })

    # L4: Clean 1-or-2 sentence boundary form & dangling comparative check
    if len(clean_lines) == 2:
        l1, l2 = clean_lines[0], clean_lines[1]
        if l1.endswith("."):
            if not re.match(r'^[A-Z0-9"]', l2):
                errors.append({
                    "gate": "L4_COMPARATIVE_AND_FORM",
                    "unit": unit_id,
                    "msg": f"Line 1 ends a sentence ('.'), so Line 2 must begin with a capital letter: '{l2}'",
                })
        elif l1.endswith(",") or l1.endswith(";"):
            first_word = re.findall(r"[A-Za-z0-9'.-]+", l2)
            if first_word and first_word[0][0].isupper() and not re.match(r"^(?:H[1-9]|B\d+|VAR|SVAR|BVAR|OLS|CPI|CGPI|SPPI|MAFF|Brent|Japan|January|April|December|October|Bayesian|Minnesota|Cholesky|Sims|Kilian|Diab)\b", first_word[0]):
                warnings.append({
                    "gate": "L4_COMPARATIVE_AND_FORM",
                    "unit": unit_id,
                    "msg": f"Line 1 ends with '{l1[-1]}' (continuing sentence), but Line 2 starts with capitalized '{first_word[0]}'",
                })
        if not (l2.endswith(".") or l2.endswith("?")):
            errors.append({
                "gate": "L4_COMPARATIVE_AND_FORM",
                "unit": unit_id,
                "msg": f"Final line must end with '.' or '?': '{l2}'",
            })

    if re.search(r"\brises?\s+much\s+more\s+after\b", joined, re.I) and not re.search(r"\bthan\b", joined.split(",")[0], re.I):
        warnings.append({
            "gate": "L4_COMPARATIVE_AND_FORM",
            "unit": unit_id,
            "msg": f"Comparative 'much more' appears without 'than [target]' in its clause: '{joined}'",
        })

    # L6: Subject-first syntax & zero pre-verb interruption check (check each sentence inside the unit)
    for sent in re.split(r"(?<=[.?!])\s+", joined.strip()):
        s_clean = sent.strip()
        if not s_clean:
            continue
        for pat, msg in SUBJECT_DELAY_PATTERNS:
            if pat.search(s_clean):
                errors.append({"gate": "L6_SUBJECT_FIRST_SYNTAX", "unit": unit_id, "msg": f"{msg}: '{s_clean}'"})

    # L8: Zero vague hypothesis-scorecard hedging ('partially supported', 'mixed support/evidence')
    for pat, msg in VAGUE_SCORECARD_PATTERNS:
        if pat.search(joined):
            errors.append({"gate": "L8_NO_VAGUE_SCORECARD", "unit": unit_id, "msg": f"{msg}: '{joined}'"})

    # L9: Zero promotional novelty boasts & zero telegraphic shorthand omissions
    for pat, msg in NOVELTY_BOAST_PATTERNS:
        if pat.search(joined):
            errors.append({"gate": "L9_MEASURED_PROSE_AND_BALANCE", "unit": unit_id, "msg": f"{msg}: '{joined}'"})
    for pat, msg in TELEGRAPHIC_OMISSION_PATTERNS:
        if pat.search(joined):
            errors.append({"gate": "L9_MEASURED_PROSE_AND_BALANCE", "unit": unit_id, "msg": f"{msg}: '{joined}'"})

    # L11: Claim legitimate empirical findings first (while preserving baseline-method gap motivation)
    for pat, msg in CLAIM_FINDINGS_FIRST_PATTERNS:
        if pat.search(joined):
            errors.append({"gate": "L11_CLAIM_FINDINGS_FIRST", "unit": unit_id, "msg": f"{msg}: '{joined}'"})

    # L5: Optional Key-Concept & Connective Warrant Ledger verification
    if ledger_entry is not None:
        anchors = ledger_entry.get("load_bearing_keywords") or []
        min_anchors = int(ledger_entry.get("min_anchors", min(2, len(anchors))))
        matched_anchors = []
        low_joined = joined.lower()
        unit_stems = _content_stems(joined)
        for anc in anchors:
            anc_low = anc.lower()
            anc_stems = _content_stems(anc_low)
            if anc_low in low_joined or (anc_stems and anc_stems.issubset(unit_stems)):
                matched_anchors.append(anc)
            elif any(tok in low_joined for tok in re.findall(r"[a-z0-9.]+", anc_low) if len(tok) >= 4 and tok not in STOPWORDS):
                matched_anchors.append(anc)
        if len(matched_anchors) < min_anchors:
            errors.append({
                "gate": "L5_KEY_CONCEPT_WARRANT_LEDGER",
                "unit": unit_id,
                "msg": f"Only {len(matched_anchors)}/{len(anchors)} load-bearing key concepts anchored (require >={min_anchors} of {anchors}): '{joined}'",
            })

        for forbidden in (ledger_entry.get("out_of_scope_terms") or []):
            if forbidden.lower() in low_joined:
                errors.append({
                    "gate": "L5_KEY_CONCEPT_WARRANT_LEDGER",
                    "unit": unit_id,
                    "msg": f"Out-of-exhibit-scope term '{forbidden}' mentioned on {unit_id} (belongs to another exhibit): '{joined}'",
                })

        found_conns = [m.group(0).lower() for m in CONNECTIVE_EXTRACT_RE.finditer(joined)]
        if found_conns:
            warrant = (ledger_entry.get("warrant") or "").strip()
            relation = (ledger_entry.get("relation") or "").strip()
            if not warrant or not relation:
                errors.append({
                    "gate": "L5_KEY_CONCEPT_WARRANT_LEDGER",
                    "unit": unit_id,
                    "msg": f"Connective(s) {found_conns} used without documented 'relation' and 'warrant' in logic ledger",
                })

    return errors, warnings


def extract_pptx_top_assertions(pptx_path: Path, main_slides: int | None = None) -> list[tuple[str, int, list[str]]]:
    """Extract top explanation lines (`y < 1.05 in`) from slides >= 2 of a .pptx deck."""
    units: list[tuple[str, int, list[str]]] = []
    with zipfile.ZipFile(pptx_path) as z:
        pres_xml = ET.fromstring(z.read("ppt/presentation.xml"))
        pres_rels = ET.fromstring(z.read("ppt/_rels/presentation.xml.rels"))
        rid_to_target = {rel.get("Id"): rel.get("Target") for rel in pres_rels}
        slide_files: list[str] = []
        sldIdLst = pres_xml.find("p:sldIdLst", NS)
        if sldIdLst is not None:
            for sldId in sldIdLst:
                rid = sldId.get(f"{{{NS['r']}}}id")
                tgt = rid_to_target.get(rid, "")
                if tgt:
                    slide_files.append(tgt if tgt.startswith("ppt/") else f"ppt/{tgt.lstrip('/')}")

        n_main = main_slides if main_slides is not None else len(slide_files)
        has_divider = False
        for idx, sf in enumerate(slide_files, start=1):
            if idx == 1:
                continue
            sxml = ET.fromstring(z.read(sf))
            spTree = sxml.find("p:cSld/p:spTree", NS)
            if main_slides is not None and idx == n_main + 1:
                all_txt = " ".join(
                    "".join((t.text or "") for t in p_el.findall(".//a:t", NS)).strip()
                    for p_el in sxml.findall(".//a:p", NS)
                ).strip()
                has_tbl_or_pic = (sxml.find(".//a:tbl", NS) is not None) or (sxml.find(".//p:pic", NS) is not None)
                if not has_tbl_or_pic and all_txt.lower().startswith("appendix"):
                    has_divider = True
                    continue
            b_offset = (n_main + 1) if has_divider else n_main
            uid = f"S{idx}" if idx <= n_main else f"B{idx - b_offset}"
            best_y = 99.0
            best_lines: list[str] = []
            for child in (list(spTree) if spTree is not None else []):
                if child.tag.split("}")[-1] != "sp":
                    continue
                xfrm = child.find(".//a:xfrm", NS)
                off = xfrm.find("a:off", NS) if xfrm is not None else None
                if off is None:
                    continue
                y = int(off.get("y", "0")) / EMU_PER_INCH
                paras = [
                    "".join((t.text or "") for t in p_el.findall(".//a:t", NS)).strip()
                    for p_el in child.findall(".//a:p", NS)
                ]
                paras = [p for p in paras if p]
                if paras and y < 1.05 and y < best_y:
                    best_y = y
                    best_lines = paras
            units.append((uid, idx, best_lines))
    return units


def audit_prose_paragraph(
    unit_id: str,
    lines: list[str],
    slide_idx: int | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Audit a multi-sentence body prose paragraph (e.g. Slide 2 1-paragraph Abstract overview)."""
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    clean_lines = [ln.strip() for ln in lines if ln and ln.strip()]
    para = " ".join(clean_lines)
    if not para:
        return errors, warnings, []

    sents = [s.strip() for s in re.split(r"(?<=[.?!])\s+", para) if s.strip()]
    neural_units: list[dict[str, Any]] = [{"unit": unit_id, "lines": [para]}]
    if slide_idx is not None:
        neural_units[0]["slide"] = slide_idx

    # Paragraph-level boast, citation, and parenthetical stat-smuggling checks
    for pat, msg in NOVELTY_BOAST_PATTERNS:
        if pat.search(para):
            errors.append({"gate": "L9_MEASURED_PROSE_AND_BALANCE", "unit": unit_id, "msg": f"{msg}: '{para[:90]}'"})

    if re.search(r"\([12]\d{3}[a-z]?\)", para):
        errors.append({
            "gate": "L9_MEASURED_PROSE_AND_BALANCE",
            "unit": unit_id,
            "msg": f"Inline author-year citation inside Abstract overview paragraph violates journal abstract norms; name the method ('a counterfactual') without year citations: '{para[:90]}'",
        })

    if re.search(r"\((?:not\s+(?:statistically\s+)?significant|n\.s\.|[^)]{0,32}\d+(?:\.\d+)?\s+percent[^)]{0,20})\)", para, re.I):
        errors.append({
            "gate": "L9_MEASURED_PROSE_AND_BALANCE",
            "unit": unit_id,
            "msg": f"Parenthetical stat/significance smuggling inside Abstract paragraph; integrate numbers and statistical significance smoothly into grammatical clauses: '{para[:90]}'",
        })

    # Per-sentence syntax, logic, and entity self-echo checks
    sent_lens: list[int] = []
    for si, s in enumerate(sents, start=1):
        suid = f"{unit_id}_S{si}"
        s_errs, s_warns = audit_assertion_unit(suid, [s], None)
        errors.extend(s_errs)
        warnings.extend(s_warns)
        sent_lens.append(len(s.split()))
        nu: dict[str, Any] = {"unit": suid, "lines": [s]}
        if slide_idx is not None:
            nu["slide"] = slide_idx
        neural_units.append(nu)

        if re.search(r"\b(?:Because|Since|As)\s+(Japan|the\s+United\s+States|[A-Z][a-z]{3,})\b[^.?!]{0,95}\bin\s+\1\b", s):
            errors.append({
                "gate": "L9_MEASURED_PROSE_AND_BALANCE",
                "unit": suid,
                "msg": f"Clumsy within-sentence proper-noun self-echo ('Because X ..., ... in X.'): '{s}'",
            })

    # Sentence-length balance check across paragraph sentences
    if len(sent_lens) >= 3:
        mean_w = sum(sent_lens) / len(sent_lens)
        min_w, max_w = min(sent_lens), max(sent_lens)
        if min_w < 16 or (mean_w > 0 and min_w / mean_w < 0.72) or (max_w - min_w > 11):
            errors.append({
                "gate": "L9_MEASURED_PROSE_AND_BALANCE",
                "unit": unit_id,
                "msg": f"Inconsistent sentence lengths across Abstract paragraph (word counts {sent_lens}, min={min_w}, max={max_w}, mean={mean_w:.1f}); keep every sentence balanced (16 to 30 words, min/mean >= 0.72, range <= 11)",
            })

    if slide_idx is not None:
        for e in errors:
            e.setdefault("slide", slide_idx)
        for w in warnings:
            w.setdefault("slide", slide_idx)

    return errors, warnings, neural_units


def extract_pptx_prose_paragraphs(pptx_path: Path, main_slides: int | None = None) -> list[tuple[str, int, list[str]]]:
    """Extract multi-sentence body prose paragraphs (`1.05 <= y < 6.70 in`, `>= 35` words, non-table) from a .pptx deck."""
    body_units: list[tuple[str, int, list[str]]] = []
    with zipfile.ZipFile(pptx_path) as z:
        pres_xml = ET.fromstring(z.read("ppt/presentation.xml"))
        pres_rels = ET.fromstring(z.read("ppt/_rels/presentation.xml.rels"))
        rid_to_target = {rel.get("Id"): rel.get("Target") for rel in pres_rels}
        slide_files: list[str] = []
        sldIdLst = pres_xml.find("p:sldIdLst", NS)
        if sldIdLst is not None:
            for sldId in sldIdLst:
                rid = sldId.get(f"{{{NS['r']}}}id")
                tgt = rid_to_target.get(rid, "")
                if tgt:
                    slide_files.append(tgt if tgt.startswith("ppt/") else f"ppt/{tgt.lstrip('/')}")

        n_main = main_slides if main_slides is not None else len(slide_files)
        has_divider = False
        for idx, sf in enumerate(slide_files, start=1):
            if idx == 1:
                continue
            sxml = ET.fromstring(z.read(sf))
            spTree = sxml.find("p:cSld/p:spTree", NS)
            if main_slides is not None and idx == n_main + 1:
                all_txt = " ".join(
                    "".join((t.text or "") for t in p_el.findall(".//a:t", NS)).strip()
                    for p_el in sxml.findall(".//a:p", NS)
                ).strip()
                has_tbl_or_pic = (sxml.find(".//a:tbl", NS) is not None) or (sxml.find(".//p:pic", NS) is not None)
                if not has_tbl_or_pic and all_txt.lower().startswith("appendix"):
                    has_divider = True
                    continue
            b_offset = (n_main + 1) if has_divider else n_main
            uid = f"S{idx}" if idx <= n_main else f"B{idx - b_offset}"
            for child in (list(spTree) if spTree is not None else []):
                if child.tag.split("}")[-1] != "sp" or child.find(".//a:tbl", NS) is not None:
                    continue
                xfrm = child.find(".//a:xfrm", NS)
                off = xfrm.find("a:off", NS) if xfrm is not None else None
                if off is None:
                    continue
                y = int(off.get("y", "0")) / EMU_PER_INCH
                if not (1.05 <= y < 6.70):
                    continue
                paras = [
                    "".join((t.text or "") for t in p_el.findall(".//a:t", NS)).strip()
                    for p_el in child.findall(".//a:p", NS)
                ]
                paras = [p for p in paras if p]
                if len(" ".join(paras).split()) >= 35:
                    body_units.append((f"{uid}_BODY", idx, paras))
    return body_units


def run_neural_prose_critics(
    checked_units: list[dict[str, Any]],
    toolkit_dir: Path | None = None,
    min_sentence_critic: float = 0.85,
    min_first_pass_clarity: float = 0.80,
    min_register_prob: float = 0.90,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run local econ-journal-writing / aer-manuscript-craft neural prose models when installed."""
    import os
    import subprocess

    tk = toolkit_dir or Path(os.environ.get("ECON_WRITING_TOOLKIT_DIR", Path.home() / ".local/share/econ-journal-writing"))
    py_exe = tk / "venv/bin/python"
    models_dir = tk / "models"
    if not (py_exe.exists() and (models_dir / "sentence_critic_v1").exists()):
        return [], {"available": False, "reason": f"Toolkit not installed at {tk}"}

    payload = json.dumps([{"unit": u["unit"], "slide": u.get("slide", 0), "text": " ".join(u["lines"])} for u in checked_units])
    helper_code = r"""
import json, re, sys
from pathlib import Path
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

tk = Path(sys.argv[1])
items = json.loads(sys.stdin.read())
texts = [x["text"] for x in items]
dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")

entity_re = re.compile(
    r"\b(?:Japan|Japanese|U\.S\.|US|United\s+States|American|Europe|European|Germany|German|China|Chinese|"
    r"January|February|March|April|May|June|July|August|September|October|November|December|yen|dollar|dollars|euro|euros|"
    r"Brent|Diab|Karaki|MAFF|CGPI|SPPI)\b", re.I
)
def mask(s):
    return re.sub(r"\s+", " ", re.sub(r"\d+(?:[.,]\d+)*", "0", entity_re.sub("ENTITY", s))).strip()

out = {}
for mname, do_mask, mlen in [
    ("sentence_critic_v1", True, 160),
    ("first_pass_clarity_v2", True, 256),
    ("register_roberta_v1", False, 256),
]:
    mp = tk / "models" / mname
    if not mp.exists():
        continue
    tok = AutoTokenizer.from_pretrained(str(mp))
    mdl = AutoModelForSequenceClassification.from_pretrained(str(mp)).to(dev).eval()
    inp = [mask(t) if do_mask else t for t in texts]
    with torch.no_grad():
        enc = tok(inp, truncation=True, max_length=mlen, padding=True, return_tensors="pt")
        logits = mdl(input_ids=enc["input_ids"].to(dev), attention_mask=enc["attention_mask"].to(dev)).logits
        out[mname] = [round(float(v), 4) for v in torch.softmax(logits, dim=-1)[:, 1].cpu().numpy().tolist()]
print(json.dumps(out))
"""
    proc = subprocess.run([str(py_exe), "-c", helper_code, str(tk)], input=payload, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        return [], {"available": False, "reason": proc.stderr[:250]}

    scores = json.loads(proc.stdout.strip().splitlines()[-1])
    n_errs: list[dict[str, Any]] = []
    sc_list = scores.get("sentence_critic_v1", [])
    fp_list = scores.get("first_pass_clarity_v2", [])
    rg_list = scores.get("register_roberta_v1", [])

    for i, u in enumerate(checked_units):
        uid = u["unit"]
        txt = " ".join(u["lines"])
        if i < len(sc_list) and sc_list[i] < min_sentence_critic:
            e = {"gate": "L7_NEURAL_PROSE_CRITICS", "unit": uid, "msg": f"sentence_critic_v1={sc_list[i]:.3f} < {min_sentence_critic:.2f}: '{txt}'"}
            if "slide" in u:
                e["slide"] = u["slide"]
            n_errs.append(e)
        if i < len(fp_list) and fp_list[i] < min_first_pass_clarity:
            e = {"gate": "L7_NEURAL_PROSE_CRITICS", "unit": uid, "msg": f"first_pass_clarity_v2={fp_list[i]:.3f} < {min_first_pass_clarity:.2f}: '{txt}'"}
            if "slide" in u:
                e["slide"] = u["slide"]
            n_errs.append(e)
        if i < len(rg_list) and rg_list[i] < min_register_prob:
            e = {"gate": "L7_NEURAL_PROSE_CRITICS", "unit": uid, "msg": f"register_roberta_v1={rg_list[i]:.3f} < {min_register_prob:.2f}: '{txt}'"}
            if "slide" in u:
                e["slide"] = u["slide"]
            n_errs.append(e)

    summary = {
        "available": True,
        "sentence_critic_mean": round(sum(sc_list) / len(sc_list), 4) if sc_list else None,
        "sentence_critic_min": min(sc_list) if sc_list else None,
        "first_pass_clarity_mean": round(sum(fp_list) / len(fp_list), 4) if fp_list else None,
        "first_pass_clarity_min": min(fp_list) if fp_list else None,
        "register_roberta_mean": round(sum(rg_list) / len(rg_list), 4) if rg_list else None,
        "register_roberta_min": min(rg_list) if rg_list else None,
    }
    return n_errs, summary


def audit_outcome_first_ordering(
    unit_id: str,
    lines: list[str],
    ledger_policy: dict[str, Any] | None,
    ledger_entry: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Enforce L10: keep upfront Abstract focused on primary outcome Y (zero abrupt upstream/secondary mechanism variables) and order Y before secondary mechanisms across slides."""
    if not ledger_policy:
        return []
    primary_terms = [t.lower() for t in (ledger_policy.get("primary_outcome_terms") or []) if t]
    secondary_terms = [t.lower() for t in (ledger_policy.get("secondary_mechanism_terms") or []) if t]
    abstract_id = str(ledger_policy.get("abstract_slide_id") or "")
    if not secondary_terms:
        return []

    low_text = " ".join(ln.strip() for ln in lines if ln and ln.strip()).lower()
    sec_hits: list[tuple[int, str]] = []
    for st in secondary_terms:
        m = re.search(r"\b" + re.escape(st) + r"\b", low_text)
        if m:
            sec_hits.append((m.start(), st))
    if not sec_hits:
        return []
    sec_hits.sort(key=lambda x: x[0])
    first_sec_pos, first_sec_term = sec_hits[0]

    errors: list[dict[str, Any]] = []
    base_uid = unit_id.split("_BODY")[0]
    if abstract_id and base_uid == abstract_id:
        errors.append({
            "gate": "L10_OUTCOME_FIRST_ORDERING",
            "unit": unit_id,
            "msg": f"Secondary/upstream variable '{first_sec_term}' appears on upfront Abstract slide {abstract_id}; keep the Abstract focused strictly on the primary outcome ({primary_terms[:3]}) before introducing supply-chain mechanisms",
        })
        return errors

    if ledger_entry and ledger_entry.get("allow_mechanism_first"):
        return []

    if primary_terms:
        pri_positions = [
            m.start()
            for pt in primary_terms
            for m in [re.search(r"\b" + re.escape(pt) + r"\b", low_text)]
            if m is not None
        ]
        if pri_positions and min(pri_positions) > first_sec_pos:
            errors.append({
                "gate": "L10_OUTCOME_FIRST_ORDERING",
                "unit": unit_id,
                "msg": f"Secondary/upstream variable '{first_sec_term}' appears before primary outcome ({primary_terms[:3]}) in '{low_text[:85]}'; state the primary outcome first",
            })
    return errors


def audit_target(
    target_path: Path,
    main_slides: int | None = None,
    ledger_path: Path | None = None,
    use_neural_critics: bool = False,
) -> dict[str, Any]:
    ledger_map: dict[str, dict[str, Any]] = {}
    ledger_policy: dict[str, Any] = {}
    if ledger_path and ledger_path.exists():
        raw_ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        if isinstance(raw_ledger, dict):
            ledger_policy = {
                "primary_outcome_terms": raw_ledger.get("primary_outcome_terms") or [],
                "secondary_mechanism_terms": raw_ledger.get("secondary_mechanism_terms") or [],
                "abstract_slide_id": raw_ledger.get("abstract_slide_id") or "",
            }
        entries = raw_ledger.get("slides") if isinstance(raw_ledger, dict) and "slides" in raw_ledger else raw_ledger
        if isinstance(entries, list):
            for item in entries:
                if isinstance(item, dict) and item.get("slide_id"):
                    ledger_map[str(item["slide_id"])] = item
        elif isinstance(entries, dict):
            ledger_map = {str(k): v for k, v in entries.items()}

    all_errors: list[dict[str, Any]] = []
    all_warnings: list[dict[str, Any]] = []
    checked_units: list[dict[str, Any]] = []

    if target_path.suffix.lower() == ".pptx":
        units = extract_pptx_top_assertions(target_path, main_slides=main_slides)
        for uid, sidx, lines in units:
            errs, warns = audit_assertion_unit(uid, lines, ledger_map.get(uid))
            errs.extend(audit_outcome_first_ordering(uid, lines, ledger_policy, ledger_map.get(uid)))
            for e in errs:
                e["slide"] = sidx
            for w in warns:
                w["slide"] = sidx
            all_errors.extend(errs)
            all_warnings.extend(warns)
            checked_units.append({"unit": uid, "slide": sidx, "lines": lines})
        for buid, sidx, blines in extract_pptx_prose_paragraphs(target_path, main_slides=main_slides):
            berrs, bwarns, bneural = audit_prose_paragraph(buid, blines, slide_idx=sidx)
            o_errs = audit_outcome_first_ordering(buid, blines, ledger_policy, ledger_map.get(buid.split("_BODY")[0]))
            for oe in o_errs:
                oe["slide"] = sidx
            all_errors.extend(berrs)
            all_errors.extend(o_errs)
            all_warnings.extend(bwarns)
            checked_units.extend(bneural)
    else:
        data = json.loads(target_path.read_text(encoding="utf-8"))
        items = data.get("slides") if isinstance(data, dict) and "slides" in data else data
        for idx, item in enumerate(items, start=1):
            uid = str(item.get("slide_id") or f"U{idx}")
            lines = item.get("lines") or [item.get("line_1", ""), item.get("line_2", "")]
            errs, warns = audit_assertion_unit(uid, lines, ledger_map.get(uid) or item)
            all_errors.extend(errs)
            all_warnings.extend(warns)
            checked_units.append({"unit": uid, "lines": lines})

    neural_summary: dict[str, Any] = {"available": False}
    if use_neural_critics and checked_units:
        n_errs, neural_summary = run_neural_prose_critics(checked_units)
        all_errors.extend(n_errs)

    return {
        "ok": len(all_errors) == 0,
        "target": str(target_path),
        "units_checked": len(checked_units),
        "neural_critics": neural_summary,
        "error_count": len(all_errors),
        "warning_count": len(all_warnings),
        "errors": all_errors,
        "warnings": all_warnings,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="7-Gate Propositional, Subject-First, Key-Concept & Neural Prose Auditor")
    ap.add_argument("target", type=Path, help="Path to .pptx slide deck or .json assertion manifest")
    ap.add_argument("--main-slides", type=int, default=None, help="Number of main slides in .pptx (for S# / B# IDs)")
    ap.add_argument("--ledger", type=Path, default=None, help="Optional JSON logic & key-concept warrant ledger")
    ap.add_argument("--neural-critics", action="store_true", help="Score assertions with local RTX 5090 econ-journal-writing / aer-manuscript-craft neural prose models")
    ap.add_argument("--json", type=Path, default=None, help="Optional JSON report output path")
    args = ap.parse_args()

    rep = audit_target(
        args.target,
        main_slides=args.main_slides,
        ledger_path=args.ledger,
        use_neural_critics=args.neural_critics,
    )
    status = "PASS (0 errors)" if rep["ok"] else f"FAIL ({rep['error_count']} errors)"
    print(f"=== Academic Logical English Audit: {status} ===")
    print(f"Target: {rep['target']} ({rep['units_checked']} units checked; {rep['warning_count']} warnings)")
    if rep["neural_critics"].get("available"):
        nc = rep["neural_critics"]
        print(
            f"Neural Prose Critics: sentence_critic={nc['sentence_critic_mean']} (min {nc['sentence_critic_min']}), "
            f"first_pass_clarity_v2={nc['first_pass_clarity_mean']} (min {nc['first_pass_clarity_min']}), "
            f"register_roberta={nc['register_roberta_mean']} (min {nc['register_roberta_min']})"
        )
    for e in rep["errors"]:
        print(f"  [ERROR] [{e['unit']}] [{e['gate']}] {e['msg']}")
    for w in rep["warnings"]:
        print(f"  [WARN]  [{w['unit']}] [{w['gate']}] {w['msg']}")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
