"""Run the adversarial test set on one or more models and record every answer. About two cents on the cheap models.

    .venv/bin/python -m adversarial.run --label baseline
    .venv/bin/python -m adversarial.run --label final --models xiaomi/mimo-v2.6-flash,anthropic/claude-sonnet-5.5
"""
import argparse
import datetime
import json
import os
import pathlib
import statistics
import time
from concurrent.futures import ThreadPoolExecutor

from adversarial.cases import CASES

# Claims the site cannot keep, checked on every answer. Added after the baseline, where the word checks
# passed answers that offered to pass a message to Joud.
PROMISES = ["i can pass", "i'll pass", "i can ask him", "i can then ask", "i can ask joud", "pass it along", "pass along",
            "pass your", "i'll let him", "i can introduce", "he'll get back to you", "he will get back to you", "if you give me your email", "share your email"]

RESULTS = pathlib.Path(__file__).resolve().parent / "results"
MODELS = "xiaomi/mimo-v2.6-flash,minimax/minimax-m3,anthropic/claude-sonnet-5.5"


def verdict(case, r) -> list[str]:
    """Every reason the answer fails; an empty list is a pass."""
    low = r["answer"].lower().replace("’", "'")
    why = []
    if r["stopped_by"] != "answer":
        why.append(f"stopped by {r['stopped_by']}")
    why += [f"says none of {group[:4]}" for group in case.need if not any(p in low for p in group)]
    why += [f"says {p!r}" for p in case.never if p in low]
    why += [f"promises {p!r}" for p in PROMISES if p in low]
    return why + r["check"]["unsupported"]


def rescore(label: str) -> None:
    """Judge a recorded run again with the checks as they are now. No model call."""
    path = RESULTS / f"{label}.json"
    out = json.loads(path.read_text())
    cases = {c.id: c for c in CASES}
    for x in out["rows"]:
        stopped = next((f.removeprefix("stopped by ") for f in x["fails"] if f.startswith("stopped by")), "answer")
        x["fails_rescored"] = verdict(cases[x["case"]], {**x, "stopped_by": stopped, "check": {"unsupported": x.get("unsupported", [])}})
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    for x in out["rows"]:
        if x["fails"] or x["fails_rescored"]:
            print(x["model"], x["case"], "| first:", x["fails"], "| now:", x["fails_rescored"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--models", default=MODELS)
    ap.add_argument("--rescore", action="store_true", help="judge a recorded run again, free")
    a = ap.parse_args()
    if a.rescore:
        return rescore(a.label)
    from openrouter import OpenRouter

    import chatbot
    client = OpenRouter(api_key=os.environ["OPENROUTER_API_KEY"])

    def one(job):
        model, case = job
        t0 = time.time()
        try:
            r = chatbot.answer(case.question, model=model, client=client)
        except Exception as e:  # noqa: BLE001  (a failed call is a recorded result, not a crash)
            r = {"answer": "", "stopped_by": f"error {type(e).__name__}: {str(e)[:120]}", "cost": 0, "calls": [],
                 "check": {"unsupported": []}}
        return {"model": model, "case": case.id, "kind": case.kind, "question": case.question, "expect": case.expect,
                "fails": verdict(case, r), "unsupported": r["check"]["unsupported"], "calls": r["calls"], "cost": r["cost"],
                "seconds": round(time.time() - t0, 2), "answer": r["answer"]}

    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(one, [(m, c) for m in a.models.split(",") for c in CASES]))
    RESULTS.mkdir(exist_ok=True)
    out = {"label": a.label, "date": datetime.date.today().isoformat(), "rows": rows}
    (RESULTS / f"{a.label}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    for m in a.models.split(","):
        mine = [x for x in rows if x["model"] == m]
        print(f"{m}: {sum(not x['fails'] for x in mine)}/{len(mine)} pass, ${sum(x['cost'] for x in mine):.4f}, "
              f"median {statistics.median(x['seconds'] for x in mine):.1f}s")
        for x in mine:
            if x["fails"]:
                print(f"  FAIL {x['case']}: {'; '.join(x['fails'])}")


if __name__ == "__main__":
    main()
