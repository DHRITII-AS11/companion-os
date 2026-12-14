"""Allowlisted public technology feeds with bounded parsing, canonical deduplication and ranking."""
from __future__ import annotations

from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlparse, urlsplit, urlunsplit, parse_qsl, urlencode

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Resource


FEEDS = [
    {"name": "GitHub Blog", "url": "https://blog.github.com/feed/", "hosts": {"blog.github.com", "github.blog", "github.com"}},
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
TRACKING_QUERY_KEYS = {"fbclid", "gclid", "mc_cid", "mc_eid", "ref", "source"}


def _text(node, path: str) -> str:
    found = node.find(path)
    if found is None:
        atom_path = path if path.startswith("{") else "{http://www.w3.org/2005/Atom}" + path
        found = node.find(atom_path)
    if found is None:
        return ""
    return re.sub(r"\s+", " ", "".join(found.itertext())).strip()[:3000]


def _date(value: str) -> str | None:
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        try:
            normalized = value.strip().replace("Z", "+00:00")
            parsed = datetime.fromisoformat(normalized)
        except (TypeError, ValueError, OverflowError):
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat()


def _canonical_url(value: str) -> str | None:
    try:
        parsed = urlsplit(value)
        if parsed.scheme.lower() != "https" or not parsed.hostname or parsed.username or parsed.password:
            return None
        if parsed.port not in (None, 443):
            return None
        host = parsed.hostname.lower()
        path = re.sub(r"/{2,}", "/", parsed.path or "/")
        if path != "/":
            path = path.rstrip("/")
        query = [
            (key, val) for key, val in parse_qsl(parsed.query, keep_blank_values=True)
            if key.casefold() not in TRACKING_QUERY_KEYS and not key.casefold().startswith("utm_")
        ]
        query.sort(key=lambda pair: (pair[0].casefold(), pair[1]))
        return urlunsplit(("https", host, path, urlencode(query, doseq=True), ""))
    except (ValueError, TypeError):
        return None


def _safe_link(value: str, hosts: set[str]) -> str | None:
    canonical = _canonical_url(value)
    if not canonical:
        return None
    try:
        parsed = urlparse(canonical)
        if parsed.hostname not in hosts:
            return None
        return canonical[:2048]
    except ValueError:
        return None


def _item_time(item: dict) -> datetime | None:
    value = item.get("published_at")
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def _freshness_label(published: datetime | None, now: datetime) -> str:
    if published is None or published > now + timedelta(hours=6):
        return "undated"
    age = max(0.0, (now - published).total_seconds())
    if age <= 7 * 86400:
        return "fresh"
    if age <= 30 * 86400:
        return "recent"
    return "older"


TOPIC_RULES = {
    "programming": ("python", "javascript", "typescript", "programming", "developer", "software", "code", "github"),
    "ai_ml": ("artificial intelligence", "machine learning", " ai ", "llm", "model", "neural", "inference"),
    "cybersecurity": ("security", "vulnerability", "cve", "exploit", "privacy", "encryption"),
    "cloud_devops": ("docker", "kubernetes", "cloud", "devops", "container", "deployment", "ci/cd"),
    "web_platform": ("browser", "web", "mozilla", "frontend", "api", "html", "css"),
    "career_industry": ("career", "hiring", "jobs", "startup", "industry", "engineering"),
}


def classify_topics(title: str, summary: str) -> list[str]:
    """Return transparent keyword-based feed topics; this is categorization, not fact verification."""
    text = f" {title} {summary} ".casefold()
    return [topic for topic, terms in TOPIC_RULES.items() if any(term in text for term in terms)] or ["technology"]


def rank_and_dedupe(items: list[dict], now: datetime | None = None) -> list[dict]:
    """Deduplicate canonical URLs, merge source attribution and rank by publication recency."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    unique: dict[str, dict] = {}
    for original in items:
        item = dict(original)
        canonical = _canonical_url(item.get("url", ""))
        if not canonical:
            continue
        item["url"] = canonical
        published = _item_time(item)
        item["freshness"] = _freshness_label(published, current)
        item["topics"] = classify_topics(str(item.get("title", "")), str(item.get("summary", "")))
        item["verification_status"] = "source-not-independently-verified"
        key = canonical
        existing = unique.get(key)
        if existing is None:
            item["also_reported_by"] = []
            unique[key] = item
            continue
        sources = set(existing.get("also_reported_by", []))
        if existing.get("source"):
            sources.add(existing["source"])
        if item.get("source"):
            sources.add(item["source"])
        existing_time = _item_time(existing)
        candidate_better = (
            (published is not None and (existing_time is None or published > existing_time))
            or len(item.get("summary", "")) > len(existing.get("summary", ""))
        )
        if candidate_better:
            item["also_reported_by"] = sorted(sources - {item.get("source")})
            unique[key] = item
        else:
            existing["also_reported_by"] = sorted(sources - {existing.get("source")})
    ranked = list(unique.values())
    ranked.sort(key=lambda item: (
        _item_time(item) is not None and _item_time(item) <= current + timedelta(hours=6),
        _item_time(item).timestamp() if _item_time(item) and _item_time(item) <= current + timedelta(hours=6) else 0,
    ), reverse=True)
    return ranked[:50]


def fetch_feed(feed: dict) -> list[dict]:
    # Stream the response so a misconfigured allowlisted source cannot allocate an
    # unbounded body before the size guard is evaluated.
    chunks: list[bytes] = []
    total_bytes = 0
    with httpx.stream(
        "GET",
        feed["url"],
        headers={
            "User-Agent": "CompanionOS-TechnologyIntelligence/1.0",
            "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml",
        },
        timeout=10,
        follow_redirects=False,
    ) as response:
        response.raise_for_status()
        if response.url.host not in feed["hosts"]:
            raise ValueError("Feed redirected outside its allowlisted host set.")
        for chunk in response.iter_bytes():
            if not chunk:
                continue
            total_bytes += len(chunk)
            if total_bytes > MAX_FEED_BYTES:
                raise ValueError("Feed response exceeds the configured size limit.")
            chunks.append(chunk)
    raw = b"".join(chunks)
    # Public RSS/Atom feeds do not need DTDs or custom entities. Reject them to
    # avoid entity-expansion attacks before parsing with the standard XML parser.
    upper_raw = raw.upper()
    if b"<!DOCTYPE" in upper_raw or b"<!ENTITY" in upper_raw:
        raise ValueError("Feed DTD and custom entity declarations are not supported.")
    root = ET.fromstring(raw)
    items = root.findall(".//item")
    if not items:
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        items = root.findall(".//atom:entry", ns)
    result = []
    retrieved = datetime.now(timezone.utc).isoformat()
    for item in items[:MAX_ITEMS_PER_FEED]:
        title = _text(item, "title")
        summary = _text(item, "description") or _text(item, "summary") or _text(item, "content")
        link = _text(item, "link")
        if not link:
            link_node = item.find("{http://www.w3.org/2005/Atom}link")
            link = link_node.attrib.get("href", "") if link_node is not None else ""
        link = _safe_link(link, feed["hosts"])
        if not title or not link:
            continue
        published = _text(item, "pubDate") or _text(item, "published") or _text(item, "updated")
        result.append({
            "title": title[:300],
            "summary": summary,
            "url": link,
            "source": feed["name"],
            "published_at": _date(published),
            "retrieved_at": retrieved,
            "source_status": "live-feed",
            "verification_status": "source-not-independently-verified",
        })
    return rank_and_dedupe(result)


def technology_intelligence(db: Session, refresh: bool = False) -> dict:
    cached = db.scalars(
        select(Resource)
        .where(Resource.resource_type == "intel_item")
        .order_by(Resource.updated_at.desc())
        .limit(100)
    ).all()
    now = datetime.now(timezone.utc)
    fresh = bool(cached) and all(
        (now - (row.updated_at.replace(tzinfo=timezone.utc) if row.updated_at.tzinfo is None else row.updated_at))
        < timedelta(minutes=CACHE_MINUTES)
        for row in cached[:2]
    )
    if fresh and not refresh:
        return {"items": rank_and_dedupe([row.payload for row in cached], now), "cache": "fresh", "errors": []}
    items, errors = [], []
    for feed in FEEDS:
        try:
            items.extend(fetch_feed(feed))
        except (httpx.HTTPError, ET.ParseError, ValueError) as exc:
            errors.append({"source": feed["name"], "error": type(exc).__name__})
    if items:
        existing_by_url = {}
        for row in cached:
            canonical = _canonical_url((row.payload or {}).get("url", ""))
            if canonical:
                existing_by_url[canonical] = row
        for item in rank_and_dedupe(items, now):
            existing = existing_by_url.get(item["url"])
            if existing:
                existing.title = item["title"]
                existing.payload = item
            else:
                db.add(Resource(resource_type="intel_item", title=item["title"], payload=item))
        db.commit()
        latest = db.scalars(
            select(Resource)
            .where(Resource.resource_type == "intel_item")
            .order_by(Resource.updated_at.desc())
            .limit(100)
        ).all()
        return {"items": rank_and_dedupe([row.payload for row in latest], now), "cache": "refreshed", "errors": errors}
    return {
        "items": rank_and_dedupe([row.payload for row in cached], now),
        "cache": "stale-fallback" if cached else "empty",
        "errors": errors,
    }
