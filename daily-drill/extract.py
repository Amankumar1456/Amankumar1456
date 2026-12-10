"""Step 3 (no LLM): fetch only the pages the model picked and print trimmed readable text.

Usage: python3 extract.py c3 c7 https://example.org/page [--words 900]
Ids refer to $DRILL_WORK/candidates.json; full URLs are allowed (evergreen sources).
Every URL fetched successfully is recorded in $DRILL_WORK/fetched.json, and validate.py
only accepts sources from that list, so a card can never cite a page nobody opened.
"""
import argparse, re, sys
from html.parser import HTMLParser
from common import work, load, save, get, norm_url

SKIP = {"script", "style", "nav", "footer", "header", "aside", "form", "noscript", "svg", "button"}
KEEP = {"p", "li", "h1", "h2", "h3", "blockquote", "td", "pre"}
VOID = {"br", "img", "hr", "meta", "link", "input", "source", "wbr", "area", "base", "col", "embed", "param", "track"}


class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip, self.keep, self.buf, self.blocks, self.title, self.in_title = 0, 0, [], [], "", False

    def handle_starttag(self, t, a):
        if t in VOID:
            return
        if t == "title":
            self.in_title = True
        if t in SKIP:
            self.skip += 1
        elif t in KEEP and not self.skip:
            self.keep += 1

    def handle_endtag(self, t):
        if t == "title":
            self.in_title = False
        if t in SKIP and self.skip:
            self.skip -= 1
        elif t in KEEP and self.keep and not self.skip:
            self.keep -= 1
            if not self.keep:
                s = re.sub(r"\s+", " ", "".join(self.buf)).strip()
                if len(s) > 30:
                    self.blocks.append(s)
                self.buf = []

    def handle_data(self, d):
        if self.in_title:
            self.title += d
        elif self.keep and not self.skip:
            self.buf.append(d)


def readable(html_text, words):
    p = Text()
    p.feed(html_text)
    out, n = [], 0
    for b in dict.fromkeys(p.blocks):  # drop repeated blocks, keep order
        w = b.split()
        if n + len(w) > words:
            out.append(" ".join(w[: max(0, words - n)]) + " …")
            break
        out.append(b)
        n += len(w)
    return re.sub(r"\s+", " ", p.title).strip(), "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("refs", nargs="+")
    ap.add_argument("--words", type=int, default=900)
    ap.add_argument("--record", action="store_true",
                    help="fallback only: mark URLs you opened with WebFetch as opened, without fetching")
    a = ap.parse_args()
    if a.record:
        fetched = load(work("fetched.json"), {})
        for u in a.refs:
            fetched[norm_url(u)] = u
        save(work("fetched.json"), fetched)
        print(f"recorded {len(a.refs)}")
        return
    cands = {c["id"]: c for c in load(work("candidates.json"), [])}
    fetched = load(work("fetched.json"), {})
    for ref in a.refs:
        url = cands[ref]["url"] if ref in cands else ref
        if not url.startswith("http"):
            print(f"### {ref}: unknown id", file=sys.stderr)
            continue
        try:
            title, body = readable(get(url), a.words)
        except Exception as e:
            print(f"### {ref} {url}\nFETCH FAILED ({type(e).__name__}). Do not use this source.\n")
            continue
        if len(body.split()) < 60:
            print(f"### {ref} {url}\nTOO LITTLE TEXT (likely paywall or JS page). Pick another.\n")
            continue
        fetched[norm_url(url)] = title or url
        print(f"### {ref} {url}\nTITLE: {title}\n{body}\n")
    save(work("fetched.json"), fetched)


if __name__ == "__main__":
    main()
