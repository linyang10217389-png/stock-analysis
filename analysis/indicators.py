"""技术指标计算模块"""

import pandas as pd
import numpy as np


def ma(df: pd.DataFrame, periods: list[int] = None) -> pd.DataFrame:
    """移动平均线"""
    periods = periods or [5, 10, 20, 60]
    for p in periods:
        df[f"ma{p}"] = df["close"].rolling(window=p).mean()
    return df


def macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """MACD 指标"""
    ema_fast = df["close"].ewm(span=fast, adjust=False).mean()
    ema_slow = df["close"].ewm(span=slow, adjust=False).mean()
    df["macd_dif"] = ema_fast - ema_slow
    df["macd_dea"] = df["macd_dif"].ewm(span=signal, adjust=False).mean()
    df["macd_bar"] = 2 * (df["macd_dif"] - df["macd_dea"])
    return df


def rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """RSI 指标"""
    delta = df["close"].diff()
    gain = delta.where(delta > 0, 0).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    df["rsi"] = 100 - (100 / (1 + rs))
    return df


def kdj(df: pd.DataFrame, k_period: int = 9, d_period: int = 3) -> pd.DataFrame:
    """KDJ 指标"""
    low_min = df["low"].rolling(window=k_period).min()
    high_max = df["high"].rolling(window=k_period).max()
    rsv = (df["close"] - low_min) / (high_max - low_min) * 100

    df["kdj_k"] = rsv.ewm(alpha=1 / d_period, adjust=False).mean()
    df["kdj_d"] = df["kdj_k"].ewm(alpha=1 / d_period, adjust=False).mean()
    df["kdj_j"] = 3 * df["kdj_k"] - 2 * df["kdj_d"]
    return df


def bollinger(df: pd.DataFrame, period: int = 20, std: int = 2) -> pd.DataFrame:
    """布林带"""
    df["boll_mid"] = df["close"].rolling(window=period).mean()
    std_val = df["close"].rolling(window=period).std()
    df["boll_up"] = df["boll_mid"] + std * std_val
    df["boll_dn"] = df["boll_mid"] - std * std_val
    df["boll_width"] = df["boll_up"] - df["boll_dn"]
    return df


def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """一键添加所有常用技术指标"""
    df = ma(df)
    df = macd(df)
    df = rsi(df)
    df = kdj(df)
    df = bollinger(df)
    return df
