import sqlite3
from pathlib import Path
from typing import List, Dict, Any

DB_PATH = Path("scoutboard.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def add_to_shortlist(player_id: int) -> bool:
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT OR IGNORE INTO shortlist (player_id) VALUES (?);", (player_id,))
        conn.commit()
        return True
    finally:
        conn.close()

def remove_from_shortlist(player_id: int) -> bool:
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM shortlist WHERE player_id = ?;", (player_id,))
        conn.commit()
        return True
    finally:
        conn.close()

def get_shortlist_players() -> List[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            p.player_id,
            p.name,
            p.position,
            p.current_club_name,
            p.market_value_in_eur,
            s.added_on
        FROM shortlist s
        JOIN players p ON p.player_id = s.player_id
        ORDER BY s.added_on DESC;
    """)
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows