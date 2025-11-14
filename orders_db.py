import sqlite3
import json
from datetime import datetime, UTC
from typing import Optional, Dict, Any, List

DEFAULT_DB = 'orders.db'

def init_db(db_path: str = DEFAULT_DB) -> None:
    """Ensure the orders DB and table exist."""
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                payload_json TEXT,
                assigned_warehouse_id TEXT,
                distance_miles REAL,
                shipping_lat REAL,
                shipping_lon REAL,
                transaction_id TEXT,
                amount REAL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()
def get_conn(db_path: str = DEFAULT_DB) -> sqlite3.Connection:
    """Return a sqlite3 connection (caller should close it)."""
    return sqlite3.connect(db_path)


def insert_order(
    db_path: str,
    payload: Optional[Dict[str, Any]],
    assigned_warehouse_id: Optional[str],
    distance_miles: Optional[float],
    shipping_lat: Optional[float],
    shipping_lon: Optional[float],
    transaction_id: Optional[str] = None,
    amount: Optional[float] = None,
) -> int:
    """Insert an order row and return the new row id. Ensures table exists."""
    init_db(db_path)
    conn = get_conn(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO orders (created_at, payload_json, assigned_warehouse_id, distance_miles, shipping_lat, shipping_lon, transaction_id, amount) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                datetime.now(UTC).isoformat(),
                json.dumps(payload or {}),
                assigned_warehouse_id,
                distance_miles,
                shipping_lat,
                shipping_lon,
                transaction_id,
                amount,
            ),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def update_order_payment(db_path: str, order_id: int, transaction_id: str, amount: float) -> bool:
    """Update an order row with payment info."""
    conn = get_conn(db_path)
    try:
        cur = conn.cursor()
        cur.execute("UPDATE orders SET transaction_id = ?, amount = ? WHERE id = ?", (transaction_id, amount, order_id))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def get_order(db_path: str, order_id: int) -> Optional[Dict[str, Any]]:
    conn = get_conn(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, created_at, payload_json, assigned_warehouse_id, distance_miles, shipping_lat, shipping_lon, transaction_id FROM orders WHERE id = ?", (order_id,))
        row = cur.fetchone()
        if not row:
            return None
        return {
            'id': row[0],
            'created_at': row[1],
            'payload': json.loads(row[2] or '{}'),
            'assigned_warehouse_id': row[3],
            'distance_miles': row[4],
            'shipping_lat': row[5],
            'shipping_lon': row[6],
            'transaction_id': row[7],
        }
    finally:
        conn.close()


def list_orders(db_path: str, limit: int = 100) -> List[Dict[str, Any]]:
    conn = get_conn(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, created_at, payload_json, assigned_warehouse_id, distance_miles, shipping_lat, shipping_lon FROM orders ORDER BY id DESC LIMIT ?", (limit,))
        rows = cur.fetchall()
        out = []
        for row in rows:
            out.append({
                'id': row[0],
                'created_at': row[1],
                'payload': json.loads(row[2] or '{}'),
                'assigned_warehouse_id': row[3],
                'distance_miles': row[4],
                'shipping_lat': row[5],
                'shipping_lon': row[6],
            })
        return out
    finally:
        conn.close()
