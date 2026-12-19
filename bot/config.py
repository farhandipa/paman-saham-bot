"""Pengaturan bot PAMAN SAHAM. Semua bisa diubah lewat environment variable."""
import os
from datetime import time, timedelta, timezone

WITA = timezone(timedelta(hours=8), "WITA")

# Jendela kirim (WITA). Pasar BEI tutup 16:00 WIB = 17:00 WITA.
START_TIME = time.fromisoformat(os.getenv("START_TIME_WITA", "09:30"))
END_TIME = time.fromisoformat(os.getenv("END_TIME_WITA", "17:00"))

MAX_NEWS_PER_RUN = int(os.getenv("MAX_NEWS_PER_RUN", "25"))
MIN_SCORE = int(os.getenv("MIN_SCORE", "50"))          # skor katalis minimum untuk dikirim
MAX_AGE_HOURS = float(os.getenv("MAX_AGE_HOURS", "18"))  # abaikan berita lebih tua dari ini

# AI (Gemini free tier). Ganti model lewat GEMINI_MODEL bila Google mengganti nama model.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_FALLBACK_MODELS = [m.strip() for m in os.getenv(
    "GEMINI_FALLBACK_MODELS", "gemini-3.5-flash,gemini-flash-lite-latest,gemini-flash-latest").split(",") if m.strip()]
AI_BATCH_SIZE = int(os.getenv("AI_BATCH_SIZE", "8"))      # berita per permintaan AI
AI_MAX_CALLS = int(os.getenv("AI_MAX_CALLS", "6"))         # batas permintaan AI per run
AI_TIME_BUDGET_SEC = float(os.getenv("AI_TIME_BUDGET_SEC", "330"))  # batas waktu analisis per run
AI_DELAY_SEC = float(os.getenv("AI_DELAY_SEC", "7"))       # jeda antar permintaan (batas RPM)

# Berita "jumbo": aksi korporasi, akuisisi, proyek/kontrak, atau ekspansi bernilai besar.
# Selalu dikirim (paling atas, dengan tanda 🚨) walau skornya di bawah MIN_SCORE.
# Batas nilai dalam Rupiah; nilai dalam mata uang asing dikonversi dengan kurs di bawah.
JUMBO_MIN_IDR = float(os.getenv("JUMBO_MIN_IDR", "1e12"))  # Rp1 triliun
USD_IDR = float(os.getenv("USD_IDR", "16500"))
FX_TO_IDR = {"IDR": 1.0, "USD": USD_IDR, "EUR": USD_IDR * 1.08, "SGD": USD_IDR * 0.74,
             "CNY": USD_IDR * 0.14, "JPY": USD_IDR * 0.0067, "AUD": USD_IDR * 0.65,
             "MYR": USD_IDR * 0.22, "HKD": USD_IDR * 0.128}

DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "")

STATE_FILE = os.getenv("STATE_FILE", "state/sent.json")
HOLIDAYS_FILE = os.getenv("HOLIDAYS_FILE", "data/holidays.json")
TICKERS_FILE = os.getenv("TICKERS_FILE", "data/indices.json")

# Sumber berita (RSS). Google News dipakai sebagai jaring luas yang mencakup
# Kontan, Bisnis, Emitennews, IDX Channel, Investor.id, dll.
GN = "https://news.google.com/rss/search?hl=id&gl=ID&ceid=ID:id&q="
RSS_FEEDS = [
    ("CNBC Indonesia", "https://www.cnbcindonesia.com/market/rss"),
    ("Antara Bursa", "https://www.antaranews.com/rss/ekonomi-bursa.xml"),
    ("Google News: corporate action", GN + "saham+(rights+issue+OR+buyback+OR+stock+split+OR+dividen+OR+akuisisi)+when:1d"),
    ("Google News: laba emiten", GN + "emiten+(laba+OR+kinerja+OR+pendapatan)+naik+when:1d"),
    ("Google News: kontrak emiten", GN + "emiten+(kontrak+baru+OR+proyek+OR+ekspansi)+when:1d"),
    ("Google News: kebijakan & komoditas", GN + "saham+(batubara+OR+nikel+OR+CPO+OR+emas+OR+regulasi)+when:1d"),
    ("Google News: aksi jumbo", GN + "(emiten+OR+tbk)+triliun+(akuisisi+OR+merger+OR+proyek+OR+kontrak+OR+rights+issue+OR+private+placement+OR+tender+offer+OR+investasi+OR+ekspansi+OR+capex+OR+smelter)+when:1d"),
    ("Google News: keterbukaan BEI", GN + "keterbukaan+informasi+BEI+emiten+when:1d"),
    ("Google News: Kontan", GN + "site:kontan.co.id+saham+when:1d"),
    ("Google News: Emitennews", GN + "site:emitennews.com+when:1d"),
    ("Google News: IDX Channel", GN + "site:idxchannel.com+saham+when:1d"),
    ("Google News: Bisnis Market", GN + "site:market.bisnis.com+when:1d"),
]
extra = os.getenv("EXTRA_RSS_FEEDS", "")  # format: "Nama|url;Nama2|url2"
for item in filter(None, extra.split(";")):
    name, _, url = item.partition("|")
    RSS_FEEDS.append((name.strip(), url.strip()))

# Kata kunci kasar untuk membuang berita non-saham sebelum dikirim ke AI (hemat kuota).
STOCK_KEYWORDS = [
    "saham", "emiten", "tbk", "bei", "ihsg", "dividen", "rights issue", "hmetd", "buyback",
    "stock split", "laba", "rugi", "kontrak", "akuisisi", "ipo", "obligasi", "rups",
    "pendapatan", "kinerja", "batubara", "nikel", "cpo", "investor", "private placement",
    "merger", "tender offer", "jumbo", "triliun", "proyek",
]
