"""可视化模块"""

import matplotlib.pyplot as plt
import matplotlib
import mplfinance as mpf
import pandas as pd

plt.rcParams["font.sans-serif"] = ["SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def plot_kline(df: pd.DataFrame, title: str = "K 线图", save_path: str = ""):
    """绘制 K 线图 + 成交量"""
    plot_df = df[["open", "high", "low", "close", "volume"]].copy()
    plot_df.index = pd.to_datetime(df.index)

    mc = mpf.make_marketcolors(up="red", down="green", edge="inherit")
    s = mpf.make_mpf_style(marketcolors=mc, gridstyle="--", y_on_right=False)

    extra_plots = []
    if all(c in df.columns for c in ["ma5", "ma10", "ma20"]):
        extra_plots.append(
            mpf.make_addplot(df[["ma5", "ma10", "ma20"]], panel=0, width=0.7)
        )

    mpf.plot(
        plot_df,
        type="candle",
        style=s,
        title=title,
        volume=True,
        addplot=extra_plots,
        savefig=save_path or None,
        figsize=(14, 8),
        returnfig=True,
    )
    plt.show()


def plot_indicators(df: pd.DataFrame, title: str = "技术指标"):
    """绘制技术指标面板"""
    fig, axes = plt.subplots(4, 1, figsize=(14, 10), sharex=True)

    # 1. K 线 + MA
    ax1 = axes[0]
    ax1.plot(df.index, df["close"], label="Close", color="black", linewidth=1)
    for col in [c for c in df.columns if c.startswith("ma") and c != "ma5"]:
        ax1.plot(df.index, df[col], label=col.upper(), linewidth=0.8)
    ax1.set_title(title)
    ax1.legend(loc="best")
    ax1.grid(True, alpha=0.3)

    # 2. MACD
    ax2 = axes[1]
    ax2.plot(df.index, df["macd_dif"], label="DIF", color="blue")
    ax2.plot(df.index, df["macd_dea"], label="DEA", color="orange")
    ax2.bar(df.index, df["macd_bar"], label="BAR", color="gray", alpha=0.5)
    ax2.axhline(0, color="black", linewidth=0.5)
    ax2.set_title("MACD")
    ax2.legend(loc="best")
    ax2.grid(True, alpha=0.3)

    # 3. RSI
    ax3 = axes[2]
    ax3.plot(df.index, df["rsi"], label="RSI", color="purple")
    ax3.axhline(70, color="red", linestyle="--", alpha=0.5)
    ax3.axhline(30, color="green", linestyle="--", alpha=0.5)
    ax3.set_ylim(0, 100)
    ax3.set_title("RSI")
    ax3.legend(loc="best")
    ax3.grid(True, alpha=0.3)

    # 4. KDJ
    ax4 = axes[3]
    ax4.plot(df.index, df["kdj_k"], label="K", color="blue")
    ax4.plot(df.index, df["kdj_d"], label="D", color="orange")
    ax4.plot(df.index, df["kdj_j"], label="J", color="red")
    ax4.set_title("KDJ")
    ax4.legend(loc="best")
    ax4.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()
