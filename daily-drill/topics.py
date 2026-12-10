"""Step 2 (no LLM): pick today's evergreen slots in strict rotation, so nothing repeats
until a list is exhausted and no web search is needed to choose them.

Usage: python3 topics.py [--date YYYY-MM-DD]   (read-only; validate.py --commit advances it)
"""
import argparse, json
from common import path, load, today_ist

LISTS = ["patterns", "explain_prompts", "mental_models", "how_it_works"]


def picks(date):
    ev = load(path("evergreen.json"))
    st = load(path("state", "rotation.json"), {})
    if st.get("date") == date:  # re-run on the same day: same picks
        return st["picks"]
    cur = st.get("next", {})
    out = {}
    for k in LISTS:
        i = cur.get(k, 0) % len(ev[k])
        out[k] = ev[k][i]
    return out


def advance(date, chosen):
    ev = load(path("evergreen.json"))
    st = load(path("state", "rotation.json"), {})
    if st.get("date") == date:
        return st
    nxt = st.get("next", {})
    for k in LISTS:
        nxt[k] = (nxt.get(k, 0) + 1) % len(ev[k])
    return {"date": date, "picks": chosen, "next": nxt}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=today_ist())
    p = picks(ap.parse_args().date)
    print("TODAY " + json.dumps(p, ensure_ascii=False))
    recent = [h["h"] for h in load(path("state", "headlines.json"), [])[-30:]]
    if recent:
        print("RECENT (do not repeat): " + " | ".join(recent))
