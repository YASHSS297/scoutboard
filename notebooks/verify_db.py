import sqlite3
from pathlib import Path

DB_PATH = Path("scoutboard.db")
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

print(f"Database File Size: {DB_PATH.stat().st_size / 1e6:.2f} MB")

# Check 1: Total appearances
cursor.execute("SELECT COUNT(*) FROM appearances;")
total_appearances = cursor.fetchone()[0]
print(f"Total appearances: {total_appearances:,}")

# Check 2: Orphan check (must be 0)
cursor.execute("""
    SELECT COUNT(*) FROM appearances a
    LEFT JOIN games g ON g.game_id = a.game_id
    WHERE g.game_id IS NULL;
""")
orphans = cursor.fetchone()[0]
print(f"Orphan appearances (game_id not in games): {orphans}")

# Check 3: Check a known player (e.g., Erling Haaland or Lionel Messi)
cursor.execute("""
    SELECT player_id, name, position, market_value_in_eur 
    FROM players 
    WHERE name LIKE '%Haaland%' OR name LIKE '%Messi%' 
    LIMIT 2;
""")
sample_players = cursor.fetchall()
print("\nSample player records:")
for p in sample_players:
    print(f"  ID: {p[0]} | Name: {p[1]} | Pos: {p[2]} | Market Value: €{p[3]:,}")

conn.close()