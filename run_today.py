"""尾盘选股 — 今日执行 2026-07-07（腾讯+新浪直连版）"""

import requests
import pandas as pd
import time, warnings, json
warnings.filterwarnings("ignore")


def get_all_stocks():
    """通过新浪接口获取全市场实时行情"""
    url = "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeData"
    all_stocks = []
    page = 1
    while True:
        params = {"page": page, "num": 500, "sort": "changepercent", "asc": 0,
                  "node": "hs_a", "symbol": "", "_s_r_a": "page"}
        headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://finance.sina.com.cn/stock/"}
        try:
            r = requests.get(url, params=params, headers=headers, timeout=15)
            data = r.json()
            if not data:
                break
            all_stocks.extend(data)
            page += 1
            time.sleep(0.2)
        except:
            break
    return all_stocks


def get_hist_tencent(code):
    """通过腾讯接口获取个股前复权日 K 线数据"""
    symbol_map = {"6": "sh", "0": "sz", "3": "sz", "9": "bj", "4": "bj", "8": "bj"}
    prefix = "sh" if code.startswith("6") else "sz"
    symbol = f"{prefix}{code}"
    url = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
    params = {"param": f"{symbol},day,2026-04-01,,80,qfq"}
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        r = requests.get(url, params=params, headers=headers, timeout=10)
        data = r.json()
        kline = data.get("data", {}).get(symbol, {}).get("qfqday", [])
        if not kline:
            return None
        # [date, open, close, high, low, volume]
        rows = []
        for k in kline:
            rows.append({
                "date": k[0], "open": float(k[1]), "close": float(k[2]),
                "high": float(k[3]), "low": float(k[4]), "volume": float(k[5]),
            })
        df = pd.DataFrame(rows)
        df["date"] = pd.to_datetime(df["date"])
        df.set_index("date", inplace=True)
        df.sort_index(inplace=True)
        return df
    except:
        return None


print("=" * 60)
print("  尾盘隔日超短 — 今日选股 2026-07-07")
print("=" * 60)

# Step 1: 获取全市场行情
stocks = get_all_stocks()
print(f"\n📡 全市场: {len(stocks)} 只")

df = pd.DataFrame(stocks)
codes = df["code"].astype(str)
names = df["name"]
chg = pd.to_numeric(df["changepercent"], errors="coerce")
turnover = pd.to_numeric(df.get("turnoverratio", 0), errors="coerce")

# 过滤
mask = (
    ~codes.str.startswith("688")
    & ~codes.str.startswith("8")
    & ~codes.str.startswith("4")
    & ~names.str.contains("ST|退", na=False)
)
pool = df[mask].copy()
pool = pool[pd.to_numeric(pool["changepercent"], errors="coerce").between(3, 5)].copy()
pool.sort_values("changepercent", ascending=False, inplace=True)

print(f"🔍 涨幅3%-5%候选: {len(pool)} 只\n")

# 打印候选
for _, s in pool.head(30).iterrows():
    c = s["code"]
    n = s["name"]
    p = s["trade"]
    ch = s["changepercent"]
    print(f"  {c} {n}  现价{p}  +{ch}%")

# Step 2: 逐只深挖
print(f"\n⏳ 深度分析 {len(pool)} 只...")
results = []
fails = {"换手率": 0, "量比": 0, "流通市值": 0, "无涨停": 0, "高位": 0, "趋势": 0, "数据异常": 0}

for i, (_, s) in enumerate(pool.iterrows()):
    code = s["code"]
    name = s["name"]
    chg_val = s["changepercent"]

    if i % 10 == 0:
        print(f"  进度: {i}/{len(pool)}", end="\r")
    time.sleep(0.15)

    try:
        hist = get_hist_tencent(code)
        if hist is None or len(hist) < 20:
            fails["数据异常"] += 1
            continue

        last = hist.iloc[-1]
        cp = float(last["close"])

        # 换手率 — 新浪spot数据里有
        hs = float(s.get("turnoverratio", 0))
        if hs <= 0:
            fails["换手率"] += 1
            continue
        if not (3 <= hs <= 8):
            fails["换手率"] += 1
            continue

        # 量比
        vol = float(last["volume"])
        avg_vol = float(hist["volume"].tail(6).head(5).mean())
        lb = vol / avg_vol if avg_vol > 0 else 0
        if not (1.5 <= lb <= 4):
            fails["量比"] += 1
            continue

        # 流通市值（新浪源有 mktcap = 总市值, nmc = 流通市值）
        nmc = float(s.get("nmc", 0)) / 1e4  # 新浪返回的是万元，转亿
        if not (50 <= nmc <= 300):
            fails["流通市值"] += 1
            continue

        # 近20日有涨停
        recent = hist.tail(21).iloc[:-1]
        zt_cnt = 0
        for j in range(len(recent)):
            r = recent.iloc[j]
            if float(r["close"]) >= float(r["open"]) * 1.098:
                zt_cnt += 1
        if zt_cnt == 0:
            fails["无涨停"] += 1
            continue

        # 距20日高点回落 < 8%
        hh20 = float(hist["high"].tail(20).max())
        gap = (hh20 - cp) / hh20 * 100
        if not (0 <= gap < 8):
            fails["高位"] += 1
            continue

        # 站上MA20且MA20拐头
        ma20 = float(hist["close"].tail(20).mean())
        prev_ma20 = float(hist["close"].tail(21).head(20).mean()) if len(hist) >= 21 else ma20
        if not (cp > ma20 and ma20 > prev_ma20):
            fails["趋势"] += 1
            continue

        results.append({
            "代码": code, "名称": name, "最新价": cp,
            "涨幅%": round(chg_val, 2), "换手率%": round(hs, 2),
            "量比": round(lb, 2), "流通市值(亿)": round(nmc, 1),
            "涨停次数": zt_cnt, "距高点回落%": round(gap, 2),
        })
    except Exception:
        fails["数据异常"] += 1
        continue

print(f"\n\n{'='*60}")
print("过滤穿透统计：")
for k, v in fails.items():
    print(f"  {k}: {v} 只")

if results:
    rdf = pd.DataFrame(results)
    rdf.sort_values("涨幅%", ascending=False, inplace=True)
    print(f"\n✅ 共选出 {len(results)} 只！\n")
    print(rdf.to_string(index=False))
    print(f"\n📌 推荐关注：")
    for _, row in rdf.iterrows():
        print(f"   {row['代码']} {row['名称']} → +{row['涨幅%']}% | "
              f"量比{row['量比']} | 换手{row['换手率%']}% | "
              f"市值{row['流通市值(亿)']}亿")
else:
    print("\n❌ 今日无完全符合条件的股票 → 按策略建议空仓")
