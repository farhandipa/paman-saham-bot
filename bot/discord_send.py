"""Format pesan PAMAN SAHAM dan kirim lewat Discord Webhook."""
import logging
import re
import time

import requests

from . import config

log = logging.getLogger(__name__)
LINE = "━━━━━━━━━━━━━━━━━━━━"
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
        f"🏢 EMITEN: {clean(ai['company']) or '-'}",
        f"📊 TICKER: {clean(ai['ticker']) or '-'}" + ("" if m or not ai['ticker'] else " (kode belum terverifikasi)"),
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
        clean(it["title"]),
        "",
        "📌 **RINGKASAN BERITA**",
        clean(ai["summary"] or it["summary"]),
        "",
        "💡 **ANALISIS CATALYST**",
        f"• Jenis katalis: {ai['category']}",
        f"• Potensi dampak: {clean(ai['impact_text']) or '-'}",
        f"• Horizon: {ai['horizon']} TERM",
        f"• Status: {ai['status']}",
    ]
    if ai.get("reason"):
        lines.append(f"• Alasan: {clean(ai['reason'])}")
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
        f"🔎 SUMBER BERITA: {clean(it['media'])} — <{_safe_link(it['link'])}>",
        f"🕒 WAKTU PUBLIKASI: {published.strftime('%d %b %Y %H:%M')} WITA",
        "",
        "⚠ _Informasi ini merupakan analisis berita dan bukan rekomendasi investasi. Verifikasi sumber, "
        "periksa keterbukaan informasi BEI, dan perhatikan risiko pasar._",
        "",
        "**PAMAN SAHAM | DATA • NEWS • MARKET INTELLIGENCE**",
    ]
    msg = "\n".join(lines)
    return msg[:1990]  # batas Discord 2000 karakter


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
