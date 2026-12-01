import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from services.metrics import compute_value_for_money

DB_PATH = Path("scoutboard.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def calculate_age(dob_str: Optional[str], ref_year: Optional[int] = None) -> Optional[int]:
    if not dob_str:
        return None
    try:
        birth_year = int(str(dob_str)[:4])
        target_year = ref_year if ref_year else datetime.now().year
        return max(15, target_year - birth_year)
    except ValueError:
        return None


def get_filter_options() -> Dict[str, List[Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()

    # Only include domestic leagues that have players with active appearances and market value data
    cursor.execute("""
        SELECT DISTINCT c.competition_id, c.name, c.country_name 
        FROM competitions c
        JOIN appearances a ON a.competition_id = c.competition_id
        JOIN players p ON p.player_id = a.player_id
        WHERE c.type = 'domestic_league'
          AND p.market_value_in_eur IS NOT NULL
          AND p.market_value_in_eur > 0
        ORDER BY c.country_name, c.name;
    """)
    competitions = [dict(row) for row in cursor.fetchall()]

    cursor.execute("SELECT DISTINCT season FROM games ORDER BY season DESC;")
    seasons = [row["season"] for row in cursor.fetchall()]

    cursor.execute("""
        SELECT DISTINCT position 
        FROM players 
        WHERE position IS NOT NULL AND position != '' AND position != 'Missing'
        ORDER BY position;
    """)
    positions = [row["position"] for row in cursor.fetchall()]

    conn.close()
    return {
        "competitions": competitions,
        "seasons": seasons,
        "positions": positions
    }


def get_dashboard_data(
    season: Optional[int] = 2023,
    competition_id: Optional[str] = None,
    position: Optional[str] = None,
    min_minutes: int = 900,
    limit: int = 150
) -> Dict[str, Any]:
    conn = get_db_connection()
    cursor = conn.cursor()

    conditions = ["g.competition_type = 'domestic_league'"]
    params = []

    if season:
        conditions.append("g.season = ?")
        params.append(season)
    if competition_id:
        conditions.append("a.competition_id = ?")
        params.append(competition_id)
    if position:
        conditions.append("p.position = ?")
        params.append(position)

    where_clause = " AND ".join(conditions)

    query = f"""
    WITH player_totals AS (
        SELECT 
            p.player_id,
            p.name,
            p.position,
            p.date_of_birth,
            p.current_club_name,
            p.market_value_in_eur,
            SUM(a.goals) AS total_goals,
            SUM(a.assists) AS total_assists,
            SUM(a.minutes_played) AS total_minutes
        FROM appearances a
        JOIN games g ON g.game_id = a.game_id
        JOIN players p ON p.player_id = a.player_id
        WHERE {where_clause}
        GROUP BY p.player_id, p.name, p.position, p.market_value_in_eur
        HAVING total_minutes >= ?
    ),
    ranked_metrics AS (
        SELECT 
            *,
            ROUND(((total_goals + total_assists) * 90.0) / total_minutes, 2) AS contrib_per_90,
            RANK() OVER (
                PARTITION BY position 
                ORDER BY ((total_goals + total_assists) * 90.0) / total_minutes DESC
            ) as pos_rank,
            PERCENT_RANK() OVER (
                PARTITION BY position 
                ORDER BY ((total_goals + total_assists) * 90.0) / total_minutes ASC
            ) as pos_percentile
        FROM player_totals
    )
    SELECT * FROM ranked_metrics
    ORDER BY contrib_per_90 DESC
    LIMIT ?;
    """
    params.extend([min_minutes, limit])
    cursor.execute(query, params)
    rows = cursor.fetchall()

    # Compute medians across filtered slice
    market_values = sorted([r["market_value_in_eur"] for r in rows if r["market_value_in_eur"] and r["market_value_in_eur"] > 0])
    median_val = market_values[len(market_values) // 2] if market_values else 0

    outputs = sorted([r["contrib_per_90"] for r in rows if r["contrib_per_90"] is not None])
    median_output = outputs[len(outputs) // 2] if outputs else 0

    players = []
    undervalued_players = []
    for r in rows:
        p = dict(r)
        m_val = p.get("market_value_in_eur")
        total_contrib = (p["total_goals"] or 0) + (p["total_assists"] or 0)
        percentile = int(round(p["pos_percentile"] * 100))

        p["age"] = calculate_age(p.get("date_of_birth"), season)
        p["total_contributions"] = total_contrib
        p["percentile_int"] = percentile
        p["value_for_money"] = compute_value_for_money(m_val, total_contrib)

        # Undervalued: above median output AND below median market value
        is_undervalued = (
            p["contrib_per_90"] >= median_output
            and m_val is not None
            and 0 < m_val < median_val
        )
        p["is_undervalued"] = is_undervalued
        players.append(p)
        if is_undervalued:
            undervalued_players.append(p)

    # Overall average Fee ÷ Value ratio
    cursor.execute("""
        SELECT ROUND(AVG(transfer_fee / market_value_in_eur), 2) AS avg_ratio
        FROM transfers
        WHERE transfer_fee > 0 AND market_value_in_eur > 0;
    """)
    avg_fee_ratio = cursor.fetchone()["avg_ratio"] or 1.0

    # Top 5 domestic leagues Fee ÷ Value bar chart
    cursor.execute("""
        SELECT 
            c.name AS league_name,
            ROUND(AVG(t.transfer_fee / t.market_value_in_eur), 2) AS ratio
        FROM transfers t
        JOIN clubs cl ON cl.club_id = t.to_club_id
        JOIN competitions c ON c.competition_id = cl.domestic_competition_id
        WHERE t.transfer_fee > 0 AND t.market_value_in_eur > 0
          AND c.competition_id IN ('GB1', 'ES1', 'IT1', 'L1', 'FR1')
        GROUP BY c.competition_id, c.name
        ORDER BY ratio DESC;
    """)
    league_ratios = [dict(r) for r in cursor.fetchall()]

    conn.close()
    return {
        "players": players,
        "undervalued_players": undervalued_players,
        "total_in_view": len(players),
        "median_market_value_m": round(median_val / 1e6, 1) if median_val else 0,
        "median_output": median_output,
        "avg_fee_ratio": avg_fee_ratio,
        "league_ratios": league_ratios
    }