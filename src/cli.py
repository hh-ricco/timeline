"""CLI entry point for Timeline Skill.

Usage:
    python -m src.cli <command> [options]

All input/output is JSON for easy agent integration.
"""

from __future__ import annotations

import argparse
import json
import sys

from .db import init_db
from .operations import (
    create_timeline,
    append_data,
    add_predictions,
    query_timeline,
    manage_alert,
    check_alerts,
)
from .render import render_timeline


def _json_output(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def cmd_create(args):
    result = create_timeline(
        asset_id=args.asset_id,
        name=args.name,
        asset_type=args.asset_type,
        currency=args.currency,
        created_by=args.created_by,
    )
    _json_output(result)


def cmd_append(args):
    data = json.loads(args.data)
    result = append_data(
        asset_id=data["asset_id"],
        prices=data.get("prices"),
        events=data.get("events"),
        agent_id=data.get("agent_id"),
    )
    _json_output(result)


def cmd_predict(args):
    data = json.loads(args.data)
    result = add_predictions(
        asset_id=data["asset_id"],
        agent_id=data["agent_id"],
        predictions=data["predictions"],
        reasoning=data.get("reasoning"),
        model=data.get("model"),
    )
    _json_output(result)


def cmd_query(args):
    include = args.include.split(",") if args.include else None
    result = query_timeline(
        asset_id=args.asset_id,
        agent_id=args.agent_id,
        date_from=args.date_from,
        date_to=args.date_to,
        include=include,
    )
    _json_output(result)


def cmd_alert(args):
    if args.action == "create":
        data = json.loads(args.data)
        result = manage_alert(
            action="create",
            asset_id=data["asset_id"],
            agent_id=data["agent_id"],
            target_price=data["target_price"],
            direction=data["direction"],
            note=data.get("note"),
        )
    elif args.action == "list":
        result = manage_alert(
            action="list",
            agent_id=args.agent_id,
            asset_id=args.asset_id,
            status=args.status,
        )
    elif args.action == "cancel":
        result = manage_alert(action="cancel", alert_id=args.alert_id)
    elif args.action == "check":
        data = json.loads(args.data)
        result = check_alerts(
            asset_id=data["asset_id"],
            current_price=data["current_price"],
        )
    else:
        result = {"error": f"Unknown alert action: {args.action}"}
    _json_output(result)


def cmd_render(args):
    include = args.include.split(",") if args.include else None
    query_result = query_timeline(
        asset_id=args.asset_id,
        agent_id=args.agent_id,
        date_from=args.date_from,
        date_to=args.date_to,
        include=include,
    )
    if "error" in query_result:
        _json_output(query_result)
        return
    result = render_timeline(query_result, output_name=args.output)
    _json_output(result)


def cmd_init(args):
    init_db()
    _json_output({"status": "initialized"})


def main():
    parser = argparse.ArgumentParser(description="Timeline Skill CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    # init
    sub.add_parser("init", help="Initialize database")

    # create
    p = sub.add_parser("create", help="Create a timeline")
    p.add_argument("--asset-id", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--asset-type", required=True, choices=["stock", "crypto", "futures", "forex"])
    p.add_argument("--currency", required=True)
    p.add_argument("--created-by")

    # append
    p = sub.add_parser("append", help="Append data (JSON via --data)")
    p.add_argument("--data", required=True, help="JSON string with asset_id, prices, events")

    # predict
    p = sub.add_parser("predict", help="Add predictions (JSON via --data)")
    p.add_argument("--data", required=True, help="JSON string with asset_id, agent_id, predictions")

    # query
    p = sub.add_parser("query", help="Query timeline data")
    p.add_argument("--asset-id", required=True)
    p.add_argument("--agent-id")
    p.add_argument("--date-from")
    p.add_argument("--date-to")
    p.add_argument("--include", help="Comma-separated: prices,events,predictions")

    # alert
    p = sub.add_parser("alert", help="Manage alerts")
    p.add_argument("action", choices=["create", "list", "cancel", "check"])
    p.add_argument("--data", help="JSON string for create/check")
    p.add_argument("--agent-id")
    p.add_argument("--asset-id")
    p.add_argument("--alert-id", type=int)
    p.add_argument("--status")

    # render
    p = sub.add_parser("render", help="Render timeline visualization")
    p.add_argument("--asset-id", required=True)
    p.add_argument("--agent-id")
    p.add_argument("--date-from")
    p.add_argument("--date-to")
    p.add_argument("--include", help="Comma-separated: prices,events,predictions")
    p.add_argument("--output", help="Output filename (without extension)")

    args = parser.parse_args()
    commands = {
        "init": cmd_init,
        "create": cmd_create,
        "append": cmd_append,
        "predict": cmd_predict,
        "query": cmd_query,
        "alert": cmd_alert,
        "render": cmd_render,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
