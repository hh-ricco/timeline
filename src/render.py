"""Visualization module for Timeline Skill.

V1: generates a self-contained HTML file with Chart.js.
Future: can switch to a web service.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"


def render_timeline(
    query_result: dict[str, Any],
    output_name: str | None = None,
) -> dict[str, str]:
    """Render a timeline query result to a standalone HTML file.

    Returns dict with file path (and future: URL).
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    asset_id = query_result["asset_id"]
    name = query_result.get("name", asset_id)
    prices = query_result.get("prices", [])
    events = query_result.get("events", [])
    predictions = query_result.get("predictions", [])

    # Prepare chart data
    price_dates = [p["date"] for p in prices]
    price_closes = [p["close"] for p in prices]
    price_volumes = [p["volume"] for p in prices]

    # Prediction line (appended after price data)
    pred_dates = [p["date"] for p in predictions]
    pred_prices = [p["predicted_price"] for p in predictions]

    # Bridge: connect last real price to first prediction
    bridge_date = price_dates[-1] if price_dates else None
    bridge_price = price_closes[-1] if price_closes else None

    # Events as annotations
    event_annotations = []
    for e in events:
        color = {
            "positive": "rgba(46, 204, 113, 0.8)",
            "negative": "rgba(231, 76, 60, 0.8)",
            "neutral": "rgba(149, 165, 166, 0.8)",
        }.get(e.get("sentiment"), "rgba(149, 165, 166, 0.8)")

        event_annotations.append({
            "date": e["date"],
            "title": e["title"],
            "type": e["type"],
            "color": color,
            "is_public": e.get("is_public", True),
        })

    fname = output_name or asset_id.replace(":", "_").replace("/", "_")
    filepath = OUTPUT_DIR / f"{fname}.html"

    html = _build_html(
        title=f"Timeline: {name} ({asset_id})",
        price_dates=price_dates,
        price_closes=price_closes,
        price_volumes=price_volumes,
        pred_dates=pred_dates,
        pred_prices=pred_prices,
        bridge_date=bridge_date,
        bridge_price=bridge_price,
        event_annotations=event_annotations,
        currency=query_result.get("currency", ""),
    )

    filepath.write_text(html, encoding="utf-8")

    return {
        "file_path": str(filepath),
        "format": "html",
    }


def _build_html(
    title: str,
    price_dates: list[str],
    price_closes: list[float],
    price_volumes: list[int],
    pred_dates: list[str],
    pred_prices: list[float],
    bridge_date: str | None,
    bridge_price: float | None,
    event_annotations: list[dict],
    currency: str,
) -> str:
    """Build a self-contained HTML page with Chart.js."""

    # Prediction dataset: null-pad for historical range, then prediction values
    # Connect with bridge point
    pred_full_dates = list(price_dates)
    pred_full_values: list[Any] = [None] * len(price_dates)
    if bridge_date and bridge_price and pred_dates:
        if bridge_date not in pred_full_dates:
            pred_full_dates.append(bridge_date)
            pred_full_values.append(bridge_price)
        else:
            idx = pred_full_dates.index(bridge_date)
            pred_full_values[idx] = bridge_price
        for d, v in zip(pred_dates, pred_prices):
            pred_full_dates.append(d)
            pred_full_values.append(v)

    # Event markers on price chart
    event_points = []
    for evt in event_annotations:
        if evt["date"] in price_dates:
            idx = price_dates.index(evt["date"])
            event_points.append({
                "x": evt["date"],
                "y": price_closes[idx],
                "title": evt["title"],
                "type": evt["type"],
                "color": evt["color"],
            })

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
<script src="https://cdn.jsdelivr.net/npm/chartjs-adapter-date-fns@3"></script>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         background: #0d1117; color: #c9d1d9; padding: 20px; }}
  h1 {{ font-size: 1.4em; margin-bottom: 16px; color: #f0f6fc; }}
  .chart-container {{ position: relative; width: 100%; max-width: 1200px;
                      margin: 0 auto 30px; }}
  canvas {{ width: 100% !important; }}
  .events-list {{ max-width: 1200px; margin: 0 auto; }}
  .events-list h2 {{ font-size: 1.1em; margin-bottom: 12px; color: #f0f6fc; }}
  .event-item {{ padding: 8px 12px; margin-bottom: 6px; border-radius: 6px;
                 background: #161b22; border-left: 4px solid; font-size: 0.9em; }}
  .event-item .date {{ color: #8b949e; font-size: 0.85em; }}
  .event-item .tag {{ display: inline-block; padding: 1px 6px; border-radius: 3px;
                      font-size: 0.75em; margin-left: 8px; background: #21262d; }}
</style>
</head>
<body>
<h1>{title}</h1>
<div class="chart-container">
  <canvas id="priceChart" height="400"></canvas>
</div>
<div class="chart-container">
  <canvas id="volumeChart" height="150"></canvas>
</div>
<div class="events-list">
  <h2>Key Events</h2>
  <div id="eventsList"></div>
</div>

<script>
const priceDates = {json.dumps(price_dates)};
const priceCloses = {json.dumps(price_closes)};
const priceVolumes = {json.dumps(price_volumes)};
const predDates = {json.dumps(pred_full_dates)};
const predValues = {json.dumps(pred_full_values)};
const eventPoints = {json.dumps(event_points)};
const allEvents = {json.dumps(event_annotations)};
const currency = {json.dumps(currency)};

// Price chart
new Chart(document.getElementById('priceChart'), {{
  type: 'line',
  data: {{
    labels: predDates.length > priceDates.length ? predDates : priceDates,
    datasets: [
      {{
        label: 'Price (' + currency + ')',
        data: priceCloses,
        borderColor: '#58a6ff',
        backgroundColor: 'rgba(88, 166, 255, 0.1)',
        borderWidth: 2,
        pointRadius: 0,
        fill: true,
        tension: 0.1,
      }},
      {{
        label: 'Prediction',
        data: predValues,
        borderColor: '#f0883e',
        borderDash: [6, 4],
        borderWidth: 2,
        pointRadius: 0,
        fill: false,
        tension: 0.1,
        spanGaps: true,
      }},
      {{
        label: 'Events',
        data: eventPoints.map(e => ({{ x: e.x, y: e.y }})),
        type: 'scatter',
        pointRadius: 6,
        pointBackgroundColor: eventPoints.map(e => e.color),
        pointBorderColor: '#fff',
        pointBorderWidth: 1,
        showLine: false,
      }}
    ]
  }},
  options: {{
    responsive: true,
    scales: {{
      x: {{
        type: 'time',
        time: {{ unit: 'month' }},
        grid: {{ color: 'rgba(255,255,255,0.05)' }},
        ticks: {{ color: '#8b949e' }},
      }},
      y: {{
        grid: {{ color: 'rgba(255,255,255,0.05)' }},
        ticks: {{ color: '#8b949e' }},
      }}
    }},
    plugins: {{
      legend: {{ labels: {{ color: '#c9d1d9' }} }},
      tooltip: {{
        callbacks: {{
          label: function(ctx) {{
            if (ctx.dataset.label === 'Events') {{
              const ep = eventPoints[ctx.dataIndex];
              return ep ? ep.title : '';
            }}
            return ctx.dataset.label + ': ' + ctx.parsed.y;
          }}
        }}
      }}
    }}
  }}
}});

// Volume chart
new Chart(document.getElementById('volumeChart'), {{
  type: 'bar',
  data: {{
    labels: priceDates,
    datasets: [{{
      label: 'Volume',
      data: priceVolumes,
      backgroundColor: 'rgba(88, 166, 255, 0.3)',
      borderColor: 'rgba(88, 166, 255, 0.6)',
      borderWidth: 1,
    }}]
  }},
  options: {{
    responsive: true,
    scales: {{
      x: {{
        type: 'time',
        time: {{ unit: 'month' }},
        grid: {{ color: 'rgba(255,255,255,0.05)' }},
        ticks: {{ color: '#8b949e' }},
      }},
      y: {{
        grid: {{ color: 'rgba(255,255,255,0.05)' }},
        ticks: {{ color: '#8b949e' }},
      }}
    }},
    plugins: {{
      legend: {{ labels: {{ color: '#c9d1d9' }} }}
    }}
  }}
}});

// Events list
const listEl = document.getElementById('eventsList');
allEvents.forEach(e => {{
  const div = document.createElement('div');
  div.className = 'event-item';
  div.style.borderLeftColor = e.color;
  div.innerHTML = `<span class="date">${{e.date}}</span><span class="tag">${{e.type}}</span>${{e.is_public ? '' : '<span class="tag">personal</span>'}} ${{e.title}}`;
  listEl.appendChild(div);
}});
</script>
</body>
</html>"""
