import sqlite3
import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def get_sample_player_id() -> int:
    conn = sqlite3.connect("scoutboard.db")
    row = conn.execute(
        "SELECT player_id FROM players WHERE market_value_in_eur IS NOT NULL LIMIT 1;"
    ).fetchone()
    conn.close()
    return row[0] if row else 1


def test_dashboard_route(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Dashboard" in res.data
    assert b"Output against market value" in res.data


def test_dashboard_with_filters(client):
    res = client.get("/?season=2023&competition_id=GB1&position=Attack&min_minutes=900")
    assert res.status_code == 200


def test_scout_list_route(client):
    res = client.get("/scout-list")
    assert res.status_code == 200
    assert b"Scout list" in res.data


def test_players_directory_and_search(client):
    res = client.get("/players?q=a")
    assert res.status_code == 200
    assert b"Players" in res.data


def test_player_profile_valid_and_404(client):
    pid = get_sample_player_id()
    res = client.get(f"/player/{pid}")
    assert res.status_code == 200
    assert b"Market value over time" in res.data

    res_404 = client.get("/player/999999999")
    assert res_404.status_code == 404


def test_compare_route(client):
    pid = get_sample_player_id()
    res = client.get(f"/compare?p1={pid}&p2={pid}")
    assert res.status_code == 200
    assert b"Head-to-Head Player Comparison" in res.data


def test_transfers_route_with_season(client):
    res = client.get("/transfers?season=24/25")
    assert res.status_code == 200
    assert b"Top Transfers (Season 24/25)" in res.data


def test_shortlist_add_and_remove_workflow(client):
    pid = get_sample_player_id()

    res_add = client.post(f"/shortlist/add/{pid}", follow_redirects=True)
    assert res_add.status_code == 200

    res_view = client.get("/shortlist")
    assert res_view.status_code == 200

    res_rem = client.post(f"/shortlist/remove/{pid}", follow_redirects=True)
    assert res_rem.status_code == 200