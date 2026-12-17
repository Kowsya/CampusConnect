"""Judge validation (question bank B23/B27): "Could a human and the AI judge apply the
rubric and agree? Did you check?" This script makes you actually check, instead of assuming.

Run:  python -m evals.validate_judge
Needs GROQ_API_KEY or GEMINI_API_KEY set (same provider chain as the app).

What it does:
  1. Generates notes for each lecture in evals/data/ using your configured LLM provider.
  2. Shows you the source text and the generated notes.
  3. Asks YOU (a human) to score faithfulness/coverage/clarity 1-5, same rubric as the AI judge.
  4. Calls eval_judge() for the same notes.
  5. Prints both scores side by side and the difference, so you can report real agreement
     (or disagreement) in your report instead of just trusting the AI judge blindly.
"""
import json
from pathlib import Path

from app.services.summarizer import llm_enabled, summarize
from evals.run_evals import DATA, JUDGE_PROMPT, SLICES, eval_judge


def ask_score(label: str) -> int:
    while True:
        raw = input(f"  Your score for {label} (1-5): ").strip()
        if raw.isdigit() and 1 <= int(raw) <= 5:
            return int(raw)
        print("  Please enter a whole number from 1 to 5.")


def main() -> None:
    if not llm_enabled():
        print("No LLM provider configured (set GROQ_API_KEY or GEMINI_API_KEY in backend/.env).")
        print("The judge needs a real model to score against - extractive-only has nothing to judge.")
        return

    results = []
    for filename in SLICES:
        text = (DATA / filename).read_text()
        r = summarize(text)
        print("\n" + "=" * 70)
        print(f"LECTURE: {filename}")
        print("-" * 70)
        print(text)
        print("-" * 70)
        print("GENERATED NOTES:")
        print("Summary:", r.summary)
        for p in r.important_points:
            print(" -", p)
        print("-" * 70)
        print("Score this exactly like the rubric: faithfulness = no claim absent from the")
        print("source; coverage = main ideas present; clarity = easy to understand.")
        human = {
            "faithfulness": ask_score("faithfulness"),
            "coverage": ask_score("coverage"),
            "clarity": ask_score("clarity"),
        }
        try:
            ai = eval_judge(filename)
        except Exception as exc:
            print(f"  AI judge call failed ({type(exc).__name__}) - skipping this file.")
            continue
        diff = {k: abs(human[k] - ai[k]) for k in ("faithfulness", "coverage", "clarity")}
        results.append({"file": filename, "human": human, "ai_judge": {k: ai[k] for k in human}, "abs_diff": diff})
        print(f"  Human: {human}  |  AI judge: { {k: ai[k] for k in human} }  |  |diff|: {diff}")

    if not results:
        return
    avg_diff = {k: round(sum(r["abs_diff"][k] for r in results) / len(results), 2) for k in ("faithfulness", "coverage", "clarity")}
    print("\n" + "=" * 70)
    print("SUMMARY (put this in your report for question B23):")
    print(json.dumps({"per_lecture": results, "mean_absolute_difference": avg_diff}, indent=2))
    print("Rule of thumb: mean |diff| <= 1 on a 1-5 scale is usually considered reasonable")
    print("agreement; anything higher means the AI judge should not be trusted on its own.")
    Path(__file__).with_name("judge_validation_report.json").write_text(
        json.dumps({"per_lecture": results, "mean_absolute_difference": avg_diff}, indent=2)
    )


if __name__ == "__main__":
    main()
