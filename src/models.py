"""Data models for Timeline Skill."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional

ASSET_TYPES = ("stock", "crypto", "futures", "forex")
GRANULARITIES = ("1d", "1w", "1M")
EVENT_TYPES = (
    "earnings", "earnings_forecast", "buyback", "merger",
    "personnel", "regulatory", "dividend", "split",
    "rd_progress", "product_launch", "custom",
)
SENTIMENTS = ("positive", "negative", "neutral")
DIRECTIONS = ("above", "below")
ALERT_STATUSES = ("active", "triggered", "cancelled")


@dataclass
class Timeline:
    asset_id: str
    name: str
    asset_type: str
    currency: str
    created_by: Optional[str] = None
    created_at: Optional[str] = None
    id: Optional[int] = None

    def __post_init__(self):
        if self.asset_type not in ASSET_TYPES:
            raise ValueError(f"asset_type must be one of {ASSET_TYPES}")


@dataclass
class PriceRecord:
    asset_id: str
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    currency: str
    source: str
    granularity: str = "1d"
    id: Optional[int] = None
    created_at: Optional[str] = None

    def __post_init__(self):
        if self.granularity not in GRANULARITIES:
            raise ValueError(f"granularity must be one of {GRANULARITIES}")


@dataclass
class EventRecord:
    asset_id: str
    date: str
    type: str
    title: str
    source: str
    is_public: bool = True
    summary: Optional[str] = None
    sentiment: Optional[str] = None
    agent_id: Optional[str] = None
    id: Optional[int] = None
    created_at: Optional[str] = None

    def __post_init__(self):
        if self.type not in EVENT_TYPES:
            raise ValueError(f"type must be one of {EVENT_TYPES}")
        if self.sentiment is not None and self.sentiment not in SENTIMENTS:
            raise ValueError(f"sentiment must be one of {SENTIMENTS}")


@dataclass
class PredictionRecord:
    asset_id: str
    agent_id: str
    date: str
    predicted_price: float
    confidence: Optional[float] = None
    reasoning: Optional[str] = None
    model: Optional[str] = None
    id: Optional[int] = None
    created_at: Optional[str] = None

    def __post_init__(self):
        if self.confidence is not None and not (0 <= self.confidence <= 1):
            raise ValueError("confidence must be between 0 and 1")


@dataclass
class AlertRecord:
    asset_id: str
    agent_id: str
    target_price: float
    direction: str
    note: Optional[str] = None
    status: str = "active"
    id: Optional[int] = None
    created_at: Optional[str] = None
    triggered_at: Optional[str] = None

    def __post_init__(self):
        if self.direction not in DIRECTIONS:
            raise ValueError(f"direction must be one of {DIRECTIONS}")
        if self.status not in ALERT_STATUSES:
            raise ValueError(f"status must be one of {ALERT_STATUSES}")


def to_dict(obj) -> dict:
    """Convert a dataclass to dict, dropping None values."""
    return {k: v for k, v in asdict(obj).items() if v is not None}
