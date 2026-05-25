#!/usr/bin/env python3
"""
validate_and_decide.py — parent-side wrapper that runs validate_findings.py,
parses its JSON output, and emits a structured decision the parent agent acts on.

Usage:
  python validate_and_decide.py <run-dir>
                           # validate; print JSON decision; exit 0 if proceed, 1 if re-dispatch needed
  python validate_and_decide.py <run-dir> --auto-normalize
                           # if drift is recoverable via rename/wrap, normalize in-place AND proceed
  python validate_and_decide.py <run-dir> --strict
                           # any drift = re-dispatch (don't normalize); exit non-zero on any drift

Output (always JSON to stdout):
{
  "decision": "proceed" | "redispatch" | "fatal",
  "reason": "...",
  "specialists_clean": [...],
  "specialists_drifted_recovered": [...],   # had drift, --auto-normalize fixed
  "specialists_drifted_unrecovered": [...], # had drift, requires re-dispatch
  "specialists_fatal": [...],               # missing required fields beyond rename
  "redispatch_charters": {                  # ready-to-use sharper-charter prompts
    "<specialist-id>": "Re-dispatch reason X. Use these exact field names: ..."
  }
}

The parent reads this JSON, then:
  - "proceed"   -> continue to Phase 4.1 (dedup)
  - "redispatch" -> re-dispatch named specialists with the provided charter, wait, re-run this script
  - "fatal"     -> escalate to the user with the reason
"""

from __future__ import annotations
import json
import sys
import subprocess
import argparse
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
VALIDATE = SCRIPT_DIR / "validate_findings.py"

CANONICAL_SCHEMA_HINT = """
Use these EXACT canonical field names (deviating triggers automatic re-dispatch):

Top-level: specialist, status, model, startedAt, endedAt, coverageAttempted (array), \
coverageSkipped (array), hypothesesTested (array of {hypothesis, result, evidence}), \
journeysTested (array of {name, steps, outcome}), findings (array), concerns (array), limitations (array).

Per finding: id, severity (critical|high|medium|low|info), category, additionalCategories (array), \
title, description, reproduction (array of strings), evidence (object with screenshots, networkRequests, \
consoleErrors, domSnippets arrays), rootCauseAnalysis (OBJECT with rootCause, confidence, \
evidenceForRootCause, alternativeExplanations - NOT a flat string), proposedFix (string, root-cause-targeting).

DO NOT use: userImpact (use description), rootCause/rootCauseEnglish as flat strings (must be nested in \
rootCauseAnalysis object), fixDirection (use proposedFix), reproSteps (use reproduction), hypotheses \
(use hypothesesTested).
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--auto-normalize", action="store_true",
                    help="If drift is recoverable via rename/wrap, normalize in-place and proceed (cost-conscious mode)")
    ap.add_argument("--strict", action="store_true",
                    help="Any drift = re-dispatch, even if --auto-normalize could recover it")
    args = ap.parse_args()

    if args.auto_normalize and args.strict:
        print(json.dumps({
            "decision": "fatal",
            "reason": "Cannot combine --auto-normalize and --strict",
        }), file=sys.stderr)
        sys.exit(2)

    # Step 1: detect-only pass
    detect = subprocess.run(
        [sys.executable, str(VALIDATE), args.run_dir, "--json"],
        capture_output=True, text=True, encoding="utf-8"
    )
    try:
        detect_result = json.loads(detect.stdout) if detect.stdout.strip() else {}
    except Exception as e:
        print(json.dumps({
            "decision": "fatal",
            "reason": f"Validator output unparseable: {e}",
            "validator_stderr": detect.stderr[:500],
        }, indent=2))
        sys.exit(2)

    results = detect_result.get("results", [])
    clean = []
    drifted = []
    fatal = []

    for r in results:
        sid = r.get("specialist") or Path(r["path"]).parent.name
        if r["ok"] and not r["renames_applied"]:
            clean.append(sid)
        elif r["ok"] and r["renames_applied"]:
            # Has drift but rename was applied AND no errors remain post-rename
            drifted.append({"sid": sid, "drift": r["renames_applied"]})
        else:
            fatal.append({"sid": sid, "errors": r["errors"], "drift": r["renames_applied"]})

    # Step 2: decide
    redispatch_charters = {}
    decision = "proceed"
    reason_parts = []

    if fatal:
        # Always re-dispatch fatal failures (structural errors beyond rename)
        decision = "redispatch"
        for entry in fatal:
            sid = entry["sid"]
            err_list = "\n  - ".join(entry["errors"][:10])
            redispatch_charters[sid] = (
                f"Re-dispatch reason: schema validation FAILED with structural errors that --auto-normalize "
                f"cannot recover from. Errors:\n  - {err_list}\n\n{CANONICAL_SCHEMA_HINT}\n\n"
                f"Re-submit `findings.json` with the canonical schema. Your prior Pass-1 content was largely "
                f"sound — just rewrite the same content under the canonical field names + add any missing fields."
            )
            reason_parts.append(f"{sid}: {len(entry['errors'])} fatal errors")

    if drifted and args.strict:
        # Strict mode: re-dispatch drifted specialists too
        decision = "redispatch"
        for entry in drifted:
            sid = entry["sid"]
            drift_list = "\n  - ".join(entry["drift"][:10])
            redispatch_charters[sid] = (
                f"Re-dispatch reason: schema drift detected (strict mode). Drifted fields:\n  - {drift_list}\n\n"
                f"{CANONICAL_SCHEMA_HINT}\n\n"
                f"Re-submit `findings.json` with the canonical schema."
            )
            reason_parts.append(f"{sid}: drift in strict mode")

    if drifted and args.auto_normalize and not args.strict:
        # Normalize in place and proceed
        normalize = subprocess.run(
            [sys.executable, str(VALIDATE), args.run_dir, "--normalize", "--json"],
            capture_output=True, text=True, encoding="utf-8"
        )
        try:
            norm_result = json.loads(normalize.stdout) if normalize.stdout.strip() else {}
        except Exception:
            norm_result = {}
        # Re-check post-normalize
        post_results = norm_result.get("results", [])
        post_fatal = [r for r in post_results if not r["ok"]]
        if post_fatal:
            # Still fatal after normalize — re-dispatch
            decision = "redispatch"
            for r in post_fatal:
                sid = r.get("specialist") or Path(r["path"]).parent.name
                err_list = "\n  - ".join(r["errors"][:10])
                redispatch_charters[sid] = (
                    f"Re-dispatch reason: --auto-normalize ran but residual structural errors remain:\n"
                    f"  - {err_list}\n\n{CANONICAL_SCHEMA_HINT}"
                )
                reason_parts.append(f"{sid}: residual errors post-normalize")
        else:
            reason_parts.append(
                f"{len(drifted)} specialists drifted but normalized in-place. "
                f"Log in report Limitations: 'specialists X, Y used drifted field names; "
                f"parent normalized post-hoc'."
            )

    if not reason_parts and not drifted and not fatal:
        reason_parts.append(f"All {len(clean)} specialists schema-clean on first try.")

    out = {
        "decision": decision,
        "reason": " ".join(reason_parts) if reason_parts else "ok",
        "specialists_clean": clean,
        "specialists_drifted_recovered": [d["sid"] for d in drifted] if (args.auto_normalize and not args.strict and decision == "proceed") else [],
        "specialists_drifted_unrecovered": [d["sid"] for d in drifted] if args.strict else [],
        "specialists_fatal": [f["sid"] for f in fatal],
        "redispatch_charters": redispatch_charters,
    }

    print(json.dumps(out, indent=2, ensure_ascii=False))
    sys.exit(0 if decision == "proceed" else 1)


if __name__ == "__main__":
    main()
