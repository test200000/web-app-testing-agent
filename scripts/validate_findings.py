#!/usr/bin/env python3
"""
validate_findings.py — validate (and optionally normalize) every specialist's findings.json
against the canonical schema for Web App Testing Agent.

Usage:
  python validate_findings.py <run-dir>                # validate only; non-zero exit on drift
  python validate_findings.py <run-dir> --normalize    # validate AND rewrite drifted files in-place
  python validate_findings.py <run-dir> --json         # machine-readable output for parent agent

The parent agent runs this between Phase 3 and Phase 4. On drift, the parent decides:
  - In strict mode: re-dispatch each drifted specialist with the canonical schema inlined
  - In tolerant mode: --normalize to repair in-place, log the drift in the report's Limitations

Schema enforced (top-level): specialist, status, hypothesesTested, journeysTested, findings, concerns, limitations
Schema enforced (per finding): id, severity, category, title, description, reproduction, evidence, rootCauseAnalysis (object), proposedFix

Severities allowed: critical | high | medium | low | info
Status allowed: DONE | DONE_WITH_CONCERNS | NEEDS_CONTEXT | BLOCKED | TIMEOUT
"""

from __future__ import annotations
import json
import os
import sys
import argparse
from pathlib import Path

# Field-name drift mappings observed in real runs (run 2 + run 3).
# Format: canonical_key: [drifted_aliases]
TOP_RENAMES = {
    "hypothesesTested": ["hypotheses", "hypothesisLog", "hypothesis_results"],
}
FINDING_RENAMES = {
    "rootCauseAnalysis": ["rootCause", "rootCauseEnglish", "root_cause", "rootcause"],
    "proposedFix": ["fixDirection", "fix", "proposed_fix", "recommendation"],
    "reproduction": ["reproSteps", "steps", "repro"],
}

# Soft aliases — these fields have related but not identical semantics.
# In normalize mode, we COPY the value to the canonical key without removing the original.
# This lets downstream tools rely on the canonical key while preserving the specialist's original framing.
FINDING_SOFT_ALIASES = {
    "description": ["userImpact", "impact", "summary"],
}

REQUIRED_TOP = ["specialist", "status", "hypothesesTested", "journeysTested", "findings"]
REQUIRED_FINDING = [
    "id", "severity", "category", "title", "description",
    "reproduction", "evidence", "rootCauseAnalysis", "proposedFix",
]
ALLOWED_SEVERITY = {"critical", "high", "medium", "low", "info"}
ALLOWED_STATUS = {"DONE", "DONE_WITH_CONCERNS", "NEEDS_CONTEXT", "BLOCKED", "TIMEOUT"}


def _normalize_obj(obj: dict, renames: dict) -> tuple[dict, list[str]]:
    """Rename drifted keys to canonical. Returns (object, list_of_renames_applied)."""
    applied = []
    for canon, aliases in renames.items():
        if canon in obj:
            continue
        for alias in aliases:
            if alias in obj:
                obj[canon] = obj.pop(alias)
                applied.append(f"{alias} -> {canon}")
                break
    return obj, applied


def _copy_soft_aliases(obj: dict, soft_aliases: dict) -> list[str]:
    """For each canonical key not present, COPY (not rename) from the first present soft alias.
    Returns list of copies applied. Preserves original aliases (they're semantically distinct)."""
    applied = []
    for canon, aliases in soft_aliases.items():
        if canon in obj:
            continue
        for alias in aliases:
            if alias in obj:
                obj[canon] = obj[alias]
                applied.append(f"{alias} -copy-> {canon}")
                break
    return applied


def _wrap_rca_if_string(finding: dict) -> bool:
    """If rootCauseAnalysis is a flat string, wrap into canonical object. Returns True if wrapped."""
    rca = finding.get("rootCauseAnalysis")
    if isinstance(rca, str):
        finding["rootCauseAnalysis"] = {
            "rootCause": rca,
            "confidence": "medium",
            "evidenceForRootCause": [],
            "alternativeExplanations": [],
        }
        return True
    return False


def _infer_status(fp: dict) -> str | None:
    """If status is missing/None, infer a sensible default."""
    if fp.get("concerns"):
        return "DONE_WITH_CONCERNS"
    if fp.get("findings"):
        return "DONE_WITH_CONCERNS"  # findings present → never silently DONE-clean
    return "DONE"


def validate_one(path: Path, normalize: bool = False) -> dict:
    """Validate one findings.json. Returns a result dict; mutates file if normalize=True."""
    result = {
        "path": str(path),
        "specialist": None,
        "ok": True,
        "errors": [],
        "warnings": [],
        "renames_applied": [],
    }

    try:
        fp = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        result["ok"] = False
        result["errors"].append(f"JSON parse error: {e}")
        return result

    if not isinstance(fp, dict):
        result["ok"] = False
        result["errors"].append("Top-level must be an object")
        return result

    result["specialist"] = fp.get("specialist")
    mutated = False

    # Top-level renames
    fp, top_renames = _normalize_obj(fp, TOP_RENAMES)
    if top_renames:
        result["renames_applied"].extend(top_renames)
        mutated = True

    # Required top-level
    for key in REQUIRED_TOP:
        if key not in fp:
            result["errors"].append(f"missing top-level field: {key}")

    # status validity
    status = fp.get("status")
    if status is None or status == "":
        inferred = _infer_status(fp)
        if normalize and inferred:
            fp["status"] = inferred
            result["warnings"].append(f"status was None — inferred as '{inferred}'")
            mutated = True
        else:
            result["errors"].append("status is None/empty (required)")
    elif status not in ALLOWED_STATUS:
        result["errors"].append(f"status '{status}' not in {sorted(ALLOWED_STATUS)}")

    # hypothesesTested non-empty
    hyps = fp.get("hypothesesTested", [])
    if not isinstance(hyps, list):
        result["errors"].append("hypothesesTested must be a list")
    elif len(hyps) < 8:
        result["warnings"].append(f"hypothesesTested has only {len(hyps)} entries (minimum 8)")
    else:
        # check hypothesis shape — should have hypothesis, result, evidence
        for i, h in enumerate(hyps[:3]):  # sample first 3
            if not isinstance(h, dict):
                result["errors"].append(f"hypothesesTested[{i}] is not an object")
                continue
            for needed in ("hypothesis", "result"):
                if needed not in h:
                    # known drift: id/invariant/verdict shape from run 3 accessibility
                    if needed == "hypothesis" and "invariant" in h:
                        if normalize:
                            h["hypothesis"] = h.pop("invariant")
                            mutated = True
                            result["renames_applied"].append(f"hypothesesTested[{i}].invariant -> hypothesis")
                        else:
                            result["errors"].append(f"hypothesesTested[{i}] missing 'hypothesis' (found drifted 'invariant')")
                    elif needed == "result" and "verdict" in h:
                        if normalize:
                            h["result"] = h.pop("verdict")
                            mutated = True
                            result["renames_applied"].append(f"hypothesesTested[{i}].verdict -> result")
                        else:
                            result["errors"].append(f"hypothesesTested[{i}] missing 'result' (found drifted 'verdict')")
                    else:
                        result["errors"].append(f"hypothesesTested[{i}] missing '{needed}'")

    # journeysTested non-empty
    journeys = fp.get("journeysTested", [])
    if not isinstance(journeys, list):
        result["errors"].append("journeysTested must be a list")
    elif len(journeys) < 2:
        result["warnings"].append(f"journeysTested has only {len(journeys)} entries (minimum 2)")

    # findings
    findings = fp.get("findings", [])
    if not isinstance(findings, list):
        result["errors"].append("findings must be a list")
        findings = []

    for i, f in enumerate(findings):
        if not isinstance(f, dict):
            result["errors"].append(f"findings[{i}] is not an object")
            continue
        # Per-finding renames (strict aliases)
        f, f_renames = _normalize_obj(f, FINDING_RENAMES)
        if f_renames:
            for r in f_renames:
                result["renames_applied"].append(f"findings[{i}].{r}")
            mutated = True
        # Per-finding soft alias copies (preserve original framing AND populate canonical)
        if normalize:
            soft_copies = _copy_soft_aliases(f, FINDING_SOFT_ALIASES)
            if soft_copies:
                for r in soft_copies:
                    result["renames_applied"].append(f"findings[{i}].{r}")
                mutated = True
        else:
            # Detect-only mode: warn if a canonical field is missing but a soft alias is present
            for canon, aliases in FINDING_SOFT_ALIASES.items():
                if canon not in f:
                    present_alias = next((a for a in aliases if a in f), None)
                    if present_alias:
                        result["warnings"].append(
                            f"findings[{i}].{canon} missing but soft alias '{present_alias}' present — "
                            f"--normalize will copy it"
                        )
        # Wrap flat rootCauseAnalysis string
        if _wrap_rca_if_string(f):
            result["renames_applied"].append(f"findings[{i}].rootCauseAnalysis: string -> object")
            mutated = True
        # Required per-finding
        for needed in REQUIRED_FINDING:
            if needed not in f:
                result["errors"].append(f"findings[{i}] missing '{needed}'")
        # severity validity
        sev = f.get("severity")
        if sev and sev not in ALLOWED_SEVERITY:
            result["errors"].append(f"findings[{i}].severity '{sev}' not in {sorted(ALLOWED_SEVERITY)}")
        # rootCauseAnalysis must be an object once normalized
        rca = f.get("rootCauseAnalysis")
        if rca is not None and not isinstance(rca, dict):
            result["errors"].append(f"findings[{i}].rootCauseAnalysis must be an object")
        elif isinstance(rca, dict):
            if "rootCause" not in rca:
                result["errors"].append(f"findings[{i}].rootCauseAnalysis missing nested 'rootCause' field")
            if rca.get("confidence") not in (None, "high", "medium", "low", "unknown"):
                result["warnings"].append(
                    f"findings[{i}].rootCauseAnalysis.confidence has unexpected value '{rca.get('confidence')}'"
                )

    result["findings_count"] = len(findings)
    result["ok"] = len(result["errors"]) == 0

    if normalize and mutated and result["ok"]:
        path.write_text(json.dumps(fp, indent=2, ensure_ascii=False), encoding="utf-8")
        result["normalized_in_place"] = True
    elif normalize and mutated and not result["ok"]:
        # Don't write if errors remain — let the parent see the issues
        result["warnings"].append("had renames but errors remain; file NOT overwritten")

    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", help="path to the testing-reports/<timestamp>/ directory")
    ap.add_argument("--normalize", action="store_true",
                    help="rewrite drifted files in-place with canonical keys (only if no errors remain)")
    ap.add_argument("--json", action="store_true",
                    help="emit machine-readable JSON output (default: human text)")
    args = ap.parse_args()

    run_dir = Path(args.run_dir)
    art = run_dir / "artifacts"
    if not art.exists():
        print(f"ERROR: {art} does not exist", file=sys.stderr)
        sys.exit(2)

    results = []
    for sub in sorted(art.iterdir()):
        fp = sub / "findings.json"
        if fp.exists():
            results.append(validate_one(fp, normalize=args.normalize))

    overall_ok = all(r["ok"] for r in results)
    drifters = [r["specialist"] or Path(r["path"]).parent.name for r in results if r["renames_applied"]]
    failures = [r["specialist"] or Path(r["path"]).parent.name for r in results if not r["ok"]]

    if args.json:
        out = {
            "overall_ok": overall_ok,
            "drifters": drifters,
            "failures": failures,
            "results": results,
        }
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        for r in results:
            sid = r["specialist"] or Path(r["path"]).parent.name
            tag = "OK" if r["ok"] else "FAIL"
            print(f"[{tag}] {sid}  findings={r.get('findings_count','?')}")
            for e in r["errors"]:
                print(f"      ERROR: {e}")
            for w in r["warnings"]:
                print(f"      WARN:  {w}")
            for x in r["renames_applied"]:
                print(f"      DRIFT (renamed): {x}")
            if r.get("normalized_in_place"):
                print(f"      NORMALIZED IN PLACE")
        print()
        print(f"Summary: {len(results)} specialists, {len(drifters)} drifted, {len(failures)} failed.")
        if not overall_ok:
            print("Action: re-dispatch failed specialists with the canonical schema inlined (see SKILL.md), "
                  "OR re-run with --normalize and log drift in the report's Limitations.")

    sys.exit(0 if overall_ok else 1)


if __name__ == "__main__":
    main()
