"""Core operations for Timeline Skill."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from .db import get_connection, init_db
from .models import (
    Timeline, PriceRecord, EventRecord, PredictionRecord, AlertRecord,
)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _row_to_dict(row: sqlite3.Row) -> dict:
    return dict(row)


def _rows_to_list(rows: list[sqlite3.Row]) -> list[dict]:
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# timeline.create
# ---------------------------------------------------------------------------

def create_timeline(
    asset_id: str,
    name: str,
    asset_type: str,
    currency: str,
    created_by: str | None = None,
) -> dict[str, Any]:
    """Create a new timeline or return existing one."""
    Timeline(asset_id=asset_id, name=name, asset_type=asset_type, currency=currency)

    conn = get_connection()
    init_db()
    try:
        with conn:
            cur = conn.execute(
                "SELECT * FROM timelines WHERE asset_id = ?", (asset_id,)
            )
            existing = cur.fetchone()
            if existing:
                result = _row_to_dict(existing)
                result["status"] = "exists"
                return result

            conn.execute(
                """INSERT INTO timelines (asset_id, name, asset_type, currency, created_by)
                   VALUES (?, ?, ?, ?, ?)""",
                (asset_id, name, asset_type, currency, created_by),
            )
            cur = conn.execute(
                "SELECT * FROM timelines WHERE asset_id = ?", (asset_id,)
            )
            result = _row_to_dict(cur.fetchone())
            result["status"] = "created"
            return result
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# timeline.append
# ---------------------------------------------------------------------------

def append_data(
    asset_id: str,
    prices: list[dict] | None = None,
    events: list[dict] | None = None,
    agent_id: str | None = None,
) -> dict[str, Any]:
    """Append price and/or event data to a timeline."""
    conn = get_connection()
    init_db()

    prices_added = 0
    prices_skipped = 0
    events_added = 0
    events_skipped = 0

    try:
        with conn:
            # Verify timeline exists
            row = conn.execute(
                "SELECT 1 FROM timelines WHERE asset_id = ?", (asset_id,)
            ).fetchone()
            if not row:
                return {"error": f"Timeline not found: {asset_id}"}

            # Append prices
            for p in (prices or []):
                rec = PriceRecord(**p) if isinstance(p, dict) else p
                try:
                    conn.execute(
                        """INSERT INTO prices
                           (asset_id, date, granularity, open, high, low, close, volume, currency, source)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (rec.asset_id, rec.date, rec.granularity,
                         rec.open, rec.high, rec.low, rec.close,
                         rec.volume, rec.currency, rec.source),
                    )
                    prices_added += 1
                except sqlite3.IntegrityError:
                    prices_skipped += 1

            # Append events
            for e in (events or []):
                rec = EventRecord(**e) if isinstance(e, dict) else e
                # Set agent_id from parameter if event doesn't have one
                if agent_id and not rec.agent_id:
                    rec.agent_id = agent_id
                # Dedup: same asset + date + type + title
                dup = conn.execute(
                    """SELECT 1 FROM events
                       WHERE asset_id = ? AND date = ? AND type = ? AND title = ?""",
                    (rec.asset_id, rec.date, rec.type, rec.title),
                ).fetchone()
                if dup:
                    events_skipped += 1
                    continue
                conn.execute(
                    """INSERT INTO events
                       (asset_id, date, type, title, summary, sentiment, source, agent_id, is_public)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (rec.asset_id, rec.date, rec.type, rec.title,
                     rec.summary, rec.sentiment, rec.source,
                     rec.agent_id, 1 if rec.is_public else 0),
                )
                events_added += 1

        return {
            "asset_id": asset_id,
            "prices_added": prices_added,
            "prices_skipped": prices_skipped,
            "events_added": events_added,
            "events_skipped": events_skipped,
        }
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# timeline.predict
# ---------------------------------------------------------------------------

def add_predictions(
    asset_id: str,
    agent_id: str,
    predictions: list[dict],
    reasoning: str | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """Write prediction data to a timeline."""
    conn = get_connection()
    init_db()
    try:
        with conn:
            row = conn.execute(
                "SELECT 1 FROM timelines WHERE asset_id = ?", (asset_id,)
            ).fetchone()
            if not row:
                return {"error": f"Timeline not found: {asset_id}"}

            for p in predictions:
                rec = PredictionRecord(
                    asset_id=asset_id,
                    agent_id=agent_id,
                    date=p["date"],
                    predicted_price=p["predicted_price"],
                    confidence=p.get("confidence"),
                    reasoning=reasoning,
                    model=model,
                )
                conn.execute(
                    """INSERT INTO predictions
                       (asset_id, agent_id, date, predicted_price, confidence, reasoning, model)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (rec.asset_id, rec.agent_id, rec.date,
                     rec.predicted_price, rec.confidence,
                     rec.reasoning, rec.model),
                )

        return {
            "asset_id": asset_id,
            "agent_id": agent_id,
            "predictions_added": len(predictions),
            "status": "saved",
        }
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# timeline.query
# ---------------------------------------------------------------------------

def query_timeline(
    asset_id: str,
    agent_id: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    include: list[str] | None = None,
) -> dict[str, Any]:
    """Query timeline data, merging public + personal layers."""
    include = include or ["prices", "events", "predictions"]
    conn = get_connection()
    init_db()

    try:
        # Get timeline info
        row = conn.execute(
            "SELECT * FROM timelines WHERE asset_id = ?", (asset_id,)
        ).fetchone()
        if not row:
            return {"error": f"Timeline not found: {asset_id}"}

        result: dict[str, Any] = {
            "asset_id": asset_id,
            "name": row["name"],
            "asset_type": row["asset_type"],
            "currency": row["currency"],
        }

        date_filters = []
        date_params: list[str] = []
        if date_from:
            date_filters.append("date >= ?")
            date_params.append(date_from)
        if date_to:
            date_filters.append("date <= ?")
            date_params.append(date_to)
        date_clause = (" AND " + " AND ".join(date_filters)) if date_filters else ""

        # Prices (always public)
        if "prices" in include:
            rows = conn.execute(
                f"SELECT * FROM prices WHERE asset_id = ?{date_clause} ORDER BY date",
                [asset_id] + date_params,
            ).fetchall()
            result["prices"] = _rows_to_list(rows)

        # Events (public + personal for agent_id)
        if "events" in include:
            if agent_id:
                rows = conn.execute(
                    f"""SELECT * FROM events
                        WHERE asset_id = ? AND (is_public = 1 OR agent_id = ?)
                        {date_clause} ORDER BY date""",
                    [asset_id, agent_id] + date_params,
                ).fetchall()
            else:
                rows = conn.execute(
                    f"""SELECT * FROM events
                        WHERE asset_id = ? AND is_public = 1
                        {date_clause} ORDER BY date""",
                    [asset_id] + date_params,
                ).fetchall()
            result["events"] = _rows_to_list(rows)

        # Predictions (personal only)
        if "predictions" in include:
            if agent_id:
                rows = conn.execute(
                    f"""SELECT * FROM predictions
                        WHERE asset_id = ? AND agent_id = ?
                        {date_clause} ORDER BY date""",
                    [asset_id, agent_id] + date_params,
                ).fetchall()
                result["predictions"] = _rows_to_list(rows)
            else:
                result["predictions"] = []

        # Date range
        result["date_range"] = {"from": date_from, "to": date_to}
        return result
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# timeline.alert
# ---------------------------------------------------------------------------

def manage_alert(
    action: str,
    agent_id: str | None = None,
    asset_id: str | None = None,
    target_price: float | None = None,
    direction: str | None = None,
    note: str | None = None,
    alert_id: int | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    """Create, list, or cancel alerts."""
    conn = get_connection()
    init_db()

    try:
        with conn:
            if action == "create":
                if not all([asset_id, agent_id, target_price, direction]):
                    return {"error": "asset_id, agent_id, target_price, direction are required"}
                rec = AlertRecord(
                    asset_id=asset_id,
                    agent_id=agent_id,
                    target_price=target_price,
                    direction=direction,
                    note=note,
                )
                cur = conn.execute(
                    """INSERT INTO alerts
                       (asset_id, agent_id, target_price, direction, note)
                       VALUES (?, ?, ?, ?, ?)""",
                    (rec.asset_id, rec.agent_id, rec.target_price,
                     rec.direction, rec.note),
                )
                return {
                    "alert_id": cur.lastrowid,
                    "status": "active",
                    "asset_id": asset_id,
                    "target_price": target_price,
                    "direction": direction,
                }

            elif action == "list":
                clauses = []
                params: list[Any] = []
                if agent_id:
                    clauses.append("agent_id = ?")
                    params.append(agent_id)
                if asset_id:
                    clauses.append("asset_id = ?")
                    params.append(asset_id)
                if status:
                    clauses.append("status = ?")
                    params.append(status)
                where = " AND ".join(clauses) if clauses else "1=1"
                rows = conn.execute(
                    f"SELECT * FROM alerts WHERE {where} ORDER BY created_at DESC",
                    params,
                ).fetchall()
                return {"alerts": _rows_to_list(rows)}

            elif action == "cancel":
                if not alert_id:
                    return {"error": "alert_id is required"}
                conn.execute(
                    "UPDATE alerts SET status = 'cancelled' WHERE id = ?",
                    (alert_id,),
                )
                return {"alert_id": alert_id, "status": "cancelled"}

            else:
                return {"error": f"Unknown action: {action}"}
    finally:
        conn.close()


def check_alerts(asset_id: str, current_price: float) -> list[dict]:
    """Check if any active alerts are triggered by current price."""
    conn = get_connection()
    init_db()

    try:
        with conn:
            rows = conn.execute(
                """SELECT * FROM alerts
                   WHERE asset_id = ? AND status = 'active'""",
                (asset_id,),
            ).fetchall()

            triggered = []
            now = _now()
            for row in rows:
                r = dict(row)
                fire = (
                    (r["direction"] == "above" and current_price >= r["target_price"])
                    or (r["direction"] == "below" and current_price <= r["target_price"])
                )
                if fire:
                    conn.execute(
                        "UPDATE alerts SET status = 'triggered', triggered_at = ? WHERE id = ?",
                        (now, r["id"]),
                    )
                    r["status"] = "triggered"
                    r["triggered_at"] = now
                    r["current_price"] = current_price
                    triggered.append(r)

            return triggered
    finally:
        conn.close()
