"""Shared helpers for the Daily Drill pipeline. Standard library only."""
import json, os, re, ssl, urllib.request
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "state")
WORK = os.environ.get("DRILL_WORK", "/tmp/daily-drill")
UA = "daily-drill-fetcher/1.0 (+personal learning feed)"
IST = timezone(timedelta(hours=5, minutes=30))


def path(*p):
    return os.path.join(HERE, *p)


def work(name):
    os.makedirs(WORK, exist_ok=True)
    return os.path.join(WORK, name)


def load(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def get(url, timeout=20):
    ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE") or None)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")


def today_ist():
    """Plan date: the drill's day runs 04:00-04:00 IST."""
    now = datetime.now(IST)
    if now.hour < 4:
        now -= timedelta(days=1)
    return now.date().isoformat()


def norm_url(u):
    u = re.sub(r"[?#].*$", "", (u or "").strip())
    u = re.sub(r"^http://", "https://", u)
    u = re.sub(r"arxiv\.org/(pdf|html)/", "arxiv.org/abs/", u)
    u = re.sub(r"v\d+$", "", u) if "arxiv.org/abs/" in u else u
    return u.rstrip("/")
