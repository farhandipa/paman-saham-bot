"""Konfirmasi pasar dari Yahoo Finance (gratis): volume, spike, net volume, ADX, reaksi harga."""
import logging

import pandas as pd
import yfinance as yf

log = logging.getLogger(__name__)
_cache: dict[str, dict | None] = {}


def adx(df: pd.DataFrame, n: int = 14) -> float:
    high, low, close = df["High"], df["Low"], df["Close"]
    up, down = high.diff(), -low.diff()
    plus_dm = up.where((up > down) & (up > 0), 0.0)
    minus_dm = down.where((down > up) & (down > 0), 0.0)
    tr = pd.concat([high - low, (high - close.shift()).abs(), (low - close.shift()).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / n, adjust=False).mean()
    plus_di = 100 * plus_dm.ewm(alpha=1 / n, adjust=False).mean() / atr
    minus_di = 100 * minus_dm.ewm(alpha=1 / n, adjust=False).mean() / atr
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di)
    return float(dx.ewm(alpha=1 / n, adjust=False).mean().iloc[-1])


def confirm(ticker: str) -> dict | None:
    """Data hari bursa terakhir. Sebelum pasar buka, ini adalah data hari sebelumnya."""
    if not ticker:
        return None
    if ticker in _cache:
        return _cache[ticker]
    result = None
    try:
        df = yf.Ticker(f"{ticker}.JK").history(period="3mo", interval="1d", auto_adjust=False)
        df = df.dropna(subset=["Close"])
        if len(df) >= 20:
            last, prev = df.iloc[-1], df.iloc[-2]
            avg20 = df["Volume"].iloc[-21:-1].mean()
            change = (last["Close"] - prev["Close"]) / prev["Close"] * 100
            # Net volume: volume hari itu bertanda arah candle (close vs open).
            net = last["Volume"] if last["Close"] > last["Open"] else -last["Volume"] if last["Close"] < last["Open"] else 0
            result = {
                "date": df.index[-1].strftime("%d %b %Y"),
                "volume": int(last["Volume"]),
                "spike": float(last["Volume"] / avg20) if avg20 else 0.0,
                "net_volume": int(net),
                "adx": adx(df),
                "close": float(last["Close"]),
                "change_pct": float(change),
            }
    except Exception as e:
        log.warning("Data pasar %s gagal: %s", ticker, e)
    _cache[ticker] = result
    return result


def is_valid_ticker(ticker: str) -> bool:
    return confirm(ticker) is not None
