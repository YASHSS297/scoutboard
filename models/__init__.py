from datetime import datetime
from models.base import db

class Competition(db.Model):
    __tablename__ = "competitions"

    competition_id = db.Column(db.String(32), primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    sub_type = db.Column(db.String(64))
    type = db.Column(db.String(64))
    country_name = db.Column(db.String(64))
    confederation = db.Column(db.String(32))

class Club(db.Model):
    __tablename__ = "clubs"

    club_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    domestic_competition_id = db.Column(db.String(32), db.ForeignKey("competitions.competition_id"), nullable=True)
    squad_size = db.Column(db.Integer)
    average_age = db.Column(db.Float)
    stadium_name = db.Column(db.String(128))
    last_season = db.Column(db.Integer)

class Player(db.Model):
    __tablename__ = "players"

    player_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False, index=True)
    position = db.Column(db.String(64), index=True)
    sub_position = db.Column(db.String(64))
    date_of_birth = db.Column(db.String(32))
    country_of_citizenship = db.Column(db.String(64))
    height_in_cm = db.Column(db.Float)
    foot = db.Column(db.String(16))
    current_club_id = db.Column(db.Integer, db.ForeignKey("clubs.club_id"), nullable=True)
    current_club_name = db.Column(db.String(128))
    current_club_domestic_competition_id = db.Column(db.String(32), nullable=True)
    market_value_in_eur = db.Column(db.Float)
    highest_market_value_in_eur = db.Column(db.Float)

class Game(db.Model):
    __tablename__ = "games"

    game_id = db.Column(db.Integer, primary_key=True)
    competition_id = db.Column(db.String(32), db.ForeignKey("competitions.competition_id"), nullable=True)
    season = db.Column(db.Integer, index=True)
    round = db.Column(db.String(64))
    date = db.Column(db.String(32), index=True)
    home_club_id = db.Column(db.Integer, nullable=True)
    away_club_id = db.Column(db.Integer, nullable=True)
    home_club_goals = db.Column(db.Integer)
    away_club_goals = db.Column(db.Integer)
    home_club_name = db.Column(db.String(128))
    away_club_name = db.Column(db.String(128))
    competition_type = db.Column(db.String(64))

class Appearance(db.Model):
    __tablename__ = "appearances"

    appearance_id = db.Column(db.String(64), primary_key=True)
    game_id = db.Column(db.Integer, index=True)
    player_id = db.Column(db.Integer, index=True)
    player_club_id = db.Column(db.Integer, nullable=True)
    date = db.Column(db.String(32))
    player_name = db.Column(db.String(128))
    competition_id = db.Column(db.String(32), index=True)
    goals = db.Column(db.Integer, default=0)
    assists = db.Column(db.Integer, default=0)
    minutes_played = db.Column(db.Integer, default=0)
    yellow_cards = db.Column(db.Integer, default=0)
    red_cards = db.Column(db.Integer, default=0)

    __table_args__ = (
        db.UniqueConstraint("player_id", "game_id", name="uq_player_game"),
    )

class Valuation(db.Model):
    __tablename__ = "valuations"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    player_id = db.Column(db.Integer, index=True)
    date = db.Column(db.String(32), index=True)
    market_value_in_eur = db.Column(db.Float)
    current_club_id = db.Column(db.Integer, nullable=True)
    current_club_name = db.Column(db.String(128))
    player_club_domestic_competition_id = db.Column(db.String(32), nullable=True)

    __table_args__ = (
        db.UniqueConstraint("player_id", "date", name="uq_player_valuation_date"),
    )

class Transfer(db.Model):
    __tablename__ = "transfers"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    player_id = db.Column(db.Integer, index=True)
    transfer_date = db.Column(db.String(32), index=True)
    transfer_season = db.Column(db.String(32), index=True)
    from_club_id = db.Column(db.Integer, nullable=True)
    to_club_id = db.Column(db.Integer, nullable=True)
    from_club_name = db.Column(db.String(128))
    to_club_name = db.Column(db.String(128))
    transfer_fee = db.Column(db.Float, default=0.0)
    market_value_in_eur = db.Column(db.Float, nullable=True)
    player_name = db.Column(db.String(128))

class Shortlist(db.Model):
    __tablename__ = "shortlist"

    shortlist_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    player_id = db.Column(db.Integer, db.ForeignKey("players.player_id"), unique=True, nullable=False)
    added_on = db.Column(db.DateTime, default=datetime.utcnow)