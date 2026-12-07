"""Ambil berita terbaru dari RSS dan (bila bisa) teks lengkap artikelnya."""
import hashlib
import html
import logging
import re
from datetime import datetime, timezone, timedelta

import feedparser
import requests

from . import config

log = logging.getLogger(__name__)
UA = {"User-Agent": "Mozilla/5.0 (compatible; PamanSahamBot/1.0)"}


def _clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _norm_title(title: str) -> str:
    # Google News menambahkan " - Nama Media" di akhir judul.
    title = re.sub(r"\s+-\s+[^-]{2,40}$", "", title)
    return re.sub(r"[^a-z0-9 ]", "", title.lower()).strip()


def news_id(title: str) -> str:
    return hashlib.sha1(_norm_title(title).encode()).hexdigest()[:16]


def fetch_all() -> list[dict]:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=config.MAX_AGE_HOURS)
    items, seen = [], set()
    for source, url in config.RSS_FEEDS:
        try:
            resp = requests.get(url, headers=UA, timeout=20)
            feed = feedparser.parse(resp.content)
        except Exception as e:  # satu sumber gagal tidak menghentikan yang lain
            log.warning("Gagal ambil %s: %s", source, e)
            continue
        for e in feed.entries:
            title = _clean(e.get("title", ""))
            if not title:
                continue
            ts = e.get("published_parsed") or e.get("updated_parsed")
            published = datetime(*ts[:6], tzinfo=timezone.utc) if ts else datetime.now(timezone.utc)
            if published < cutoff:
                continue
            nid = news_id(title)
            if nid in seen:
                continue
            seen.add(nid)
            media = source
            if e.get("source") and e.source.get("title"):
                media = e.source.title
                if title.endswith(" - " + media):
                    title = title[: -len(media) - 3].strip()
            items.append({
                "id": nid,
                "title": title,
                "summary": _clean(e.get("summary", ""))[:600],
                "link": e.get("link", ""),
                "media": media,
                "published": published,
            })
        log.info("%s: total %d berita unik", source, len(items))
    items.sort(key=lambda x: x["published"], reverse=True)
    return items


def is_stock_related(item: dict) -> bool:
    text = (item["title"] + " " + item["summary"]).lower()
    return any(k in text for k in config.STOCK_KEYWORDS)


def fetch_article_text(url: str, max_chars: int = 2500) -> str:
    """Coba ambil isi artikel agar AI bisa 'membaca dengan cermat'.
    Link Google News sering berupa redirect, jadi bila gagal kita pakai ringkasan RSS."""
    if not url or "news.google.com" in url:
        return ""
    try:
        import trafilatura
        resp = requests.get(url, headers=UA, timeout=15)
        text = trafilatura.extract(resp.text) or ""
        return text[:max_chars]
    except Exception as e:
        log.debug("Gagal ambil artikel %s: %s", url, e)
        return ""
