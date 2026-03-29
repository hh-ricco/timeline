-- Timeline Skill Database Schema

CREATE TABLE IF NOT EXISTS timelines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    asset_type TEXT NOT NULL CHECK (asset_type IN ('stock', 'crypto', 'futures', 'forex')),
    currency TEXT NOT NULL,
    created_by TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id TEXT NOT NULL,
    date TEXT NOT NULL,
    granularity TEXT NOT NULL DEFAULT '1d' CHECK (granularity IN ('1d', '1w', '1M')),
    open REAL NOT NULL,
    high REAL NOT NULL,
    low REAL NOT NULL,
    close REAL NOT NULL,
    volume INTEGER NOT NULL,
    currency TEXT NOT NULL,
    source TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (asset_id, date, granularity),
    FOREIGN KEY (asset_id) REFERENCES timelines(asset_id)
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id TEXT NOT NULL,
    date TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN (
        'earnings', 'earnings_forecast', 'buyback', 'merger',
        'personnel', 'regulatory', 'dividend', 'split',
        'rd_progress', 'product_launch', 'custom'
    )),
    title TEXT NOT NULL,
    summary TEXT,
    sentiment TEXT CHECK (sentiment IN ('positive', 'negative', 'neutral')),
    source TEXT NOT NULL,
    agent_id TEXT,
    is_public INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (asset_id) REFERENCES timelines(asset_id)
);

CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    date TEXT NOT NULL,
    predicted_price REAL NOT NULL,
    confidence REAL CHECK (confidence >= 0 AND confidence <= 1),
    reasoning TEXT,
    model TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (asset_id) REFERENCES timelines(asset_id)
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    target_price REAL NOT NULL,
    direction TEXT NOT NULL CHECK (direction IN ('above', 'below')),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'triggered', 'cancelled')),
    note TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    triggered_at TEXT,
    FOREIGN KEY (asset_id) REFERENCES timelines(asset_id)
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_prices_asset_date ON prices(asset_id, date);
CREATE INDEX IF NOT EXISTS idx_events_asset_date ON events(asset_id, date);
CREATE INDEX IF NOT EXISTS idx_events_public ON events(asset_id, is_public);
CREATE INDEX IF NOT EXISTS idx_predictions_asset_agent ON predictions(asset_id, agent_id);
CREATE INDEX IF NOT EXISTS idx_alerts_asset_agent_status ON alerts(asset_id, agent_id, status);
