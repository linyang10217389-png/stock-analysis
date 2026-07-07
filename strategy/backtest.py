"""策略回测引擎"""

import pandas as pd
import numpy as np

from config import BACKTEST


class Backtest:
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.capital = BACKTEST["initial_capital"]
        self.commission = BACKTEST["commission"]
        self.stamp_tax = BACKTEST["stamp_tax"]
        self.min_commission = BACKTEST["min_commission"]
        self.position = 0  # 持仓股数
        self.cash = self.capital
        self.trades = []
        self.equity_curve = []

    def _calc_commission(self, amount: float) -> float:
        fee = max(amount * self.commission, self.min_commission)
        return fee

    def buy(self, date, price, shares: int = 0):
        """买入"""
        shares = shares or int(self.cash * 0.95 / price)
        cost = shares * price
        fee = self._calc_commission(cost)
        if cost + fee > self.cash:
            return
        self.cash -= cost + fee
        self.position += shares
        self.trades.append({"date": date, "type": "BUY", "price": price, "shares": shares, "fee": fee})

    def sell(self, date, price, shares: int = 0):
        """卖出"""
        shares = shares or self.position
        if shares > self.position:
            return
        revenue = shares * price
        fee = self._calc_commission(revenue)
        tax = revenue * self.stamp_tax
        self.cash += revenue - fee - tax
        self.position -= shares
        self.trades.append({"date": date, "type": "SELL", "price": price, "shares": shares, "fee": fee + tax})

    def run(self, signals: pd.Series):
        """运行回测（信号列：1=买入，-1=卖出，0=持有）"""
        self.equity_curve = []
        for date, signal in signals.items():
            if date not in self.df.index:
                continue
            price = self.df.loc[date, "close"]
            if signal == 1 and self.position == 0:
                self.buy(date, price)
            elif signal == -1 and self.position > 0:
                self.sell(date, price)

            equity = self.cash + self.position * price
            self.equity_curve.append({"date": date, "equity": equity})

        # 最后一天清仓
        last_date = signals.index[-1]
        if self.position > 0 and last_date in self.df.index:
            self.sell(last_date, self.df.loc[last_date, "close"])

        return self.report()

    def report(self) -> dict:
        """生成回测报告"""
        equity_df = pd.DataFrame(self.equity_curve)
        if equity_df.empty:
            return {"error": "无交易记录"}

        total_return = (self.cash - self.capital) / self.capital * 100
        equity_df["return"] = equity_df["equity"].pct_change()
        sharpe = equity_df["return"].mean() / equity_df["return"].std() * np.sqrt(252) \
            if equity_df["return"].std() > 0 else 0
        max_drawdown = (equity_df["equity"] / equity_df["equity"].cummax() - 1).min() * 100

        win_trades = [t for t in self.trades if t["type"] == "SELL"]
        win_rate = 0
        if win_trades:
            buy_prices = {}
            profit_count = 0
            for t in self.trades:
                if t["type"] == "BUY":
                    buy_prices[t["date"]] = t["price"]
                elif t["type"] == "SELL":
                    for bd, bp in buy_prices.items():
                        if t["price"] > bp:
                            profit_count += 1
                        break
            win_rate = profit_count / len(win_trades) * 100

        return {
            "初始资金": f"{self.capital:,.0f}",
            "最终资金": f"{self.cash:,.0f}",
            "总收益率": f"{total_return:+.2f}%",
            "年化夏普比": f"{sharpe:.2f}",
            "最大回撤": f"{max_drawdown:.2f}%",
            "交易次数": len(self.trades),
            "胜率": f"{win_rate:.1f}%",
        }
