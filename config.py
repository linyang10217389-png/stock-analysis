"""全局配置"""

# 股票代码配置（A股）
STOCK_CODES = {
    "贵州茅台": "600519",
    "中国平安": "601318",
    "招商银行": "600036",
    "宁德时代": "300750",
    "五粮液": "000858",
    "腾讯控股": "00700",  # 港股
}

# 默认股票
DEFAULT_STOCK = "600519"

# 时间范围
DEFAULT_START = "20240101"
DEFAULT_END = "20250101"

# 技术指标默认参数
INDICATOR_DEFAULTS = {
    "ma": [5, 10, 20, 60],           # 移动均线周期
    "macd_fast": 12,                  # MACD 快线
    "macd_slow": 26,                  # MACD 慢线
    "macd_signal": 9,                 # MACD 信号线
    "rsi_period": 14,                 # RSI 周期
    "k_period": 9,                    # KDJ K 周期
    "d_period": 3,                    # KDJ D 周期
    "boll_period": 20,                # 布林带周期
    "boll_std": 2,                    # 布林带标准差倍数
}

# 数据缓存
CACHE_DIR = "data/cache"
CACHE_EXPIRE_DAYS = 1  # 缓存过期天数

# 回测配置
BACKTEST = {
    "initial_capital": 1_000_000,  # 初始资金
    "commission": 0.00025,         # 佣金费率（万2.5）
    "stamp_tax": 0.001,            # 印花税率（千1）
    "min_commission": 5,           # 最低佣金
}
