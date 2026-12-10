import json, os, subprocess, sys, tempfile, unittest
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
NOW = datetime.now(timezone.utc)
ISO = (NOW - timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
RFC = (NOW - timedelta(hours=3)).strftime("%a, %d %b %Y %H:%M:%S +0000")
OLD = (NOW - timedelta(days=9)).strftime("%a, %d %b %Y %H:%M:%S +0000")

RSS = f"""<rss><channel>
<item><title>Bank deploys AI agent with guardrails</title><link>https://ex.com/a?utm=x</link><pubDate>{RFC}</pubDate><description>&lt;p&gt;An enterprise agent story&lt;/p&gt;</description></item>
<item><title>Old story</title><link>https://ex.com/old</link><pubDate>{OLD}</pubDate><description>agent rag</description></item>
<item><title>Bank deploys AI agent with guardrails</title><link>https://ex.com/dup</link><pubDate>{RFC}</pubDate></item>
</channel></rss>"""
ATOM = f"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>RAG evals in practice</title>
<link rel="alternate" href="http://blog.ex/rag-evals/"/><published>{ISO}</published><summary>retrieval eval llm</summary></entry></feed>"""
ARXIV = f"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>A Paper on Agents</title><id>http://arxiv.org/abs/2612.00001v2</id>
<link href="http://arxiv.org/abs/2612.00001v2" rel="alternate"/><published>{ISO}</published><summary>We study agentic retrieval.</summary></entry></feed>"""
HN = json.dumps({"hits": [{"title": "Show HN: an MCP server", "url": "https://hn.ex/mcp", "created_at": ISO, "points": 320, "num_comments": 90, "objectID": "1"}]})


def run(*args, env=None):
    return subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, env=env)


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.fx = os.path.join(self.tmp, "fx")
        os.makedirs(self.fx)
        cfg = json.load(open(os.path.join(ROOT, "feeds.json")))
        body = {"arxiv": ARXIV, "hn": HN}
        for f in cfg["feeds"]:
            text = body.get(f["type"]) or (ATOM if f["name"] == "Simon Willison" else RSS if f["name"] == "OpenAI" else None)
            if text:
                open(os.path.join(self.fx, f["name"] + ".txt"), "w").write(text)
        self.env = {**os.environ, "DRILL_WORK": os.path.join(self.tmp, "w")}

    def test_fetch_parses_filters_dedupes(self):
        r = run("fetch.py", "--fixtures", self.fx, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.strip().splitlines()
        titles = [l.split(" | ")[4] for l in lines]
        self.assertIn("A Paper on Agents :: We study agentic retrieval.", titles)
        self.assertEqual(sum("Bank deploys" in t for t in titles), 1)  # duplicate title dropped
        self.assertFalse(any("Old story" in t for t in titles))       # older than 72 h dropped
        self.assertIn("FAIL", r.stderr)                               # missing fixture = dead feed, run continues
        c = json.load(open(os.path.join(self.tmp, "w", "candidates.json")))
        urls = {x["url"] for x in c}
        self.assertIn("https://arxiv.org/abs/2612.00001", urls)       # version and http normalised
        self.assertIn("https://ex.com/a", urls)                       # tracking query stripped

    def test_readable(self):
        import extract
        html = "<html><title>T</title><nav><p>menu menu menu menu menu menu menu</p></nav><article><p>" + "word " * 40 + "</p><p>" + "more " * 40 + "</p></article><script>x()</script></html>"
        title, body = extract.readable(html, 50)
        self.assertEqual(title, "T")
        self.assertNotIn("menu", body)
        self.assertLessEqual(len(body.split()), 52)

    def brief(self, date):
        src = {"title": "S", "url": "https://ex.com/a"}
        read = {"type": "read", "kind": "news", "dim": "design", "headline": "H", "tldr": "T", "why": "W", "say": "S", "fun": "F", "source": src, "confidence": "Certain"}
        quiz = lambda a: {"type": "quiz", "dim": "eval", "q": "Q", "options": ["a", "b", "c", "d"], "answer": a, "why": "W"}
        expl = {"type": "explain", "dim": "client", "headline": "H", "prompt": "P", "model": "M"}
        s = lambda a: {"theme": "x", "minutes": 10, "items": [read, read, quiz(a), expl]}
        return {"date": date, "title": "t", "intro": "i", "createdBy": "Daily learning task", "createdAt": "now",
                "sessions": {"morning": s(0), "afternoon": s(1), "evening": s(2)}}

    def test_validate(self):
        from common import today_ist
        w = os.path.join(self.tmp, "w")
        os.makedirs(w, exist_ok=True)
        json.dump({"https://ex.com/a": "S"}, open(os.path.join(w, "fetched.json"), "w"))
        b = self.brief(today_ist())
        p = os.path.join(self.tmp, "b.json")
        json.dump(b, open(p, "w"))
        r = run("validate.py", p, "--mode", "full", env=self.env)
        self.assertEqual(r.stdout.strip(), "OK", r.stdout)
        b["sessions"]["morning"]["items"][0]["source"]["url"] = "https://never-opened.ex"
        b["sessions"]["evening"]["items"][0] = dict(b["sessions"]["evening"]["items"][0], tldr="a — b")
        for s in b["sessions"].values():
            s["items"][2] = dict(s["items"][2], answer=1)
        json.dump(b, open(p, "w"))
        r = run("validate.py", p, "--mode", "full", env=self.env)
        self.assertEqual(r.returncode, 1)
        self.assertIn("was not opened", r.stdout)
        self.assertIn("em-dash", r.stdout)
        self.assertIn("vary the correct position", r.stdout)
        r = run("validate.py", p, "--mode", "lite", env=self.env)
        self.assertIn("sessions must be exactly ['morning']", r.stdout)


if __name__ == "__main__":
    unittest.main()
