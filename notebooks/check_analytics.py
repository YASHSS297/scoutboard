import sys
from pathlib import Path

# Add project root (D:\scoutboard) to Python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services.scouting import get_dashboard_data, get_filter_options
from services.transfers import get_transfer_overview

print("Checking filter options...")
filters = get_filter_options()
print(f"Competitions: {len(filters['competitions'])}, Seasons: {len(filters['seasons'])}, Positions: {filters['positions']}")

print("\nRunning Scouting Board query (Season 2023, Attackers, Min 900 mins)...")
results = get_scouting_board(season=2023, position="Attack", min_minutes=900, limit=5)

for p in results:
    flag = " [UNDERVALUED]" if p["is_undervalued"] else ""
    mv = f"€{p['market_value_in_eur']:,}" if p['market_value_in_eur'] else "N/A"
    print(f"Rank {p['pos_rank']}: {p['name']} ({p['current_club_name']}) - Per 90: {p['contrib_per_90']} | MV: {mv}{flag}")

print("\nChecking Transfers (Season 23/24)...")
transfers = get_transfer_overview(season="23/24", limit=3)
for t in transfers["top_transfers"]:
    print(f"{t['player_name']}: {t['from_club_name']} -> {t['to_club_name']} for €{t['transfer_fee']:,} (Val: €{t['market_value_in_eur']:,})")