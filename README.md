# Stock Analysis — 股票分析工具

A股技术分析与量化策略工具箱，支持数据获取、技术指标计算、可视化与策略回测。

## 项目结构

```
stock-analysis/
├── data/                    # 数据获取与存储
│   ├── fetcher.py           # 日 K 线数据（akshare，前复权，带缓存）
│   ├── intraday.py           # 🆕 分时/分钟数据（1/5/15/30/60min + 当日分时 + Tick）
│   └── __init__.py
├── analysis/                # 技术分析模块
│   ├── indicators.py        # 常用技术指标（MA, MACD, RSI, KDJ, 布林带）
│   ├── pattern.py           # K线形态识别（十字星、锤子线、吞没）
│   └── __init__.py
├── strategy/                # 策略回测
│   ├── backtest.py          # 回测引擎（含佣金/印花税）
│   ├── signals.py           # 买卖信号生成
│   └── __init__.py
├── strategies/              # 🆕 实盘策略
│   └── end_of_day.py        # 尾盘隔日超短选股策略（通达信公式 v2 Python 版）
├── visualization/           # 可视化
│   ├── plot.py              # K线图、技术指标面板
│   └── __init__.py
├── docs/                    # 🆕 策略文档
│   └── 尾盘策略_改进版手册.md
├── notebooks/               # 🆕 Jupyter Notebook
│   └── 分时数据示例.ipynb
├── config.py                # 全局配置
├── requirements.txt         # Python 依赖
└── main.py                  # 交互式入口
```

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 交互式分析
python main.py 600519 info          # 查看茅台技术指标
python main.py 600519 plot           # 画 K 线图
python main.py 600519 backtest       # 金叉死叉回测
```

### 🆕 分时数据
```bash
python main.py 600519 minute -p 5   # 5分钟 K 线
python main.py 600519 intraday      # 当日实时分时
python main.py 600519 minute -p 1 -s 2025-06-01  # 1分钟历史数据
```

### 🆕 尾盘选股策略
```python
from strategies.end_of_day import end_of_day_picker

pool = ["600519", "000858", "300750", "601318", "600036"]
result = end_of_day_picker(pool)
print(result)
```

## 主要依赖

- **akshare** — A股实时/历史/分钟数据（免费）
- **pandas / numpy** — 数据处理
- **matplotlib / mplfinance** — 可视化
- **ta** — 技术指标库

## License

MIT
