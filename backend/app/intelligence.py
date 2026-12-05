"""Allowlisted public technology feeds with bounded fetch, parsing and local caching."""
from __future__ import annotations
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Resource

FEEDS = [
    {"name": "GitHub Blog", "url": "https://github.blog/feed/", "hosts": {"github.blog", "github.com"}},
    {"name": "Python Insider", "url": "https://blog.python.org/feeds/posts/default?alt=rss", "hosts": {"blog.python.org", "python.org"}},
    {"name": "Mozilla Hacks", "url": "https://hacks.mozilla.org/feed/", "hosts": {"hacks.mozilla.org"}},
    {"name": "Microsoft DevBlogs", "url": "https://devblogs.microsoft.com/feed/", "hosts": {"devblogs.microsoft.com"}},
    {"name": "Docker Blog", "url": "https://www.docker.com/blog/feed/", "hosts": {"www.docker.com", "docker.com"}},
    {"name": "NVIDIA Developer Blog", "url": "https://developer.nvidia.com/blog/feed/", "hosts": {"developer.nvidia.com"}},
    {"name": "Google Developers Blog", "url": "https://developers.googleblog.com/feeds/posts/default?alt=rss", "hosts": {"developers.googleblog.com"}},
]
CACHE_MINUTES = 30
MAX_ITEMS_PER_FEED = 12
MAX_FEED_BYTES = 2_000_000

def _text(node, path: str) -> str:
    found = node.find(path)
    if found is None:
        atom_path = path if path.startswith("{") else "{http://www.w3.org/2005/Atom}" + path
        found = node.find(atom_path)
    if found is None: return ""
    return re.sub(r"\s+", " ", "".join(found.itertext())).strip()[:3000]

def _date(value: str) -> str | None:
    if not value: return None
    try:
        parsed = parsedate_to_datetime(value)
        if parsed.tzinfo is None: parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).isoformat()
    except (TypeError, ValueError, OverflowError): return None

def _safe_link(value: str, hosts: set[str]) -> str | None:
    try:
        parsed = urlparse(value)
        if parsed.scheme != "https" or not parsed.hostname or parsed.hostname.lower() not in hosts: return None
        return value[:2048]
    except ValueError: return None

def fetch_feed(feed: dict) -> list[dict]:
    response = httpx.get(feed["url"], headers={"User-Agent": "CompanionOS-TechnologyIntelligence/1.0", "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"}, timeout=10, follow_redirects=False)
    response.raise_for_status()
    if response.url.host not in feed["hosts"]:
        raise ValueError("Feed redirected outside its allowlisted host set.")
    if len(response.content) > MAX_FEED_BYTES:
        raise ValueError("Feed response exceeds the configured size limit.")
    root = ET.fromstring(response.content)
    items = root.findall(".//item")
    if not items:
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        items = root.findall(".//atom:entry", ns)
    result = []
    for item in items[:MAX_ITEMS_PER_FEED]:
        title = _text(item, "title")
        summary = _text(item, "description") or _text(item, "summary") or _text(item, "content")
        link = _text(item, "link")
        if not link:
            link_node = item.find("{http://www.w3.org/2005/Atom}link")
            link = link_node.attrib.get("href", "") if link_node is not None else ""
        link = _safe_link(link, feed["hosts"])
        if not title or not link: continue
        published = _text(item, "pubDate") or _text(item, "published") or _text(item, "updated")
        result.append({"title": title[:300], "summary": summary, "url": link, "source": feed["name"], "published_at": _date(published), "retrieved_at": datetime.now(timezone.utc).isoformat(), "source_status": "live-feed"})
    return result

def technology_intelligence(db: Session, refresh: bool = False) -> dict:
    cached = db.scalars(select(Resource).where(Resource.resource_type == "intel_item").order_by(Resource.updated_at.desc()).limit(50)).all()
    now = datetime.now(timezone.utc)
    fresh = bool(cached) and all((now - (row.updated_at.replace(tzinfo=timezone.utc) if row.updated_at.tzinfo is None else row.updated_at)) < timedelta(minutes=CACHE_MINUTES) for row in cached[:2])
    if fresh and not refresh:
        return {"items": [row.payload for row in cached], "cache": "fresh", "errors": []}
    items, errors = [], []
    for feed in FEEDS:
        try: items.extend(fetch_feed(feed))
        except (httpx.HTTPError, ET.ParseError, ValueError) as exc: errors.append({"source": feed["name"], "error": type(exc).__name__})
    if items:
        existing_by_url = {row.payload.get("url"): row for row in cached}
        for item in items:
            existing = existing_by_url.get(item["url"])
            if existing:
                existing.title = item["title"]; existing.payload = item
            else:
                db.add(Resource(resource_type="intel_item", title=item["title"], payload=item))
        db.commit()
        latest = db.scalars(select(Resource).where(Resource.resource_type == "intel_item").order_by(Resource.updated_at.desc()).limit(50)).all()
        return {"items": [row.payload for row in latest], "cache": "refreshed", "errors": errors}
    return {"items": [row.payload for row in cached], "cache": "stale-fallback" if cached else "empty", "errors": errors}
