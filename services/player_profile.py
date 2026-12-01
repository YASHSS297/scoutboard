import sqlite3
from pathlib import Path
from typing import Dict, Any, Optional
from services.scouting import calculate_age

DB_PATH = Path("scoutboard.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_player_details(player_id: int) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM players WHERE player_id = ?;", (player_id,))
    player = cursor.fetchone()
    if not player:
        conn.close()
        return None

    player_data = dict(player)
    player_data["age"] = calculate_age(player_data.get("date_of_birth"))

    # Career totals
    cursor.execute("""
        SELECT 
            COUNT(appearance_id) AS total_matches,
            COALESCE(SUM(minutes_played), 0) AS total_minutes,
            COALESCE(SUM(goals), 0) AS total_goals,
            COALESCE(SUM(assists), 0) AS total_assists
        FROM appearances
        WHERE player_id = ?;
    """, (player_id,))
    stats = dict(cursor.fetchone())
    player_data["stats"] = stats

    mins = stats["total_minutes"]
    player_data["goals_per_90"] = round((stats["total_goals"] * 90.0) / mins, 2) if mins > 0 else 0.0
    player_data["assists_per_90"] = round((stats["total_assists"] * 90.0) / mins, 2) if mins > 0 else 0.0
    player_data["contrib_per_90"] = round(((stats["total_goals"] + stats["total_assists"]) * 90.0) / mins, 2) if mins > 0 else 0.0

    # Position medians (for players with >= 900 mins in same position)
    pos = player_data.get("position")
    cursor.execute("""
        SELECT 
            p.player_id,
            SUM(a.goals) * 90.0 / SUM(a.minutes_played) AS g90,
            SUM(a.assists) * 90.0 / SUM(a.minutes_played) AS a90,
            SUM(a.goals + a.assists) * 90.0 / SUM(a.minutes_played) AS c90
        FROM appearances a
        JOIN players p ON p.player_id = a.player_id
        WHERE p.position = ?
        GROUP BY p.player_id
        HAVING SUM(a.minutes_played) >= 900;
    """, (pos,))
    peer_rows = cursor.fetchall()

    if peer_rows:
        g90_list = sorted([r["g90"] for r in peer_rows])
        a90_list = sorted([r["a90"] for r in peer_rows])
        c90_list = sorted([r["c90"] for r in peer_rows])
        mid = len(c90_list) // 2
        player_data["pos_median_g90"] = round(g90_list[mid], 2)
        player_data["pos_median_a90"] = round(a90_list[mid], 2)
        player_data["pos_median_c90"] = round(c90_list[mid], 2)
        below_count = sum(1 for val in c90_list if val < player_data["contrib_per_90"])
        player_data["pos_percentile"] = int(round((below_count / len(c90_list)) * 100))
    else:
        player_data["pos_median_g90"] = 0.0
        player_data["pos_median_a90"] = 0.0
        player_data["pos_median_c90"] = 0.0
        player_data["pos_percentile"] = 50

    # Valuation history
    cursor.execute("""
        SELECT date, market_value_in_eur 
        FROM valuations 
        WHERE player_id = ? AND market_value_in_eur > 0
        ORDER BY date ASC;
    """, (player_id,))
    player_data["valuations"] = [dict(r) for r in cursor.fetchall()]

    # Transfers with fee ÷ value ratio
    cursor.execute("""
        SELECT transfer_date, transfer_season, from_club_name, to_club_name, transfer_fee, market_value_in_eur
        FROM transfers
        WHERE player_id = ?
        ORDER BY transfer_date DESC;
    """, (player_id,))
    transfers = []
    for r in cursor.fetchall():
        t = dict(r)
        fee = t.get("transfer_fee")
        mv = t.get("market_value_in_eur")
        if fee is not None and fee > 0 and mv is not None and mv > 0:
            t["ratio"] = f"{round(fee / mv, 2)}×"
        else:
            t["ratio"] = "Not counted"
        transfers.append(t)
    player_data["transfers"] = transfers

    conn.close()
    return player_data