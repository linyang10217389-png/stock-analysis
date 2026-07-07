"""
尾盘隔日超短策略 — 通达信选股公式的 Python 实现

对标通达信日线选股公式 v2，使用 akshare 数据源，
支持每日 14:30 后自动选股，输出候选池。
"""

import pandas as pd
import numpy as np
from datetime import datetime, time

from data.fetcher import get_history
from data.intraday import get_hist_min, split_morning_afternoon


def end_of_day_picker(
    symbols: list[str],
    date: str = "",
    verbose: bool = True,
) -> pd.DataFrame:
    """
    尾盘选股：通达信公式 v2 的 Python 实现

    Parameters
    ----------
    symbols : list    股票池（可传全市场或自定义池）
    date : str        日期 "2025-01-15"，默认最近交易日
    verbose : bool    是否打印日志

    Returns
    -------
    DataFrame — 符合选股条件的股票列表，含各项指标
    """
    date = date or datetime.now().strftime("%Y%m%d")
    start = _backtrack_start(date)  # 往前拉够 60 个交易日

    candidates = []
    total = len(symbols)

    for i, sym in enumerate(symbols):
        if verbose and i % 50 == 0:
            print(f"  进度: {i}/{total}")

        try:
            df = get_history(sym, start=start, end=date, use_cache=True)
            if df.empty or len(df) < 20:
                continue

            score = _check_criteria(df, date)
            if score is not None:
                candidates.append(score)
        except Exception:
            continue

    if not candidates:
        return pd.DataFrame()

    result = pd.DataFrame(candidates)
    result.sort_values("涨幅%", ascending=False, inplace=True)
    return result


def _backtrack_start(date_str: str) -> str:
    """计算公式所需的最早回溯日期（向前推 60 个交易日 ≈ 90 自然日）"""
    from datetime import timedelta
    d = datetime.strptime(date_str, "%Y%m%d") if len(date_str) == 8 else datetime.strptime(date_str, "%Y-%m-%d")
    # 前推 90 天覆盖约 60 个交易日
    return (d - timedelta(days=90)).strftime("%Y%m%d")


def _check_criteria(df: pd.DataFrame, date_str: str) -> dict | None:
    """
    通达信公式 v2 过滤逻辑（逐条 check）

    条件：
    1. 当日涨幅 [3%, 5%]
    2. 换手率 [3%, 8%]
    3. 流通市值 [50亿, 300亿]
    4. 量比 [1.5, 4]
    5. 近20日有过涨停
    6. 距20日高点回落 < 8%
    7. 站上20日均线且均线拐头向上
    8. 排除 ST / 科创 / 北交所 / 老三板
    """
    latest = df.iloc[-1]
    prev = df.iloc[-2]

    # --- 基础计算 ---
    close = float(latest["close"])
    pre_close = float(prev["close"])

    # 当日涨幅
    zf = (close / pre_close - 1) * 100

    # 换手率（a_stock_zh_a_hist 已有换手率列）
    hs = float(latest.get("turnover", 0))

    # 流通市值 = 流通股本 × 现价 / 1e8 → 亿
    # 没有直接数据时用成交额/换手率估算
    amount = float(latest.get("amount", 0))
    ltgs = amount / (hs / 100) / 1e8 if hs > 0 else 0

    # 量比 = 当日量 / 5日均量
    vol = float(latest["volume"])
    avg_vol = float(df["volume"].tail(6).head(5).mean())
    lb = vol / avg_vol if avg_vol > 0 else 0

    # --- 条件过滤 ---
    # 条件 1: 涨幅 [3%, 5%]
    if not (3 <= zf <= 5):
        return None

    # 条件 2: 换手率 [3%, 8%]
    if not (3 <= hs <= 8):
        return None

    # 条件 3: 流通市值 [50亿, 300亿]
    if not (50 <= ltgs <= 300):
        return None

    # 条件 4: 量比 [1.5, 4]
    if not (1.5 <= lb <= 4):
        return None

    # 条件 5: 近 20 日有过涨停
    recent = df.tail(21).iloc[:-1]  # 不包含当日
    zt_count = 0
    for i in range(len(recent)):
        r = recent.iloc[i]
        if r["close"] >= r["open"] * 1.098:
            zt_count += 1
    if zt_count == 0:
        return None

    # 条件 6: 距20日高点回落 < 8%
    hh20 = float(df["high"].tail(20).max())
    gap = (hh20 - close) / hh20 * 100
    if not (0 <= gap < 8):
        return None

    # 条件 7: C > MA20 AND MA20 > REF(MA20,1)
    ma20 = float(df["close"].tail(20).mean())
    if len(df) >= 21:
        prev_20 = df.iloc[-21:-1]
        prev_ma20 = float(prev_20["close"].tail(20).mean())
    else:
        prev_ma20 = ma20
    if not (close > ma20 and ma20 > prev_ma20):
        return None

    # 条件 8: 排除 ST / 科创 / 北交所 / 老三板（已由上层过滤）

    # 通过所有条件
    return {
        "代码": df.index[-1].strftime("%Y-%m-%d") if hasattr(df.index[-1], "strftime") else str(df.index[-1]),
        "涨幅%": round(zf, 2),
        "换手率%": round(hs, 2),
        "流通市值(亿)": round(ltgs, 1),
        "量比": round(lb, 2),
        "涨停次数": zt_count,
        "距高点回落%": round(gap, 2),
    }


def filter_by_market_sentiment(
    candidates: pd.DataFrame,
    limit_up_count: int,
    min_limit_up: int = 30,
) -> pd.DataFrame:
    """
    手动辅助：根据全市场涨停家数过滤
    涨停家数 < 30 → 空仓
    """
    if limit_up_count < min_limit_up:
        print(f"⚠ 市场情绪偏弱：涨停仅 {limit_up_count} 家（< {min_limit_up}），建议空仓")
        return pd.DataFrame()
    print(f"✓ 市场情绪正常：涨停 {limit_up_count} 家")
    return candidates


# ============================================================
# 盘后复盘工具
# ============================================================


def daily_trade_log():
    """
    生成每日模拟交易记录表的 Markdown 模板
    """
    today = datetime.now().strftime("%Y-%m-%d")
    print(f"# 尾盘策略 — 每日记录  ({today})")
    print()
    print("| 代码/名称 | 买入价 | 卖出价 | 盈亏% | 成本% | 净盈亏% | 涨停家数 | 大盘趋势 | 备注 |")
    print("|---|---|---|---|---|---|---|---|---|")
    print(f"| | | | | | 0.25 | | | |")
    print()
    print("---")
    print("**盘后统计**：总笔数 | 胜率 | 平均盈/亏 | 盈亏比 | 最大回撤 | 总收益率")


if __name__ == "__main__":
    # 用法示例：对自定义池选股
    pool = ["600519", "000858", "300750", "601318", "600036"]
    result = end_of_day_picker(pool)
    if not result.empty:
        print(result.to_string(index=False))
    else:
        print("今日无符合条件的个股")
