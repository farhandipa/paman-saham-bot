"""Satu kali run: ambil berita -> analisis AI -> konfirmasi pasar -> kirim berita positif ke Discord.

Dijalankan tiap 10 menit (cron-job.org memicu GitHub Actions).
  python -m bot.main            # run normal (cek jam pasar)
  python -m bot.main --force    # abaikan jam pasar (untuk tes)
  python -m bot.main --dry-run  # tidak kirim ke Discord, cetak ke layar
"""
import argparse
import json
import logging
import os
import sys
from datetime import datetime, timezone

from . import analyze, config, discord_send, market, news

log = logging.getLogger("paman-saham")


def in_window(now: datetime) -> tuple[bool, str]:
    local = now.astimezone(config.WITA)
    if local.weekday() >= 5:
        return False, "akhir pekan"
    try:
        with open(config.HOLIDAYS_FILE) as f:
            holidays = set(json.load(f)["dates"])
        if local.strftime("%Y-%m-%d") in holidays:
            return False, "libur bursa"
    except FileNotFoundError:
        pass
    if not (config.START_TIME <= local.time() <= config.END_TIME):
        return False, f"di luar jam {config.START_TIME:%H:%M}-{config.END_TIME:%H:%M} WITA"
    return True, ""


def load_state() -> dict:
    try:
        with open(config.STATE_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"seen": {}}


def save_state(state: dict) -> None:
    # Simpan 3 hari terakhir saja.
    cutoff = datetime.now(timezone.utc).timestamp() - 3 * 86400
    state["seen"] = {k: v for k, v in state["seen"].items() if v >= cutoff}
    os.makedirs(os.path.dirname(config.STATE_FILE) or ".", exist_ok=True)
    with open(config.STATE_FILE, "w") as f:
        json.dump(state, f)


def load_indices() -> dict[str, list[str]]:
    try:
        with open(config.TICKERS_FILE) as f:
            data = json.load(f)
    except FileNotFoundError:
        return {}
    out: dict[str, list[str]] = {}
    for idx_name, tickers in data.get("indices", {}).items():
        for t in tickers:
            out.setdefault(t.upper(), []).append(idx_name)
    return out


def run(force: bool, dry_run: bool) -> int:
    now = datetime.now(timezone.utc)
    ok, why = in_window(now)
    if not ok and not force:
        log.info("Tidak kirim: %s", why)
        return 0
    if dry_run:
        config.DISCORD_WEBHOOK_URL = ""
    elif not config.DISCORD_WEBHOOK_URL and not force:
        log.warning("DISCORD_WEBHOOK_URL belum diisi: run dilewati")
        return 0

    state = load_state()
    items = [it for it in news.fetch_all() if it["id"] not in state["seen"]]
    items = [it for it in items if news.is_stock_related(it)]
    log.info("%d berita baru terkait saham", len(items))
    if not items:
        return 0

    for it in items[: config.AI_BATCH_SIZE * config.AI_MAX_CALLS]:
        it["body"] = news.fetch_article_text(it["link"])
    analyzed = analyze.analyze_batch(items[: config.AI_BATCH_SIZE * config.AI_MAX_CALLS])
    stamp = now.timestamp()
    for it in analyzed:  # tandai sudah dianalisis, positif atau tidak, agar tidak dinilai ulang
        state["seen"][it["id"]] = stamp

    # Berita jumbo (aksi korporasi/akuisisi/proyek bernilai besar) selalu dikirim, apa pun
    # sentimennya, agar tidak terlewat. Sisanya: berita positif dengan skor cukup.
    picks = [it for it in analyzed if it["ai"]["relevant"] and (
        it["ai"]["jumbo"] or (it["ai"]["sentiment"] == "POSITIVE" and it["ai"]["score"] >= config.MIN_SCORE))]
    picks.sort(key=lambda it: (it["ai"]["jumbo"], it["ai"]["score"]), reverse=True)
    picks = picks[: config.MAX_NEWS_PER_RUN]

    index_map = load_indices()
    sent = 0
    for it in picks:
        it["market"] = market.confirm(it["ai"]["ticker"])
        msg = discord_send.format_message(it, index_map.get(it["ai"]["ticker"]))
        if it["ai"]["jumbo"]:
            msg = (discord_send.jumbo_banner(it) + "\n" + msg)[:1990]
        if discord_send.send(msg):
            sent += 1
    if config.DISCORD_WEBHOOK_URL:  # tes tanpa Discord tidak menandai berita sebagai terkirim
        save_state(state)
    log.info("Selesai: %d dianalisis, %d dikirim (%d jumbo)", len(analyzed), sent,
             sum(it["ai"]["jumbo"] for it in picks))
    return 0


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    p = argparse.ArgumentParser()
    p.add_argument("--force", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    sys.exit(run(a.force, a.dry_run))


if __name__ == "__main__":
    main()
