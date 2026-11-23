"""
ScoutBoard Metric Definitions
Pure math and formulas; independent of web frameworks.
"""
from typing import Optional


def compute_goal_contributions(goals: int, assists: int) -> int:
    """Sum of goals and assists."""
    return max(0, goals) + max(0, assists)


def compute_contributions_per_90(
    goals: int, 
    assists: int, 
    minutes_played: int, 
    min_minutes_threshold: int = 900
) -> Optional[float]:
    """
    Computes (goals + assists) * 90 / minutes_played.
    Returns None if minutes_played is below threshold or zero to avoid noise.
    """
    if minutes_played < min_minutes_threshold or minutes_played <= 0:
        return None
    
    total_contrib = compute_goal_contributions(goals, assists)
    return round((total_contrib * 90.0) / minutes_played, 3)


def compute_value_for_money(market_value: Optional[float], goal_contributions: int) -> Optional[float]:
    """
    Computes market_value / goal_contributions.
    Lower is better (cheaper per goal involvement).
    Returns None if contributions <= 0 or market_value is invalid.
    """
    if not market_value or market_value <= 0 or goal_contributions <= 0:
        return None
    return round(market_value / goal_contributions, 2)


def compute_fee_to_value_ratio(
    transfer_fee: Optional[float], 
    market_value: Optional[float]
) -> Optional[float]:
    """
    Ratio of fee paid to player market value at transfer.
    Returns None for free transfers, loans, or missing values.
    """
    if not transfer_fee or transfer_fee <= 0:
        return None
    if not market_value or market_value <= 0:
        return None
    return round(transfer_fee / market_value, 2)


def get_age_bracket(age: Optional[int]) -> str:
    """Group players into standard scouting age brackets."""
    if age is None or age <= 0:
        return "Unknown"
    if age < 21:
        return "Under 21"
    elif age <= 24:
        return "21-24"
    elif age <= 28:
        return "25-28"
    else:
        return "29+"