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
        for idx, sf in enumerate(slide_files, start=1):
            if idx == 1:
                continue
            uid = f"S{idx}" if idx <= n_main else f"B{idx - n_main}"
            sxml = ET.fromstring(z.read(sf))
            spTree = sxml.find("p:cSld/p:spTree", NS)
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


def audit_target(
    target_path: Path,
    main_slides: int | None = None,
    ledger_path: Path | None = None,
) -> dict[str, Any]:
    ledger_map: dict[str, dict[str, Any]] = {}
    if ledger_path and ledger_path.exists():
        raw_ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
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
            for e in errs:
                e["slide"] = sidx
            for w in warns:
                w["slide"] = sidx
            all_errors.extend(errs)
            all_warnings.extend(warns)
            checked_units.append({"unit": uid, "slide": sidx, "lines": lines})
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

    return {
        "ok": len(all_errors) == 0,
        "target": str(target_path),
        "units_checked": len(checked_units),
        "error_count": len(all_errors),
        "warning_count": len(all_warnings),
        "errors": all_errors,
        "warnings": all_warnings,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="5-Gate Propositional, Causal-Connective & Key-Concept Auditor")
    ap.add_argument("target", type=Path, help="Path to .pptx slide deck or .json assertion manifest")
    ap.add_argument("--main-slides", type=int, default=None, help="Number of main slides in .pptx (for S# / B# IDs)")
    ap.add_argument("--ledger", type=Path, default=None, help="Optional JSON logic & key-concept warrant ledger")
    ap.add_argument("--json", type=Path, default=None, help="Optional JSON report output path")
    args = ap.parse_args()

    rep = audit_target(args.target, main_slides=args.main_slides, ledger_path=args.ledger)
    status = "PASS (0 errors)" if rep["ok"] else f"FAIL ({rep['error_count']} errors)"
    print(f"=== Academic Logical English Audit: {status} ===")
    print(f"Target: {rep['target']} ({rep['units_checked']} units checked; {rep['warning_count']} warnings)")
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
