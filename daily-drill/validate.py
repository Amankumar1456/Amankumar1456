"""Step 5 (no LLM): check the brief before it is written to the artifact.

Usage: python3 validate.py BRIEF.json --mode full|lite [--commit]
Prints OK, or one line per problem (fix them and run again).
--commit (only after OK) records used sources and advances the topic rotation in state/.
"""
import argparse, json, re, sys
from datetime import date, timedelta
from common import path, work, load, save, norm_url, today_ist
import topics

REQ = {
    "read": ["kind", "dim", "headline", "tldr", "why", "say", "fun", "source", "confidence"],
    "quiz": ["dim", "q", "options", "answer", "why"],
    "case": ["company", "headline", "confidence", "situation", "ask", "root", "pattern", "metric", "lesson", "source"],
    "explain": ["dim", "headline", "prompt", "model"],
}
KINDS = {"news", "paper", "concept", "tool", "trend", "tryit"}
DIMS = {"decomp", "eval", "design", "coding", "client", "behavioral", "job", "general"}
CONF = {"Certain", "Likely", "Uncertain"}


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)


def check(b, mode, fetched):
    e = []
    for k in ("date", "title", "intro", "sessions", "createdBy", "createdAt"):
        if not b.get(k):
            e.append(f"missing top-level field: {k}")
    want = ["morning"] if mode == "lite" else ["morning", "afternoon", "evening"]
    sess = b.get("sessions") or {}
    if sorted(sess) != sorted(want):
        e.append(f"sessions must be exactly {want}, got {sorted(sess)}")
    answers = []
    for sn, s in sess.items():
        items = s.get("items") or []
        if not s.get("theme") or not s.get("minutes"):
            e.append(f"{sn}: needs theme and minutes")
        if not 4 <= len(items) <= 6:
            e.append(f"{sn}: has {len(items)} items, needs 4 to 6")
        types = [i.get("type") for i in items]
        if len(set(types)) < 2:
            e.append(f"{sn}: mix item types (only {set(types)})")
        if "quiz" not in types:
            e.append(f"{sn}: needs at least one quiz")
        for n, it in enumerate(items):
            w = f"{sn}[{n}]"
            t = it.get("type")
            if t not in REQ:
                e.append(f"{w}: unknown type {t!r}")
                continue
            for f in REQ[t]:
                if it.get(f) in (None, "", []):
                    e.append(f"{w} ({t}): missing {f}")
            if t == "read" and it.get("kind") not in KINDS:
                e.append(f"{w}: kind must be one of {sorted(KINDS)}")
            if it.get("dim") and it["dim"] not in DIMS:
                e.append(f"{w}: dim must be one of {sorted(DIMS)}")
            if it.get("confidence") and it["confidence"].strip("[]") not in CONF:
                e.append(f"{w}: confidence must be Certain, Likely or Uncertain")
            if len((it.get("headline") or "").split()) > 14:
                e.append(f"{w}: headline over 14 words")
            if t == "quiz":
                o, a = it.get("options"), it.get("answer")
                if not isinstance(o, list) or len(o) != 4:
                    e.append(f"{w}: quiz needs exactly 4 options")
                if not isinstance(a, int) or not 0 <= a <= 3:
                    e.append(f"{w}: answer must be an integer 0-3")
                else:
                    answers.append(a)
            src = (it.get("source") or {}).get("url")
            if src and norm_url(src) not in fetched:
                e.append(f"{w}: source {src} was not opened with extract.py this run")
    if len(answers) >= 3 and len(set(answers)) < 2:
        e.append(f"quiz answers all at index {answers[0]}: vary the correct position")
    for s in strings(b):
        if "—" in s:
            e.append(f"em-dash found in: {s[:60]}…")
            break
    if len(json.dumps(b)) > 40000:
        e.append("brief is over 40 KB: shorten it")
    return e


def commit(b):
    d = b["date"]
    used = load(path("state", "used.json"), {"urls": {}})
    for s in b["sessions"].values():
        for it in s["items"]:
            u = (it.get("source") or {}).get("url")
            if u:
                used["urls"][norm_url(u)] = d
    old = (date.fromisoformat(d) - timedelta(days=60)).isoformat()
    used["urls"] = {u: x for u, x in used["urls"].items() if x >= old}
    save(path("state", "used.json"), used)
    hist = load(path("state", "headlines.json"), [])
    hist = [h for h in hist if h["d"] != d] + [
        {"d": d, "h": it.get("headline") or it.get("q", "")[:80]}
        for it in b["sessions"]["morning"]["items"] if it.get("type") in ("read", "explain")]
    save(path("state", "headlines.json"), hist[-60:])
    if "afternoon" in b["sessions"]:  # lite days do not consume evergreen topics
        save(path("state", "rotation.json"), topics.advance(d, topics.picks(d)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("brief")
    ap.add_argument("--mode", choices=["full", "lite"], required=True)
    ap.add_argument("--commit", action="store_true")
    a = ap.parse_args()
    b = load(a.brief)
    fetched = {norm_url(u) for u in load(work("fetched.json"), {})}
    errs = check(b, a.mode, fetched)
    if b.get("date") and b["date"] != today_ist():
        errs.append(f"date {b['date']} is not today's plan date {today_ist()}")
    if errs:
        print("\n".join(errs))
        sys.exit(1)
    if a.commit:
        commit(b)
    print("OK" + (" (state updated)" if a.commit else ""))


if __name__ == "__main__":
    main()
