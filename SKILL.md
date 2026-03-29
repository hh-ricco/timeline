---
name: timeline
description: Track financial asset price history, key events, predictions, and price alerts. Supports stocks, crypto, futures, and forex with shared public data and personal overlays.
user-invocable: true
metadata: {"openclaw": {"requires": {"bins": ["python3"]}}}
---

# Timeline Skill

You have access to the Timeline skill for tracking financial market assets. Use it to create timelines, record price data and key events, make predictions, set price alerts, and visualize the data.

## Base Command

All commands use: `python3 -m src` from `{baseDir}`.

## Asset ID Format

Use this standard format for all assets:
- Stocks: `stock:{EXCHANGE}:{SYMBOL}` — e.g. `stock:HK:3690`, `stock:US:AAPL`, `stock:CN:600519`
- Crypto: `crypto:{EXCHANGE}:{PAIR}` — e.g. `crypto:BINANCE:BTC/USDT`
- Futures: `futures:{EXCHANGE}:{SYMBOL}` — e.g. `futures:CN:IF2403`
- Forex: `forex:GLOBAL:{PAIR}` — e.g. `forex:GLOBAL:EUR/USD`

## Commands

### 1. Initialize Database (first time only)

```bash
cd {baseDir} && python3 -m src init
```

### 2. Create a Timeline

```bash
cd {baseDir} && python3 -m src create \
  --asset-id "stock:HK:3690" \
  --name "美团" \
  --asset-type stock \
  --currency HKD
```

This is idempotent — if the timeline already exists, it returns the existing one.

### 3. Append Data

Append price records and/or event records via JSON:

```bash
cd {baseDir} && python3 -m src append --data '{
  "asset_id": "stock:HK:3690",
  "prices": [
    {
      "asset_id": "stock:HK:3690",
      "date": "2024-03-15",
      "granularity": "1d",
      "open": 128.5, "high": 131.2, "low": 127.8, "close": 130.0,
      "volume": 45230000,
      "currency": "HKD",
      "source": "yahoo_finance"
    }
  ],
  "events": [
    {
      "asset_id": "stock:HK:3690",
      "date": "2024-03-15",
      "type": "earnings",
      "title": "美团2023年Q4财报：营收737亿元",
      "summary": "净利润同比扭亏为盈",
      "sentiment": "positive",
      "source": "https://www.hkexnews.hk/...",
      "is_public": true
    }
  ]
}'
```

**Price dedup**: same asset_id + date + granularity → skipped.
**Event dedup**: same asset_id + date + type + title → skipped.

**Event types**: `earnings`, `earnings_forecast`, `buyback`, `merger`, `personnel`, `regulatory`, `dividend`, `split`, `rd_progress`, `product_launch`, `custom`.

**Sentiment**: `positive`, `negative`, `neutral` (optional).

For personal events (not shared publicly), set `"is_public": false` and include `"agent_id"`.

### 4. Add Predictions

```bash
cd {baseDir} && python3 -m src predict --data '{
  "asset_id": "stock:HK:3690",
  "agent_id": "my_agent_id",
  "predictions": [
    {"date": "2025-06-15", "predicted_price": 145.0, "confidence": 0.7},
    {"date": "2025-09-15", "predicted_price": 155.0, "confidence": 0.5}
  ],
  "reasoning": "Based on Q4 earnings beat and market expansion...",
  "model": "claude-opus-4-6"
}'
```

Predictions are always personal (bound to agent_id).

### 5. Query Timeline

```bash
cd {baseDir} && python3 -m src query \
  --asset-id "stock:HK:3690" \
  --agent-id "my_agent_id" \
  --date-from "2021-01-01" \
  --date-to "2025-12-31" \
  --include "prices,events,predictions"
```

Returns merged public + personal data. Without `--agent-id`, only public data is returned.

### 6. Manage Alerts

**Create:**
```bash
cd {baseDir} && python3 -m src alert create --data '{
  "asset_id": "stock:HK:3690",
  "agent_id": "my_agent_id",
  "target_price": 150.0,
  "direction": "above",
  "note": "突破前高"
}'
```

**List:**
```bash
cd {baseDir} && python3 -m src alert list --agent-id "my_agent_id" --status active
```

**Check (during patrol):**
```bash
cd {baseDir} && python3 -m src alert check --data '{
  "asset_id": "stock:HK:3690",
  "current_price": 151.5
}'
```

Returns triggered alerts. Use this during daily patrol to detect price targets.

**Cancel:**
```bash
cd {baseDir} && python3 -m src alert cancel --alert-id 1
```

### 7. Render Visualization

```bash
cd {baseDir} && python3 -m src render \
  --asset-id "stock:HK:3690" \
  --agent-id "my_agent_id" \
  --date-from "2021-01-01" \
  --date-to "2026-12-31" \
  --include "prices,events,predictions"
```

Returns a file path to a self-contained HTML page with:
- Price chart (blue solid line) with prediction overlay (orange dashed line)
- Volume chart
- Event markers on the price chart (color-coded by sentiment)
- Event list below the charts

## Workflow Example

When a user says: "创建最近3年美团的timeline，并预测1年后的价格"

1. **Init**: Run `init` if first time.
2. **Create**: Create timeline for `stock:HK:3690`.
3. **Fetch prices**: Use web tools or financial data skills to get 3 years of daily OHLCV data.
4. **Append prices**: Call `append` with the price data.
5. **Fetch events**: Search for key events (earnings, M&A, etc.) in the past 3 years.
6. **Append events**: Call `append` with event data.
7. **Query**: Call `query` to get the full timeline.
8. **Predict**: Analyze the data and generate price predictions for the next year.
9. **Save predictions**: Call `predict` to store them.
10. **Set alerts**: Call `alert create` for any target prices.
11. **Render**: Call `render` to generate a visualization and share the file with the user.
12. **Set up patrol**: Configure a daily cron job to fetch new prices, check for new events, and run `alert check`.

## Daily Patrol (Cron Job)

During automated daily patrol:
1. Fetch the latest price for each tracked asset.
2. Call `append` to add the new price data.
3. Search for any new key events and append them.
4. Call `alert check` with the current price to detect triggered alerts.
5. If any alerts trigger, notify the user immediately.
