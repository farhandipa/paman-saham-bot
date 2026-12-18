"""Format pesan PAMAN SAHAM dan kirim lewat Discord Webhook."""
import logging
import time

import requests

from . import config

log = logging.getLogger(__name__)
LINE = "━━━━━━━━━━━━━━━━━━━━"
SENT_ICON = {"POSITIVE": "🟢", "NEGATIVE": "🔴", "NEUTRAL": "🟡"}


def _num(n: int) -> str:
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(n) >= div:
            return f"{n / div:.2f}{suf}"
    return str(n)


def format_message(it: dict, indices: list[str] | None = None) -> str:
    ai, m = it["ai"], it.get("market")
    published = it["published"].astimezone(config.WITA)
    lines = [
        "📰 **PAMAN SAHAM | NEWS CATALYST ALERT**",
        LINE,
        f"🏢 EMITEN: {ai['company'] or '-'}",
        f"📊 TICKER: {ai['ticker'] or '-'}" + ("" if m or not ai['ticker'] else " (kode belum terverifikasi)"),
    ]
    if indices:
        lines.append(f"📂 INDEKS: {', '.join(indices)}")
    lines += [
        f"📅 TANGGAL: {published.strftime('%d %b %Y')}",
        "",
        f"{SENT_ICON[ai['sentiment']]} SENTIMEN: {ai['sentiment']}",
        f"🔥 IMPACT: {ai['impact']}",
        f"🎯 CATALYST SCORE: {ai['score']}/100",
        LINE,
        "📰 **HEADLINE**",
        it["title"],
        "",
        "📌 **RINGKASAN BERITA**",
        ai["summary"] or it["summary"],
        "",
        "💡 **ANALISIS CATALYST**",
        f"• Jenis katalis: {ai['category']}",
        f"• Potensi dampak: {ai['impact_text'] or '-'}",
        f"• Horizon: {ai['horizon']} TERM",
        f"• Status: {ai['status']}",
    ]
    if ai.get("reason"):
        lines.append(f"• Alasan: {ai['reason']}")
    lines.append(LINE)
    if m:
        price = "NAIK" if m["change_pct"] > 0.1 else "TURUN" if m["change_pct"] < -0.1 else "FLAT"
        lines += [
            f"📈 **MARKET CONFIRMATION** (data {m['date']})",
            f"• Daily Volume: {_num(m['volume'])} lembar",
            f"• Volume Spike: {m['spike']:.2f}x rata-rata 20 hari",
            f"• Net Volume: {'POSITIF' if m['net_volume'] > 0 else 'NEGATIF' if m['net_volume'] < 0 else 'NETRAL'} ({_num(m['net_volume'])})",
            f"• ADX: {m['adx']:.1f}",
            f"• Price Reaction: {price} ({m['change_pct']:+.2f}%, close {m['close']:,.0f})",
        ]
    else:
        lines.append("📈 **MARKET CONFIRMATION**: data tidak tersedia")
    lines += [
        f"🔎 SUMBER BERITA: {it['media']} — <{it['link']}>",
        f"🕒 WAKTU PUBLIKASI: {published.strftime('%d %b %Y %H:%M')} WITA",
        "",
        "⚠ _Informasi ini merupakan analisis berita dan bukan rekomendasi investasi. Verifikasi sumber, "
        "periksa keterbukaan informasi BEI, dan perhatikan risiko pasar._",
        "",
        "**PAMAN SAHAM | DATA • NEWS • MARKET INTELLIGENCE**",
    ]
    msg = "\n".join(lines)
    return msg[:1990]  # batas Discord 2000 karakter


def jumbo_banner(it: dict) -> str:
    """Baris pembuka untuk berita jumbo (ditaruh di atas pesan biasa)."""
    from .analyze import value_text
    ai = it["ai"]
    return (f"🚨 **JUMBO {ai['deal_type']}: {value_text(ai)}** 🚨\n"
            f"> _\"{ai['deal_quote'][:200]}\"_")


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
