"""Evaluation pipeline (AI Engineering, Ch.3 'Evaluation Methodology' + Ch.4 'Evaluate AI Systems').

Run:  python -m evals.run_evals            (add --judge to use an LLM-as-judge if LLM_* env vars are set)

Ch.4 criteria -> what we measure here
  domain-specific capability  -> matcher precision/recall on labelled pairs; keyword coverage of the summariser
  generation capability       -> AI-as-judge faithfulness/coherence score (optional)
  instruction following       -> summary <= 120 words, 3-7 points, <= 10 keywords, valid structure
  cost & latency              -> p50/p95 latency, approx. tokens per document
Ch.3 methods -> exact evaluation (functional correctness / lexical overlap) + AI-as-a-judge.
"""
import json
import statistics
import sys
from datetime import date, time
from pathlib import Path

from app.services.matching import MIN_SCORE, MatchQuery, RideView, score_ride
from app.services.summarizer import configured_providers, llm_enabled, summarize

DATA = Path(__file__).parent / "data"
D = date(2030, 9, 30)

# ---- 1. matcher: functional correctness on labelled examples (label = should a student be shown this ride?) ----
Q = MatchQuery("Panaji", "Goa University", D, time(8, 15), 1, 30)
CASES = [  # (source, destination, date, time, seats, expected_match)
    ("Panaji", "Goa University", D, time(8, 15), 2, True),
    ("Panjim", "Goa University", D, time(8, 30), 2, True),
    ("panaji", "goa university campus", D, time(8, 0), 1, True),
    ("Panaji", "Goa University", D, time(9, 0), 1, True),
    ("Panaji", "Goa University", D, time(14, 0), 2, False),      # wrong time
    ("Panaji", "Margao Railway Station", D, time(8, 15), 2, False),  # wrong destination
    ("Mapusa", "Goa University", D, time(8, 15), 2, False),      # wrong source
    ("Panaji", "Goa University", date(2030, 10, 9), time(8, 15), 2, False),  # wrong date
    ("Panaji", "Goa University", D, time(8, 15), 0, False),      # no seats
    ("Vasco", "Calangute Beach", D, time(8, 15), 3, False),
]


def eval_matcher() -> dict:
    tp = fp = fn = tn = 0
    for s, d, dt, t, seats, expected in CASES:
        predicted = score_ride(Q, RideView(s, d, dt, t, seats)).score >= MIN_SCORE
        tp += predicted and expected
        fp += predicted and not expected
        fn += (not predicted) and expected
        tn += (not predicted) and not expected
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    return {"cases": len(CASES), "precision": round(precision, 2), "recall": round(recall, 2),
            "accuracy": round((tp + tn) / len(CASES), 2)}


# ---- 2. summariser: instruction following + domain coverage + cost/latency ----
# Sliced across subjects (question bank B29: don't let one easy subject hide a weak slice).
SLICES = {
    "lecture_ml5.txt": ["decision tree", "entropy", "information gain", "pruning", "overfitting"],
    "lecture_history1.txt": ["french revolution", "bastille", "declaration", "napoleon", "reign of terror"],
    "lecture_networks1.txt": ["tcp", "udp", "ip address", "dns", "bandwidth"],
}


def check_instructions(r) -> dict:
    return {
        "summary_le_120_words": len(r.summary.split()) <= 120,
        "3_to_7_points": 3 <= len(r.important_points) <= 7,
        "keywords_le_10": len(r.keywords) <= 10,
        "no_html": not any("<" in t for t in [r.summary, *r.important_points, *r.keywords]),
    }


def _eval_one_slice(filename: str, reference_keywords: list[str], runs: int) -> dict:
    text = (DATA / filename).read_text()
    results = [summarize(text) for _ in range(runs)]
    r = results[-1]
    haystack = " ".join([r.summary, *r.important_points, *r.keywords]).lower()
    coverage = sum(k in haystack for k in reference_keywords) / len(reference_keywords)
    latencies = sorted(x.latency_ms for x in results)
    checks = check_instructions(r)
    return {
        "provider": r.provider,
        "instruction_following": checks, "instruction_pass_rate": round(sum(checks.values()) / len(checks), 2),
        "reference_keyword_coverage": round(coverage, 2),
        "latency_ms_p50": int(statistics.median(latencies)), "latency_ms_p95": latencies[-1],
        "approx_input_tokens": len(text) // 4,
        "approx_cost_usd": 0.0 if r.provider.startswith("extractive") else "see provider pricing",
        "sample": {"summary": r.summary, "points": r.important_points, "keywords": r.keywords},
    }


def eval_summariser(runs: int = 5) -> dict:
    per_slice = {name: _eval_one_slice(name, kws, runs) for name, kws in SLICES.items()}
    coverages = [s["reference_keyword_coverage"] for s in per_slice.values()]
    pass_rates = [s["instruction_pass_rate"] for s in per_slice.values()]
    return {
        "slices": per_slice,
        "aggregate": {
            "mean_reference_keyword_coverage": round(sum(coverages) / len(coverages), 2),
            "min_reference_keyword_coverage": round(min(coverages), 2),  # the weakest slice, not hidden by the mean
            "mean_instruction_pass_rate": round(sum(pass_rates) / len(pass_rates), 2),
        },
    }


# ---- 3. AI as a judge (Ch.3): score faithfulness with a second LLM call ----
JUDGE_PROMPT = """You are a strict grader. Given SOURCE lecture text and a NOTES summary, score 1-5 for each:
faithfulness (no claim that is absent from SOURCE), coverage (main ideas present), clarity.
Reply ONLY with JSON: {{"faithfulness": int, "coverage": int, "clarity": int, "reason": string}}.
SOURCE:\n{source}\n\nNOTES:\n{notes}"""


def eval_judge(filename: str = "lecture_ml5.txt") -> dict:
    """AI-as-judge (Ch.3): uses the FIRST configured provider (Groq, else Gemini, else custom).
    Question bank B27 caveat: the judge here is the same model doing the generation - a real
    limitation (self-preference bias). Ideally use a different, stronger model as the judge."""
    import httpx
    providers = configured_providers()
    if not providers:
        raise RuntimeError("no LLM provider configured")
    name, base_url, api_key, model = providers[0]
    text = (DATA / filename).read_text()
    r = summarize(text)
    notes = r.summary + "\n" + "\n".join(f"- {p}" for p in r.important_points)
    resp = httpx.post(f"{base_url}/chat/completions", timeout=60,
                      headers={"Authorization": f"Bearer {api_key}"},
                      json={"model": model, "temperature": 0,
                            "messages": [{"role": "user", "content": JUDGE_PROMPT.format(source=text, notes=notes)}]})
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"].strip()
    content = content.strip("`").removeprefix("json").strip()
    result = json.loads(content)
    result["judge_provider"] = f"{name}:{model}"
    return result


if __name__ == "__main__":
    report = {"matcher": eval_matcher(), "summariser": eval_summariser()}
    if "--judge" in sys.argv:
        report["judge"] = eval_judge() if llm_enabled() else "skipped: set GROQ_API_KEY or GEMINI_API_KEY first"
    print(json.dumps(report, indent=2, default=str))
    Path(__file__).with_name("last_report.json").write_text(json.dumps(report, indent=2, default=str))
