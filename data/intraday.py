"""
A股分时/分钟级数据获取模块

提供三种粒度的盘中数据：
1. 历史分钟K线（1/5/15/30/60分钟）— 东方财富接口
2. 当日实时分时数据 — 东方财富接口
3. 历史分笔成交数据（Tick级）— 腾讯接口
"""

import os
import pickle
from datetime import datetime, timedelta
from typing import Optional, Literal

import pandas as pd

from config import CACHE_DIR, CACHE_EXPIRE_DAYS

MINUTE_CACHE_DIR = os.path.join(CACHE_DIR, "minute")
os.makedirs(MINUTE_CACHE_DIR, exist_ok=True)


def _cache_path(symbol: str, period: str, start: str, end: str) -> str:
    safe_s = start.replace(" ", "_").replace(":", "")
    safe_e = end.replace(" ", "_").replace(":", "")
    name = f"min_{symbol}_{period}_{safe_s}_{safe_e}.pkl"
    return os.path.join(MINUTE_CACHE_DIR, name)


def _cache_valid(path: str, max_days: int = CACHE_EXPIRE_DAYS) -> bool:
    if not os.path.exists(path):
        return False
    mtime = datetime.fromtimestamp(os.path.getmtime(path))
    return datetime.now() - mtime < timedelta(days=max_days)


# ──────────────────────────────────────────────
# 1. 历史分钟 K 线
# ──────────────────────────────────────────────


def get_hist_min(
    symbol: str,
    period: Literal["1", "5", "15", "30", "60"] = "5",
    start_date: str = "",
    end_date: str = "",
    adjust: str = "qfq",
    use_cache: bool = True,
) -> pd.DataFrame:
    """
    获取 A 股历史分钟 K 线数据

    Parameters
    ----------
    symbol : str      股票代码，如 "600519"
    period : str      分钟级别：'1'/'5'/'15'/'30'/'60'
    start_date : str  开始日期 "2025-01-01 09:30:00"
    end_date : str    结束日期 "2025-12-31 15:00:00"
    adjust : str      复权方式：''(不复权) / 'qfq'(前复权) / 'hfq'(后复权)
    use_cache : bool  是否使用本地缓存

    Returns
    -------
    DataFrame with columns: 时间, 开盘, 收盘, 最高, 最低, 成交量, 成交额
    """
    end_date = end_date or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    start_date = start_date or (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d 09:30:00")

    cache = _cache_path(symbol, period, start_date, end_date)
    if use_cache and _cache_valid(cache):
        with open(cache, "rb") as f:
            return pickle.load(f)

    import akshare as ak

    df = ak.stock_zh_a_hist_min_em(
        symbol=symbol,
        period=period,
        start_date=start_date,
        end_date=end_date,
        adjust=adjust,
    )

    if df.empty:
        return df

    # 列名标准化
    col_map = {
        "时间": "time",
        "开盘": "open",
        "收盘": "close",
        "最高": "high",
        "最低": "low",
        "成交量": "volume",
        "成交额": "amount",
    }
    df.rename(columns=col_map, inplace=True)
    df["time"] = pd.to_datetime(df["time"])
    df.set_index("time", inplace=True)
    df.sort_index(inplace=True)

    if use_cache:
        with open(cache, "wb") as f:
            pickle.dump(df, f)

    return df


# ──────────────────────────────────────────────
# 2. 当日实时分时数据
# ──────────────────────────────────────────────


def get_intraday(symbol: str) -> pd.DataFrame:
    """
    获取当日实时分时数据（约每1分钟一条）

    包含：时间、价格、均价、成交量、成交额
    """
    import akshare as ak

    df = ak.stock_intraday_em(symbol=symbol)
    if df.empty:
        return df

    # 中文 → 英文
    col_map = {
        "时间": "time",
        "价格": "price",
        "均价": "avg_price",
        "成交量": "volume",
        "成交额": "amount",
    }
    df.rename(columns=col_map, inplace=True)
    return df


def get_intraday_sina(symbol: str) -> pd.DataFrame:
    """
    获取当日分时数据（新浪源，含涨跌幅）
    """
    import akshare as ak

    df = ak.stock_intraday_sina(symbol=symbol)
    if df.empty:
        return df
    return df


# ──────────────────────────────────────────────
# 3. 历史分笔成交数据（Tick）
# ──────────────────────────────────────────────


def get_ticks(symbol: str, date: str = "", retry: int = 3) -> pd.DataFrame:
    """
    获取 A 股某日分笔成交数据（Tick 级）

    Parameters
    ----------
    symbol : str    股票代码
    date : str      日期 "2025-01-15"，默认最近交易日
    retry : int     重试次数

    Returns
    -------
    分笔成交 DataFrame
    """
    import akshare as ak

    date = date or datetime.now().strftime("%Y-%m-%d")
    if date == datetime.now().strftime("%Y-%m-%d"):
        # 当日用实时接口
        try:
            df = ak.stock_zh_a_tick_tx_js(symbol=symbol)
        except Exception:
            df = pd.DataFrame()
    else:
        df = ak.stock_zh_a_tick_tx_js(symbol=symbol, date=date)

    return df


# ──────────────────────────────────────────────
# 4. 批量工具
# ──────────────────────────────────────────────


def batch_get_hist_min(
    symbols: list[str],
    period: str = "5",
    days: int = 5,
    adjust: str = "qfq",
) -> dict[str, pd.DataFrame]:
    """
    批量获取多只股票分钟数据

    Returns
    -------
    {symbol: DataFrame}
    """
    end = datetime.now()
    start = end - timedelta(days=days)
    start_str = start.strftime("%Y-%m-%d 09:30:00")
    end_str = end.strftime("%Y-%m-%d %H:%M:%S")

    result = {}
    for sym in symbols:
        try:
            df = get_hist_min(sym, period=period, start_date=start_str, end_date=end_str, adjust=adjust)
            if not df.empty:
                result[sym] = df
                print(f"  ✓ {sym}: {len(df)} 条")
            else:
                print(f"  ✗ {sym}: 无数据")
        except Exception as e:
            print(f"  ✗ {sym}: {e}")

    return result


# ──────────────────────────────────────────────
# 5. 分钟数据聚合工具
# ──────────────────────────────────────────────


def resample_minute(
    df: pd.DataFrame,
    target_period: Literal["5min", "15min", "30min", "60min", "D"] = "15min",
) -> pd.DataFrame:
    """
    将低级别分钟数据重采样为高级别（如 1min → 15min / 日线）

    Parameters
    ----------
    df : DataFrame       分钟数据（必须 index 为 datetime）
    target_period : str  目标周期, 如 '5min', '15min', '30min', '60min', 'D'

    Returns
    -------
    重采样后的 OHLCV DataFrame
    """
    resampled = df.resample(target_period).agg({
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum",
        "amount": "sum",
    })
    return resampled.dropna()


def split_morning_afternoon(df: pd.DataFrame) -> tuple:
    """
    将分钟数据拆分为上午/下午两部分

    Returns
    -------
    (morning_df, afternoon_df)
    """
    morning = df.between_time("09:30", "11:30")
    afternoon = df.between_time("13:00", "15:00")
    return morning, afternoon
