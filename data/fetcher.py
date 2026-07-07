"""股票数据获取模块"""

import os
import pickle
from datetime import datetime, timedelta
from typing import Optional

import pandas as pd

from config import CACHE_DIR, CACHE_EXPIRE_DAYS

os.makedirs(CACHE_DIR, exist_ok=True)


def _cache_path(symbol: str, start: str, end: str) -> str:
    name = f"{symbol}_{start}_{end}.pkl"
    return os.path.join(CACHE_DIR, name)


def _cache_valid(path: str) -> bool:
    if not os.path.exists(path):
        return False
    mtime = datetime.fromtimestamp(os.path.getmtime(path))
    return datetime.now() - mtime < timedelta(days=CACHE_EXPIRE_DAYS)


def get_realtime(symbol: str) -> pd.DataFrame:
    """获取 A 股实时行情"""
    import akshare as ak
    df = ak.stock_zh_a_spot_em()
    code_col = "代码"
    df = df[df[code_col] == symbol]
    return df


def get_history(
    symbol: str,
    start: str = "20240101",
    end: str = "",
    use_cache: bool = True,
) -> pd.DataFrame:
    """获取 A 股历史日 K 线数据，带本地缓存"""
    end = end or datetime.now().strftime("%Y%m%d")
    cache = _cache_path(symbol, start, end)

    if use_cache and _cache_valid(cache):
        with open(cache, "rb") as f:
            return pickle.load(f)

    import akshare as ak
    df = ak.stock_zh_a_hist(
        symbol=symbol,
        period="daily",
        start_date=start,
        end_date=end,
        adjust="qfq",  # 前复权
    )
    # 列名标准化
    df.rename(
        columns={
            "日期": "date",
            "开盘": "open",
            "收盘": "close",
            "最高": "high",
            "最低": "low",
            "成交量": "volume",
            "成交额": "amount",
            "振幅": "amplitude",
            "涨跌幅": "pct_change",
            "涨跌额": "change",
            "换手率": "turnover",
        },
        inplace=True,
    )
    df["date"] = pd.to_datetime(df["date"])
    df.set_index("date", inplace=True)
    df.sort_index(inplace=True)

    if use_cache:
        with open(cache, "wb") as f:
            pickle.dump(df, f)

    return df


def get_concept_stocks(concept: str) -> list:
    """获取指定概念板块的成分股"""
    import akshare as ak
    df = ak.stock_board_concept_cons_em(symbol=concept)
    return df["代码"].tolist()


def search_stocks(keyword: str) -> pd.DataFrame:
    """搜索股票"""
    import akshare as ak
    df = ak.stock_zh_a_spot_em()
    mask = df["代码"].str.contains(keyword) | df["名称"].str.contains(keyword)
    return df[mask]
