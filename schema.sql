-- schema.sql
DROP TABLE IF EXISTS stock;
DROP TABLE IF EXISTS orders;

CREATE TABLE stock (
    id TEXT PRIMARY KEY,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    material TEXT NOT NULL,
    type TEXT CHECK(type IN ('full_sheet', 'offcut', 'custom')) DEFAULT 'full_sheet',
    source TEXT,
    added_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Add shape column for future support of non-rectangular offcuts
ALTER TABLE stock ADD COLUMN shape TEXT DEFAULT NULL;

CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    qty INTEGER NOT NULL,
    required_material TEXT NOT NULL,
    status TEXT DEFAULT 'pending'
);