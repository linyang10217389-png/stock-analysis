# Stock Analysis — 股票分析工具

A股技术分析与量化策略工具箱，支持数据获取、技术指标计算、可视化与策略回测。

## 项目结构

```
stock-analysis/
├── data/               # 数据获取与存储
│   ├── fetcher.py      # 股票数据获取（akshare）
│   └── manager.py      # 数据缓存与管理
├── analysis/           # 技术分析模块
│   ├── indicators.py   # 常用技术指标（MA, MACD, RSI, KD 等）
│   └── pattern.py      # K线形态识别
├── strategy/           # 量化策略
│   ├── backtest.py     # 回测引擎
│   └── signals.py      # 买卖信号生成
├── visualization/      # 可视化
│   └── plot.py         # K线图、指标图绘制
├── notebooks/          # Jupyter Notebook 示例
├── config.py           # 全局配置
├── requirements.txt    # Python 依赖
└── main.py             # 交互式入口
```

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 运行交互式分析
python main.py
```

## 主要依赖

- **akshare** — A股实时/历史数据（免费）
- **pandas / numpy** — 数据处理
- **matplotlib / mplfinance** — 可视化
- **ta** — 技术指标库

## License

MIT
