# ScoutBoard — Player Scouting & Transfer Value Analytics

ScoutBoard is a full-stack Python football scouting and transfer analytics application built on the Transfermarkt dataset. It identifies undervalued players by comparing per-90 goal contributions (`(Goals + Assists) * 90 / Minutes`) and positional percentiles against estimated market values, while tracking historical transfer fee-to-valuation ratios across seasons and leagues.

## Tech Stack
- **Backend & Web Framework:** Python 3.14, Flask, SQLite3, SQLAlchemy
- **Data Processing & Visualization:** Pandas, Plotly (Python)
- **Frontend Styling:** Tabler UI (Bootstrap 5 CDN)
- **Testing:** Pytest

## Project Structure
```text
scoutboard/
├── app.py                  # Flask application factory & entry point
├── config.py               # Environment & database configuration
├── requirements.txt        # Python dependencies
├── data/                   # Raw Transfermarkt CSV files (gitignored)
├── importers/              # Chunked CSV-to-SQLite ETL loader & indexes
├── models/                 # SQLAlchemy ORM schema definitions
├── routes/                 # Thin Flask Blueprint controllers
├── services/               # Decoupled SQL/Python analytics & Plotly chart builders
├── templates/              # Jinja2 + Tabler UI templates
└── tests/                  # Unit and Flask integration tests (pytest)


## Dataset
Download the Transfermarkt dataset from <DATASET_LINK> and place these files in `data/raw/`:

- appearances.csv
- clubs.csv
- competitions.csv
- games.csv
- player_valuations.csv
- players.csv
- transfers.csv