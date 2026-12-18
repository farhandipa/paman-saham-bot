"""Format pesan PAMAN SAHAM dan kirim lewat Discord Webhook."""
import logging
import time

import requests

from . import config

log = logging.getLogger(__name__)
SENT_ICON = {"POSITIVE": "🟢", "NEGATIVE": "🔴", "NEUTRAL": "🟡"}


def format_message(it: dict, indices: list[str] | None = None) -> str:
    """Format ringkas: sekitar 8 baris per berita."""
    ai, m = it["ai"], it.get("market")
    published = it["published"].astimezone(config.WITA)
    ticker = ai["ticker"] or "-"
    if ai["ticker"] and not m:
        ticker += " (belum terverifikasi)"
    lines = [
        f"{SENT_ICON[ai['sentiment']]} **{ticker}** · {ai['company'] or '-'} | "
        f"Skor **{ai['score']}**/100 · {ai['impact']}",
        f"📰 **{it['title']}**",
        f"📌 {ai['summary'] or it['summary']}",
        f"💡 {ai['category']} · {ai['horizon']} TERM · {ai['status']}"
        + (f" — {ai['impact_text']}" if ai.get("impact_text") else ""),
    ]
    if m:
        lines.append(f"📈 Harga {m['change_pct']:+.2f}% (close {m['close']:,.0f}) · "
                     f"Vol {m['spike']:.1f}x rata² 20H · ADX {m['adx']:.0f} · data {m['date']}")
    if indices:
        lines.append(f"📂 {', '.join(indices)}")
    lines += [
        f"🔎 [{it['media']}](<{it['link']}>) · {published.strftime('%d %b %H:%M')} WITA",
        "-# Bukan rekomendasi investasi. Cek keterbukaan informasi BEI. · PAMAN SAHAM",
    ]
    return "\n".join(lines)[:1990]  # batas Discord 2000 karakter


def send(content: str) -> bool:
    if not config.DISCORD_WEBHOOK_URL:
        print(content, "\n")
        return True
    for _ in range(3):
        r = requests.post(config.DISCORD_WEBHOOK_URL, json={"content": content,
                          "allowed_mentions": {"parse": []}}, timeout=20)
        if r.status_code == 429:
            time.sleep(float(r.json().get("retry_after", 2)) + 0.5)
            continue
        if r.ok:
            time.sleep(1.2)  # jaga di bawah batas rate webhook
            return True
        log.error("Discord %s: %s", r.status_code, r.text[:200])
        return False
    return False
