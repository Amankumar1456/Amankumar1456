"""Step 1 (no LLM): pull feeds, drop anything already used, rank, print a compact list.

Usage: python3 fetch.py [--top 15] [--fixtures DIR]
Prints one line per candidate: id | kind | source | date | title :: snippet
Writes the full candidate records to $DRILL_WORK/candidates.json for extract.py.
"""
import argparse, html, json, re, sys, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from common import path, work, load, save, get, norm_url

A = "{http://www.w3.org/2005/Atom}"


def clean(s, n=None):
    s = re.sub(r"<[^>]+>", " ", html.unescape(s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s if n is None or len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"


def when(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def parse_feed(text, feed):
    root = ET.fromstring(text)
    out = []
    for it in root.iter("item"):  # RSS 2.0
        out.append(dict(title=it.findtext("title"), url=it.findtext("link"),
                        date=when(it.findtext("pubDate") or it.findtext("{http://purl.org/dc/elements/1.1/}date")),
                        snippet=it.findtext("description")))
    for e in root.iter(A + "entry"):  # Atom and arXiv
        link = next((l.get("href") for l in e.findall(A + "link") if l.get("rel") in (None, "alternate")), None)
        out.append(dict(title=e.findtext(A + "title"), url=link or e.findtext(A + "id"),
                        date=when(e.findtext(A + "published") or e.findtext(A + "updated")),
                        snippet=e.findtext(A + "summary") or e.findtext(A + "content")))
    return out


def parse_hn(text, feed):
    out = []
    for h in json.loads(text).get("hits", []):
        url = h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}"
        out.append(dict(title=h.get("title"), url=url, date=when(h.get("created_at")),
                        snippet=f"{h.get('points', 0)} points, {h.get('num_comments', 0)} comments on Hacker News",
                        boost=min(3, (h.get("points") or 0) // 150)))
    return out


def score(c, kw):
    t = (c["title"] + " " + c["snippet"]).lower()
    s = sum(int(w) for w, words in kw.items() for k in words if k in t)
    return s + c.get("boost", 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--fixtures", help="read <feed name>.txt files from DIR instead of the network (tests)")
    a = ap.parse_args()
    cfg = load(path("feeds.json"))
    used = {norm_url(u) for u in load(path("state", "used.json"), {}).get("urls", {})}
    cutoff = datetime.now(timezone.utc) - timedelta(hours=cfg["max_age_hours"])
    cands, report = [], []
    for f in cfg["feeds"]:
        try:
            if a.fixtures:
                with open(f"{a.fixtures}/{f['name']}.txt", encoding="utf-8") as fh:
                    text = fh.read()
            else:
                text = get(f["url"])
            items = (parse_hn if f["type"] == "hn" else parse_feed)(text, f)
            report.append(f"{f['name']}:{len(items)}")
        except Exception as e:  # one dead feed must not stop the run
            report.append(f"{f['name']}:FAIL({type(e).__name__})")
            continue
        for it in items:
            u = norm_url(it.get("url"))
            if not it.get("title") or not u or u in used:
                continue
            if it.get("date") and it["date"] < cutoff:
                continue
            cands.append(dict(title=clean(it["title"], 140), url=u, source=f["name"], kind=f["kind"],
                              date=it["date"].date().isoformat() if it.get("date") else "",
                              snippet=clean(it.get("snippet"), 220), boost=it.get("boost", 0)))
    seen, uniq = set(), []
    for c in cands:
        key = re.sub(r"\W+", "", c["title"].lower())[:60]
        if c["url"] in seen or key in seen:
            continue
        seen.update((c["url"], key))
        c["score"] = score(c, cfg["keywords"])
        uniq.append(c)
    # rank, but keep source variety: at most 4 per source, at most 5 papers
    uniq.sort(key=lambda c: (-c["score"], c["date"]), reverse=False)
    per, picked = {}, []
    for c in uniq:
        cap = 5 if c["kind"] == "paper" else 4
        if per.get(c["source"], 0) >= cap:
            continue
        per[c["source"]] = per.get(c["source"], 0) + 1
        picked.append(c)
        if len(picked) >= a.top:
            break
    for i, c in enumerate(picked, 1):
        c["id"] = f"c{i}"
    save(work("candidates.json"), picked)
    print("feeds " + " ".join(report), file=sys.stderr)
    for c in picked:
        print(f"{c['id']} | {c['kind']} | {c['source']} | {c['date']} | {c['title']} :: {c['snippet']}")


if __name__ == "__main__":
    main()
