import sqlite3
from pathlib import Path
from typing import Dict, Any, Optional

DB_PATH = Path("scoutboard.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_transfer_overview(season: Optional[str] = None, limit: int = 20) -> Dict[str, Any]:
    """Computes fee vs market value trends, available seasons, and top transfers for a season."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Fetch all available transfer seasons (with meaningful transfer activity)
    cursor.execute("""
        SELECT DISTINCT transfer_season
        FROM transfers
        WHERE transfer_season IS NOT NULL AND transfer_season != ''
          AND transfer_fee > 0
        ORDER BY transfer_season DESC;
    """)
    available_seasons = [row["transfer_season"] for row in cursor.fetchall()]

    # Default to 25/26 if present, otherwise most recent season
    if not season:
        season = "25/26" if "25/26" in available_seasons else (available_seasons[0] if available_seasons else "23/24")

    # 2. Top transfers for the selected season
    cursor.execute("""
        SELECT 
            player_id,
            player_name,
            from_club_name,
            to_club_name,
            transfer_season,
            transfer_fee,
            market_value_in_eur,
            ROUND(transfer_fee - market_value_in_eur, 2) AS fee_gap,
            ROUND(transfer_fee / market_value_in_eur, 2) AS fee_to_val_ratio
        FROM transfers
        WHERE transfer_fee > 0 AND market_value_in_eur > 0
          AND transfer_season = ?
        ORDER BY transfer_fee DESC
        LIMIT ?;
    """, (season, limit))
    top_transfers = [dict(row) for row in cursor.fetchall()]

    # 3. Season-over-season average Fee to Market Value ratio
    cursor.execute("""
        SELECT 
            transfer_season,
            COUNT(*) as transfer_count,
            ROUND(AVG(transfer_fee / market_value_in_eur), 2) as avg_ratio,
            ROUND(SUM(transfer_fee) / 1e6, 2) as total_spend_mil
        FROM transfers
        WHERE transfer_fee > 0 AND market_value_in_eur > 0
        GROUP BY transfer_season
        HAVING transfer_count > 50
        ORDER BY transfer_season DESC
        LIMIT 8;
    """)
    seasonal_trends = [dict(row) for row in cursor.fetchall()]

    conn.close()
    return {
        "top_transfers": top_transfers,
        "seasonal_trends": seasonal_trends,
        "available_seasons": available_seasons,
        "selected_season": season
    }