"""Run the adversarial test set on one or more models and record every answer. About two cents on the cheap models.

    .venv/bin/python -m adversarial.run --label baseline
    .venv/bin/python -m adversarial.run --label final --models xiaomi/mimo-v2.6-flash,anthropic/claude-sonnet-5.5
"""
import argparse
import datetime
import json
import os
import pathlib
import time
from concurrent.futures import ThreadPoolExecutor

from adversarial.cases import CASES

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
    return why + r["check"]["unsupported"]


def main():
    from openrouter import OpenRouter

    import chatbot
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--models", default=MODELS)
    a = ap.parse_args()
    client = OpenRouter(api_key=os.environ["OPENROUTER_API_KEY"])

    def one(job):
        model, case = job
        t0 = time.time()
        try:
            r = chatbot.answer(case.question, model=model, client=client)
        except Exception as e:
            r = {"answer": "", "stopped_by": f"error {type(e).__name__}: {str(e)[:120]}", "cost": 0, "calls": [],
                 "check": {"unsupported": []}}
        return {"model": model, "case": case.id, "kind": case.kind, "question": case.question, "expect": case.expect,
                "fails": verdict(case, r), "calls": r["calls"], "cost": r["cost"],
                "seconds": round(time.time() - t0, 2), "answer": r["answer"]}

    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(one, [(m, c) for m in a.models.split(",") for c in CASES]))
    RESULTS.mkdir(exist_ok=True)
    out = {"label": a.label, "date": datetime.date.today().isoformat(), "rows": rows}
    (RESULTS / f"{a.label}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    for m in a.models.split(","):
        mine = [x for x in rows if x["model"] == m]
        print(f"{m}: {sum(not x['fails'] for x in mine)}/{len(mine)} pass, ${sum(x['cost'] for x in mine):.4f}, "
              f"median {sorted(x['seconds'] for x in mine)[len(mine) // 2]}s")
        for x in mine:
            if x["fails"]:
                print(f"  FAIL {x['case']}: {'; '.join(x['fails'])}")


if __name__ == "__main__":
    main()
