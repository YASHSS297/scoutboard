import sqlite3
from flask import Blueprint, render_template, request, redirect, url_for
from services.scouting import get_dashboard_data, get_filter_options
from services.transfers import get_transfer_overview
from services.player_profile import get_player_details
from services.shortlist import add_to_shortlist, remove_from_shortlist, get_shortlist_players
from services.charts import build_scouting_scatter, build_valuation_line_chart

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def dashboard():
    season = request.args.get("season", type=int, default=2023)
    comp_id = request.args.get("competition_id", default="")
    position = request.args.get("position", default="")
    min_minutes = request.args.get("min_minutes", type=int, default=900)

    filter_options = get_filter_options()
    dash = get_dashboard_data(
        season=season if season else None,
        competition_id=comp_id if comp_id else None,
        position=position if position else None,
        min_minutes=min_minutes,
        limit=150
    )

    scatter_chart = build_scouting_scatter(
        players=dash["players"],
        median_val_m=dash["median_market_value_m"],
        median_output=dash["median_output"]
    )

    return render_template(
        "dashboard.html",
        dash=dash,
        filters=filter_options,
        selected_season=season,
        selected_comp=comp_id,
        selected_pos=position,
        min_minutes=min_minutes,
        scatter_chart=scatter_chart
    )

@main_bp.route("/scout-list")
def scout_list():
    season = request.args.get("season", type=int, default=2023)
    comp_id = request.args.get("competition_id", default="")
    position = request.args.get("position", default="")
    min_minutes = request.args.get("min_minutes", type=int, default=900)

    filter_options = get_filter_options()
    dash = get_dashboard_data(
        season=season if season else None,
        competition_id=comp_id if comp_id else None,
        position=position if position else None,
        min_minutes=min_minutes,
        limit=100
    )
    return render_template(
        "scout_list.html",
        players=dash["players"],
        filters=filter_options,
        selected_season=season,
        selected_comp=comp_id,
        selected_pos=position,
        min_minutes=min_minutes
    )


@main_bp.route("/players")
def players_directory():
    q = request.args.get("q", default="").strip()
    conn = sqlite3.connect("scoutboard.db")
    conn.row_factory = sqlite3.Row
    if q:
        rows = conn.execute(
            "SELECT * FROM players WHERE name LIKE ? ORDER BY market_value_in_eur DESC LIMIT 50;",
            (f"%{q}%",)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM players WHERE market_value_in_eur IS NOT NULL ORDER BY market_value_in_eur DESC LIMIT 50;"
        ).fetchall()
    conn.close()
    return render_template("players.html", players=[dict(r) for r in rows], query=q)


@main_bp.route("/player/<int:player_id>")
def player_profile(player_id: int):
    player = get_player_details(player_id)
    if not player:
        return render_template("404.html"), 404
    valuation_chart = build_valuation_line_chart(player["valuations"], player["name"])
    return render_template("player_profile.html", player=player, valuation_chart=valuation_chart)

@main_bp.route("/compare")
def compare_view():
    p1_id = request.args.get("p1", type=int)
    p2_id = request.args.get("p2", type=int)

    conn = sqlite3.connect("scoutboard.db")
    conn.row_factory = sqlite3.Row
    all_players = [dict(r) for r in conn.execute(
        "SELECT player_id, name, current_club_name FROM players WHERE market_value_in_eur IS NOT NULL ORDER BY market_value_in_eur DESC LIMIT 250;"
    ).fetchall()]
    conn.close()

    player1 = get_player_details(p1_id) if p1_id else None
    player2 = get_player_details(p2_id) if p2_id else None

    return render_template(
        "compare.html",
        all_players=all_players,
        player1=player1,
        player2=player2,
        p1_id=p1_id,
        p2_id=p2_id
    )


@main_bp.route("/transfers")
def transfers_view():
    season = request.args.get("season", default=None)
    data = get_transfer_overview(season=season, limit=25)
    return render_template(
        "transfers.html",
        transfers=data["top_transfers"],
        trends=data["seasonal_trends"],
        available_seasons=data["available_seasons"],
        selected_season=data["selected_season"]
    )


@main_bp.route("/shortlist")
def shortlist_view():
    saved_players = get_shortlist_players()
    return render_template("shortlist.html", players=saved_players)


@main_bp.route("/shortlist/add/<int:player_id>", methods=["POST"])
def add_shortlist_item(player_id: int):
    add_to_shortlist(player_id)
    return redirect(request.referrer or url_for("main.dashboard"))


@main_bp.route("/shortlist/remove/<int:player_id>", methods=["POST"])
def remove_shortlist_item(player_id: int):
    remove_from_shortlist(player_id)
    return redirect(request.referrer or url_for("main.shortlist_view"))