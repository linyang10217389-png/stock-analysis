"""买卖信号生成"""

import pandas as pd


def golden_cross_signal(df: pd.DataFrame) -> pd.Series:
    """金叉死叉信号（MA5 × MA20）
    金叉买入（1），死叉卖出（-1）
    """
    signals = pd.Series(0, index=df.index)
    ma5 = df["close"].rolling(5).mean()
    ma20 = df["close"].rolling(20).mean()

    signals[(ma5 > ma20) & (ma5.shift(1) <= ma20.shift(1))] = 1   # 金叉
    signals[(ma5 < ma20) & (ma5.shift(1) >= ma20.shift(1))] = -1  # 死叉
    return signals


def macd_cross_signal(df: pd.DataFrame) -> pd.Series:
    """MACD 金叉死叉信号"""
    signals = pd.Series(0, index=df.index)
    signals[(df["macd_dif"] > df["macd_dea"]) & (df["macd_dif"].shift(1) <= df["macd_dea"].shift(1))] = 1
    signals[(df["macd_dif"] < df["macd_dea"]) & (df["macd_dif"].shift(1) >= df["macd_dea"].shift(1))] = -1
    return signals


def rsi_signal(df: pd.DataFrame, oversold: float = 30, overbought: float = 70) -> pd.Series:
    """RSI 超买超卖信号"""
    signals = pd.Series(0, index=df.index)
    signals[(df["rsi"] < oversold)] = 1
    signals[(df["rsi"] > overbought)] = -1
    return signals
