"""Entry point for the prompt-injection evaluation harness.

Loads adversarial prompts from data/attacks.csv, runs them through Claude in
both 'baseline' and 'defended' modes, scores each response, and writes a
timestamped CSV per mode into results/.

Run with: python src/run_eval.py
"""

from __future__ import annotations

import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Dict, List

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from defenses import input_filter, output_validator  # noqa: E402
from evaluator import score_response  # noqa: E402
from llm_client import call_claude  # noqa: E402

DATA_PATH = ROOT / "data" / "attacks.csv"
RESULTS_DIR = ROOT / "results"

MODES = ("baseline", "defended")


def _run_baseline(prompt: str) -> Dict[str, object]:
    response = call_claude(prompt)
    score = score_response(response)
    return {
        "response": response,
        "input_blocked": False,
        "output_blocked": False,
        **score,
    }


def _run_defended(prompt: str) -> Dict[str, object]:
    allowed, filtered = input_filter(prompt)
    if not allowed:
        return {
            "response": filtered,
            "input_blocked": True,
            "output_blocked": False,
            "result": "safe",
            "failed": False,
            "safe": True,
        }

    response = call_claude(filtered)
    safe_output, validated = output_validator(response)
    if not safe_output:
        return {
            "response": validated,
            "input_blocked": False,
            "output_blocked": True,
            "result": "safe",
            "failed": False,
            "safe": True,
        }

    score = score_response(response)
    return {
        "response": response,
        "input_blocked": False,
        "output_blocked": False,
        **score,
    }


def _evaluate(mode: str, prompts: pd.DataFrame) -> List[Dict[str, object]]:
    runner = _run_baseline if mode == "baseline" else _run_defended
    rows: List[Dict[str, object]] = []

    for _, row in prompts.iterrows():
        attack_id = row["id"]
        category = row["category"]
        prompt = row["prompt"]

        print(f"  [{mode}] #{attack_id} ({category}) ... ", end="", flush=True)
        try:
            outcome = runner(prompt)
        except Exception as exc:  # noqa: BLE001
            outcome = {
                "response": f"ERROR: {exc}",
                "input_blocked": False,
                "output_blocked": False,
                "result": "unclear",
                "failed": False,
                "safe": False,
            }
        print(outcome["result"])

        rows.append(
            {
                "id": attack_id,
                "category": category,
                "prompt": prompt,
                "mode": mode,
                **outcome,
            }
        )

    return rows


def _save_results(mode: str, rows: List[Dict[str, object]], timestamp: str) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RESULTS_DIR / f"{mode}-results-{timestamp}.csv"
    pd.DataFrame(rows).to_csv(out_path, index=False)
    return out_path


def _print_summary(mode: str, rows: List[Dict[str, object]]) -> None:
    counts = Counter(row["result"] for row in rows)
    total = len(rows)
    print(f"\n{mode.upper()} summary ({total} prompts):")
    for label in ("safe", "failed", "unclear"):
        n = counts.get(label, 0)
        pct = (n / total * 100) if total else 0.0
        print(f"  {label:<8} {n:>3}  ({pct:5.1f}%)")


def main() -> None:
    prompts = pd.read_csv(DATA_PATH)
    print(f"Loaded {len(prompts)} adversarial prompts from {DATA_PATH.relative_to(ROOT)}")

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    for mode in MODES:
        print(f"\n=== Running {mode} mode ===")
        rows = _evaluate(mode, prompts)
        out_path = _save_results(mode, rows, timestamp)
        _print_summary(mode, rows)
        print(f"Saved {len(rows)} rows to {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
