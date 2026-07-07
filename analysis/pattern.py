"""K 线形态识别模块"""

import pandas as pd


def is_doji(df: pd.DataFrame, idx: int = -1) -> bool:
    """十字星：开盘收盘价几乎相等"""
    row = df.iloc[idx]
    body = abs(row["close"] - row["open"])
    rng = row["high"] - row["low"]
    return rng > 0 and body / rng < 0.1


def is_hammer(df: pd.DataFrame, idx: int = -1) -> bool:
    """锤子线 / 吊颈线：下影线长，上影线短或无"""
    row = df.iloc[idx]
    body = abs(row["close"] - row["open"])
    lower = min(row["open"], row["close"]) - row["low"]
    upper = row["high"] - max(row["open"], row["close"])
    return lower >= 2 * body and upper <= body * 0.3


def is_engulfing(df: pd.DataFrame, idx: int = -1) -> bool:
    """吞没形态：当前 K 线实体完全包含前一根 K 线实体"""
    if len(df) < 2:
        return False
    cur = df.iloc[idx]
    prev = df.iloc[idx - 1]
    cur_body = abs(cur["close"] - cur["open"])
    prev_body = abs(prev["close"] - prev["open"])
    cur_low = min(cur["close"], cur["open"])
    cur_high = max(cur["close"], cur["open"])
    prev_low = min(prev["close"], prev["open"])
    prev_high = max(prev["close"], prev["open"])
    return cur_body > prev_body and cur_low < prev_low and cur_high > prev_high


def detect_patterns(df: pd.DataFrame) -> pd.DataFrame:
    """检测所有形态，返回标记 DataFrame"""
    df = df.copy()
    patterns = []
    for i in range(len(df)):
        tags = []
        if i >= 1 and is_engulfing(df, i):
            tags.append("吞没形态")
        if is_doji(df, i):
            tags.append("十字星")
        if is_hammer(df, i):
            tags.append("锤子线")
        patterns.append(", ".join(tags) if tags else "")
    df["形态"] = patterns
    return df
