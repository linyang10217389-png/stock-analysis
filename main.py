"""交互式入口 — 命令行股票分析工具"""

import argparse
import sys

import pandas as pd

from config import DEFAULT_STOCK, DEFAULT_START, DEFAULT_END
from data.fetcher import get_history
from data.intraday import get_hist_min, get_intraday, get_ticks, batch_get_hist_min, split_morning_afternoon
from analysis.indicators import add_all_indicators
from analysis.pattern import detect_patterns
from strategy.signals import golden_cross_signal, macd_cross_signal, rsi_signal
from strategy.backtest import Backtest
from visualization.plot import plot_kline, plot_indicators


def cmd_info(args):
    """查看股票基本信息和技术指标"""
    print(f"\n📊 正在获取 {args.symbol} 的数据...")
    df = get_history(args.symbol, args.start or args.s, args.end or args.e)
    df = add_all_indicators(df)
    df = detect_patterns(df)

    latest = df.tail(20)
    print(f"\n{'='*60}")
    print(f"  {args.symbol} — 最近 20 个交易日")
    print(f"{'='*60}")
    cols = ["close", "volume", "ma5", "ma10", "macd_dif", "macd_dea", "rsi", "形态"]
    display_cols = [c for c in cols if c in latest.columns]
    pd.set_option("display.max_columns", 20)
    pd.set_option("display.width", 120)
    print(latest[display_cols].to_string())

    # 最近形态
    patterns = latest["形态"].dropna()
    patterns = patterns[patterns != ""]
    if not patterns.empty:
        print(f"\n🔍 最近识别到的 K 线形态：")
        for date, p in patterns.items():
            print(f"   {date.date()} → {p}")


def cmd_backtest(args):
    """运行策略回测"""
    print(f"\n📈 回测 {args.symbol}...")
    df = get_history(args.symbol, args.start or args.s, args.end or args.e)
    df = add_all_indicators(df)

    strategy_map = {
        "golden": golden_cross_signal,
        "macd": macd_cross_signal,
        "rsi": rsi_signal,
    }

    if args.strategy not in strategy_map:
        print(f"❌ 未知策略：{args.strategy}，可选：{', '.join(strategy_map.keys())}")
        return

    signals = strategy_map[args.strategy](df)
    bt = Backtest(df)
    report = bt.run(signals)

    print(f"\n{'='*60}")
    print(f"  策略回测报告 — {args.symbol}")
    print(f"{'='*60}")
    for k, v in report.items():
        print(f"  {k}: {v}")
    print(f"{'='*60}")


def cmd_plot(args):
    """绘制 K 线图"""
    print(f"\n🎨 绘制 {args.symbol} K 线图...")
    df = get_history(args.symbol, args.start or args.s, args.end or args.e)
    df = add_all_indicators(df)
    plot_kline(df, title=f"{args.symbol} K 线图")


def cmd_minute(args):
    """获取分钟数据"""
    print(f"\n⏱ 正在获取 {args.symbol} {args.period}分钟 K 线...")
    df = get_hist_min(
        symbol=args.symbol,
        period=args.period,
        start_date=args.start or args.s or "",
        end_date=args.end or args.e or "",
        adjust=args.adjust or "qfq",
    )
    if df.empty:
        print("  无数据")
        return
    print(f"  共 {len(df)} 条记录")
    print(df.tail(args.n).to_string())


def cmd_intraday(args):
    """获取当日实时分时数据"""
    print(f"\n⏱ 正在获取 {args.symbol} 当日分时数据...")
    df = get_intraday(args.symbol)
    if df.empty:
        print("  无数据（非交易时段或休市）")
        return
    print(f"  共 {len(df)} 条记录")
    pd.set_option("display.width", 120)
    print(df.tail(args.n).to_string())

    # 上下午分拆
    if args.split:
        try:
            df_idx = df.copy()
            df_idx["time"] = pd.to_datetime(df_idx["time"])
            df_idx.set_index("time", inplace=True)
            morning, afternoon = split_morning_afternoon(df_idx)
            print(f"\n  上午 {len(morning)} 条 / 下午 {len(afternoon)} 条")
        except Exception:
            pass


def main():
    parser = argparse.ArgumentParser(description="Stock Analysis — 股票分析工具箱")
    parser.add_argument("symbol", nargs="?", default=DEFAULT_STOCK, help="股票代码（默认 600519）")
    parser.add_argument("-s", "--start", help="开始日期，如 20240101")
    parser.add_argument("-e", "--end", help="结束日期，如 20250101")

    sub = parser.add_subparsers(dest="mode", help="运行模式")

    sub.add_parser("info", help="查看基本信息和技术指标")
    bt = sub.add_parser("backtest", help="策略回测")
    bt.add_argument("--strategy", default="golden", choices=["golden", "macd", "rsi"],
                    help="策略类型：golden(金叉死叉), macd(MACD金叉死叉), rsi(RSI超买超卖)")
    sub.add_parser("plot", help="绘制 K 线图")

    # 分时数据子命令
    min_cmd = sub.add_parser("minute", help="获取分钟 K 线数据")
    min_cmd.add_argument("-p", "--period", default="5", choices=["1", "5", "15", "30", "60"],
                         help="分钟级别（默认 5）")
    min_cmd.add_argument("-a", "--adjust", default="qfq", choices=["", "qfq", "hfq"],
                         help="复权方式")
    min_cmd.add_argument("-n", type=int, default=10, help="显示行数")

    intra_cmd = sub.add_parser("intraday", help="获取当日实时分时数据")
    intra_cmd.add_argument("-n", type=int, default=20, help="显示行数")
    intra_cmd.add_argument("--split", action="store_true", help="显示上下午拆分")

    args = parser.parse_args()

    if not args.mode:
        args.mode = "info"

    if args.mode == "info":
        cmd_info(args)
    elif args.mode == "backtest":
        cmd_backtest(args)
    elif args.mode == "plot":
        cmd_plot(args)
    elif args.mode == "minute":
        cmd_minute(args)
    elif args.mode == "intraday":
        cmd_intraday(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
