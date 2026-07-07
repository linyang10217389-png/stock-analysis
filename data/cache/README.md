# 数据缓存

## 目录说明

| 文件 | 说明 |
|:----|:-----|
| `market_snapshot_YYYYMMDD.json` | 当日全市场行情快照 |
| `XXXXXX_YYYYMMDD_m5.json` | 个股 5 分钟 K 线数据 |

## 数据格式

### 个股分钟数据
```json
{
  "code": "001339",
  "date": "20260707",
  "min5": [
    ["202607070935", "开盘价", "收盘价", "最高价", "最低价", "成交量(手)", {}, "成交额(万)"],
    ...
  ]
}
```

### 市场快照
新浪源字段：`symbol, code, name, trade, changepercent, volume, amount, turnoverratio, mktcap, nmc...`

## 说明

- 缓存文件只读，不要手动修改
- 每日 `run_today.py` 执行时会自动更新
