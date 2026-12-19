"""Format pesan PAMAN SAHAM dan kirim lewat Discord Webhook."""
import logging
import re
import time

import requests

from . import config

log = logging.getLogger(__name__)
_URL = re.compile(r"(https?://|www\.)\S+|discord(app)?\.(gg|com/invite)/\S+", re.I)
_MASKED_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")


def clean(text) -> str:
    """Teks dari berita/AI tidak tepercaya: buang link, link tersamar [teks](url),
    dan mention (@everyone, <@id>) agar tidak bisa dipakai untuk phishing atau spam ping."""
    t = _MASKED_LINK.sub(r"\1", str(text or ""))
    t = _URL.sub("[link dihapus]", t)
    t = re.sub(r"<[@#][!&]?\d+>", "", t)
    t = t.replace("@everyone", "everyone").replace("@here", "here")
    return t.strip()


def _safe_link(url: str) -> str:
    url = str(url or "").strip()
    return url if re.match(r"^https?://[^\s<>]+$", url) else "-"


SENT_ICON = {"POSITIVE": "🟢", "NEGATIVE": "🔴", "NEUTRAL": "🟡"}


def format_message(it: dict, indices: list[str] | None = None) -> str:
    """Format ringkas: sekitar 8 baris per berita."""
    ai, m = it["ai"], it.get("market")
    published = it["published"].astimezone(config.WITA)
    ticker = ai["ticker"] or "-"
    if ai["ticker"] and not m:
        ticker += " (belum terverifikasi)"
    lines = [
        f"{SENT_ICON[ai['sentiment']]} **{clean(ticker)}** · {clean(ai['company']) or '-'} | "
        f"Skor **{ai['score']}**/100 · {ai['impact']}",
        f"📰 **{clean(it['title'])}**",
        f"📌 {clean(ai['summary'] or it['summary'])}",
        f"💡 {ai['category']} · {ai['horizon']} TERM · {ai['status']}"
        + (f" — {clean(ai['impact_text'])}" if ai.get("impact_text") else ""),
    ]
    if m:
        lines.append(f"📈 Harga {m['change_pct']:+.2f}% (close {m['close']:,.0f}) · "
                     f"Vol {m['spike']:.1f}x rata² 20H · ADX {m['adx']:.0f} · data {m['date']}")
    if indices:
        lines.append(f"📂 {', '.join(indices)}")
    lines += [
        f"🔎 {clean(it['media'])} — <{_safe_link(it['link'])}> · {published.strftime('%d %b %H:%M')} WITA",
        "-# Bukan rekomendasi investasi. Cek keterbukaan informasi BEI. · PAMAN SAHAM",
    ]
    return "\n".join(lines)[:1990]  # batas Discord 2000 karakter


def jumbo_banner(it: dict) -> str:
    """Baris pembuka untuk berita jumbo (ditaruh di atas pesan biasa)."""
    from .analyze import value_text
    ai = it["ai"]
    return (f"🚨 **JUMBO {ai['deal_type']}: {value_text(ai)}** 🚨\n"
            f"> _\"{clean(ai['deal_quote'][:200])}\"_")


def send(content: str) -> bool:
    if not config.DISCORD_WEBHOOK_URL:
        print(content, "\n")
        return True
    for _ in range(3):
        try:
            r = requests.post(config.DISCORD_WEBHOOK_URL, json={"content": content,
                              "allowed_mentions": {"parse": []}}, timeout=20)
        except requests.RequestException as e:
            # Jangan cetak pesan error mentah: bisa memuat URL webhook (rahasia).
            log.error("Gagal kirim ke Discord: %s", type(e).__name__)
            return False
        if r.status_code == 429:
            time.sleep(float(r.json().get("retry_after", 2)) + 0.5)
            continue
        if r.ok:
            time.sleep(1.2)  # jaga di bawah batas rate webhook
            return True
        log.error("Discord %s: %s", r.status_code, r.text[:200])
        return False
    return False
