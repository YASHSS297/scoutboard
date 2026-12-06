import pytest
from services.metrics import (
    compute_goal_contributions,
    compute_contributions_per_90,
    compute_value_for_money,
    compute_fee_to_value_ratio,
    get_age_bracket,
)

def test_goal_contributions():
    assert compute_goal_contributions(10, 5) == 15
    assert compute_goal_contributions(0, 0) == 0

def test_contributions_per_90_valid():
    # 10 goals + 5 assists in 1800 minutes = 15 * 90 / 1800 = 0.75
    val = compute_contributions_per_90(goals=10, assists=5, minutes_played=1800, min_minutes_threshold=900)
    assert val == 0.75

def test_contributions_per_90_below_threshold():
    # Below 900 minutes should return None
    assert compute_contributions_per_90(goals=2, assists=1, minutes_played=450, min_minutes_threshold=900) is None

def test_contributions_per_90_zero_minutes():
    # Zero minutes must safely return None without throwing ZeroDivisionError
    assert compute_contributions_per_90(goals=0, assists=0, minutes_played=0) is None

def test_value_for_money():
    # €50M with 25 contributions = 2,000,000 per contribution
    assert compute_value_for_money(50_000_000, 25) == 2_000_000.0
    # Zero contributions must return None
    assert compute_value_for_money(50_000_000, 0) is None
    # None or 0 market value must return None
    assert compute_value_for_money(0, 10) is None

def test_fee_to_value_ratio():
    # Paid €60M for player valued at €40M -> 1.5 ratio
    assert compute_fee_to_value_ratio(60_000_000, 40_000_000) == 1.5
    # Free transfers (fee = 0) must return None
    assert compute_fee_to_value_ratio(0, 30_000_000) is None

def test_age_bracket():
    assert get_age_bracket(19) == "Under 21"
    assert get_age_bracket(23) == "21-24"
    assert get_age_bracket(27) == "25-28"
    assert get_age_bracket(32) == "29+"
    assert get_age_bracket(None) == "Unknown"