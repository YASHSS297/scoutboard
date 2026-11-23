import sys
import os
from pathlib import Path

# Disable SQLAlchemy compiled C-extensions
os.environ["DISABLE_SQLALCHEMY_CEXT"] = "1"

# Add project root (D:\scoutboard) to Python path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import time
import sqlite3
import pandas as pd

RAW_DIR = ROOT_DIR / "data" / "raw"
DB_PATH = ROOT_DIR / "scoutboard.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = OFF;")
    conn.execute("PRAGMA foreign_keys = OFF;")
    conn.execute("PRAGMA cache_size = -64000;")  # 64MB cache
    return conn

def create_schema(conn):
    print("Initializing database tables via SQLite DDL...")
    schema = """
    CREATE TABLE IF NOT EXISTS competitions (
        competition_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        sub_type TEXT,
        type TEXT,
        country_name TEXT,
        confederation TEXT
    );

    CREATE TABLE IF NOT EXISTS clubs (
        club_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        domestic_competition_id TEXT,
        squad_size INTEGER,
        average_age REAL,
        stadium_name TEXT,
        last_season INTEGER
    );

    CREATE TABLE IF NOT EXISTS players (
        player_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        position TEXT,
        sub_position TEXT,
        date_of_birth TEXT,
        country_of_citizenship TEXT,
        height_in_cm REAL,
        foot TEXT,
        current_club_id INTEGER,
        current_club_name TEXT,
        current_club_domestic_competition_id TEXT,
        market_value_in_eur REAL,
        highest_market_value_in_eur REAL
    );

    CREATE TABLE IF NOT EXISTS games (
        game_id INTEGER PRIMARY KEY,
        competition_id TEXT,
        season INTEGER,
        round TEXT,
        date TEXT,
        home_club_id INTEGER,
        away_club_id INTEGER,
        home_club_goals INTEGER,
        away_club_goals INTEGER,
        home_club_name TEXT,
        away_club_name TEXT,
        competition_type TEXT
    );

    CREATE TABLE IF NOT EXISTS appearances (
        appearance_id TEXT PRIMARY KEY,
        game_id INTEGER,
        player_id INTEGER,
        player_club_id INTEGER,
        date TEXT,
        player_name TEXT,
        competition_id TEXT,
        goals INTEGER DEFAULT 0,
        assists INTEGER DEFAULT 0,
        minutes_played INTEGER DEFAULT 0,
        yellow_cards INTEGER DEFAULT 0,
        red_cards INTEGER DEFAULT 0,
        UNIQUE(player_id, game_id)
    );

    CREATE TABLE IF NOT EXISTS valuations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        player_id INTEGER,
        date TEXT,
        market_value_in_eur REAL,
        current_club_name TEXT,
        current_club_id INTEGER,
        player_club_domestic_competition_id TEXT,
        UNIQUE(player_id, date)
    );

    CREATE TABLE IF NOT EXISTS transfers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        player_id INTEGER,
        transfer_date TEXT,
        transfer_season TEXT,
        from_club_id INTEGER,
        to_club_id INTEGER,
        from_club_name TEXT,
        to_club_name TEXT,
        transfer_fee REAL DEFAULT 0.0,
        market_value_in_eur REAL,
        player_name TEXT
    );

    CREATE TABLE IF NOT EXISTS shortlist (
        shortlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
        player_id INTEGER UNIQUE NOT NULL,
        added_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
    conn.executescript(schema)
    conn.commit()

def import_competitions(conn):
    print("\n[1/7] Importing competitions.csv...")
    t0 = time.time()
    df = pd.read_csv(RAW_DIR / "competitions.csv")
    cols = ["competition_id", "name", "sub_type", "type", "country_name", "confederation"]
    df = df[cols].drop_duplicates(subset=["competition_id"])
    df.to_sql("competitions", conn, if_exists="append", index=False)
    print(f"Loaded {len(df):,} rows into competitions in {time.time()-t0:.1f}s")
    return len(df), len(df), 0

def import_clubs(conn):
    print("\n[2/7] Importing clubs.csv...")
    t0 = time.time()
    df = pd.read_csv(RAW_DIR / "clubs.csv")
    cols = ["club_id", "name", "domestic_competition_id", "squad_size", "average_age", "stadium_name", "last_season"]
    df = df[cols].drop_duplicates(subset=["club_id"])
    df.to_sql("clubs", conn, if_exists="append", index=False)
    print(f"Loaded {len(df):,} rows into clubs in {time.time()-t0:.1f}s")
    return len(df), len(df), 0

def import_players(conn):
    print("\n[3/7] Importing players.csv...")
    t0 = time.time()
    df = pd.read_csv(RAW_DIR / "players.csv")
    cols = [
        "player_id", "name", "position", "sub_position", "date_of_birth",
        "country_of_citizenship", "height_in_cm", "foot", "current_club_id",
        "current_club_name", "current_club_domestic_competition_id",
        "market_value_in_eur", "highest_market_value_in_eur"
    ]
    raw_count = len(df)
    df = df[cols].drop_duplicates(subset=["player_id"])
    df.to_sql("players", conn, if_exists="append", index=False)
    rejected = raw_count - len(df)
    print(f"Loaded {len(df):,} rows into players (Rejected: {rejected}) in {time.time()-t0:.1f}s")
    return raw_count, len(df), rejected

def import_games(conn):
    print("\n[4/7] Importing games.csv...")
    t0 = time.time()
    df = pd.read_csv(RAW_DIR / "games.csv")
    cols = [
        "game_id", "competition_id", "season", "round", "date",
        "home_club_id", "away_club_id", "home_club_goals", "away_club_goals",
        "home_club_name", "away_club_name", "competition_type"
    ]
    raw_count = len(df)
    df = df[cols].drop_duplicates(subset=["game_id"])
    df.to_sql("games", conn, if_exists="append", index=False)
    rejected = raw_count - len(df)
    print(f"Loaded {len(df):,} rows into games (Rejected: {rejected}) in {time.time()-t0:.1f}s")
    valid_game_ids = set(df["game_id"])
    return raw_count, len(df), rejected, valid_game_ids

def import_appearances(conn, valid_game_ids, chunk_size=100_000):
    print("\n[5/7] Importing appearances.csv in chunks...")
    t0 = time.time()
    cols = [
        "appearance_id", "game_id", "player_id", "player_club_id", "date",
        "player_name", "competition_id", "goals", "assists",
        "minutes_played", "yellow_cards", "red_cards"
    ]
    total_raw = 0
    total_loaded = 0
    seen_ids = set()

    for i, chunk in enumerate(pd.read_csv(RAW_DIR / "appearances.csv", usecols=cols, chunksize=chunk_size)):
        total_raw += len(chunk)
        chunk = chunk.drop_duplicates(subset=["appearance_id"])
        chunk = chunk[~chunk["appearance_id"].isin(seen_ids)]
        chunk = chunk[chunk["game_id"].isin(valid_game_ids)]
        seen_ids.update(chunk["appearance_id"])

        chunk.to_sql("appearances", conn, if_exists="append", index=False)
        total_loaded += len(chunk)
        print(f"  Processed chunk {i+1} ({total_loaded:,} loaded so far)...")

    rejected = total_raw - total_loaded
    print(f"Loaded {total_loaded:,} rows into appearances (Rejected: {rejected:,}) in {time.time()-t0:.1f}s")
    return total_raw, total_loaded, rejected

def import_valuations(conn, chunk_size=100_000):
    print("\n[6/7] Importing player_valuations.csv in chunks...")
    t0 = time.time()
    cols = [
        "player_id", "date", "market_value_in_eur",
        "current_club_name", "current_club_id", "player_club_domestic_competition_id"
    ]
    total_raw = 0
    total_loaded = 0
    seen_keys = set()

    for i, chunk in enumerate(pd.read_csv(RAW_DIR / "player_valuations.csv", usecols=cols, chunksize=chunk_size)):
        total_raw += len(chunk)
        chunk["key"] = chunk["player_id"].astype(str) + "_" + chunk["date"].astype(str)
        chunk = chunk.drop_duplicates(subset=["key"])
        chunk = chunk[~chunk["key"].isin(seen_keys)]
        seen_keys.update(chunk["key"])
        chunk = chunk.drop(columns=["key"])

        chunk.to_sql("valuations", conn, if_exists="append", index=False)
        total_loaded += len(chunk)

    rejected = total_raw - total_loaded
    print(f"Loaded {total_loaded:,} rows into valuations (Rejected: {rejected:,}) in {time.time()-t0:.1f}s")
    return total_raw, total_loaded, rejected

def import_transfers(conn, chunk_size=100_000):
    print("\n[7/7] Importing transfers.csv in chunks...")
    t0 = time.time()
    cols = [
        "player_id", "transfer_date", "transfer_season", "from_club_id",
        "to_club_id", "from_club_name", "to_club_name", "transfer_fee",
        "market_value_in_eur", "player_name"
    ]
    total_raw = 0
    total_loaded = 0

    for i, chunk in enumerate(pd.read_csv(RAW_DIR / "transfers.csv", usecols=cols, chunksize=chunk_size)):
        total_raw += len(chunk)
        chunk.to_sql("transfers", conn, if_exists="append", index=False)
        total_loaded += len(chunk)

    print(f"Loaded {total_loaded:,} rows into transfers in {time.time()-t0:.1f}s")
    return total_raw, total_loaded, 0

def create_indexes(conn):
    print("\nBuilding performance indexes...")
    t0 = time.time()
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_appearances_player ON appearances(player_id);",
        "CREATE INDEX IF NOT EXISTS idx_appearances_game ON appearances(game_id);",
        "CREATE INDEX IF NOT EXISTS idx_appearances_comp ON appearances(competition_id);",
        "CREATE INDEX IF NOT EXISTS idx_games_season ON games(season);",
        "CREATE INDEX IF NOT EXISTS idx_games_comp ON games(competition_id);",
        "CREATE INDEX IF NOT EXISTS idx_valuations_player ON valuations(player_id);",
        "CREATE INDEX IF NOT EXISTS idx_transfers_player ON transfers(player_id);",
        "CREATE INDEX IF NOT EXISTS idx_players_pos ON players(position);"
    ]
    for idx_sql in indexes:
        conn.execute(idx_sql)
    conn.commit()
    print(f"Indexes created in {time.time()-t0:.1f}s")

def run_import():
    if DB_PATH.exists():
        print(f"Removing existing {DB_PATH.name} for a clean import...")
        DB_PATH.unlink()

    conn = get_connection()
    report = []

    try:
        create_schema(conn)

        report.append(("competitions", *import_competitions(conn)))
        report.append(("clubs", *import_clubs(conn)))
        report.append(("players", *import_players(conn)))

        g_raw, g_loaded, g_rej, valid_game_ids = import_games(conn)
        report.append(("games", g_raw, g_loaded, g_rej))

        report.append(("appearances", *import_appearances(conn, valid_game_ids)))
        report.append(("valuations", *import_valuations(conn)))
        report.append(("transfers", *import_transfers(conn)))

        create_indexes(conn)

        print("\n" + "="*55)
        print(f"{'Table':<16}{'Raw Rows':<14}{'Loaded':<14}{'Rejected':<10}")
        print("="*55)
        for table, raw, loaded, rej in report:
            print(f"{table:<16}{raw:<14,}{loaded:<14,}{rej:<10,}")
        print("="*55)

    finally:
        conn.close()

if __name__ == "__main__":
    run_import()