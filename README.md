# IPL Analytics – IPL Player Performance Analytics Dashboard

An end-to-end sports data analytics, relational SQL, and interactive Business Intelligence project built to analyze Indian Premier League (IPL) player, team, season, and venue performance across 10 seasons (**2008–2017**, 636 matches, 150,460 ball-by-ball deliveries).

---

## Visual Demo & Walkthrough

- **Demo Video:** [Watch the Dashboard Walkthrough on Google Drive](https://drive.google.com/drive/folders/1Y6MBakN5A9tLYE6w5uswSgmvmVMw7l1x)

### 1. Overview
![Overview](assets/demo/01_overview.jpg)

### 2. Batting Analytics
![Batting Analytics](assets/demo/02_batting_analytics.jpg)

### 3. Bowling Analytics
![Bowling Analytics](assets/demo/03_bowling_analytics.jpg)

### 4. Player Comparison
![Player Comparison](assets/demo/04_player_comparison.jpg)

### 5. Season Analysis
![Season Analysis](assets/demo/05_season_analysis.jpg)

### 6. Team Analysis
![Team Analysis](assets/demo/06_team_analysis.jpg)

### 7. Venue Analysis
![Venue Analysis](assets/demo/07_venue_analysis.jpg)

---

## Key Features

- **Cricket-Accurate Data Cleaning (`src/data_cleaning.py`):** Preserves raw data, standardizes franchise naming (`Rising Pune Supergiants` → `Rising Pune Supergiant`), imputes verified missing city metadata (`Dubai`), repairs 10th-ball over wrapping collisions without deleting valid deliveries, and validates run arithmetic and referential integrity.
- **Automated EDA Suite (`src/eda.py`):** Generates 8 high-DPI Matplotlib/Seaborn charts and 4 interactive Plotly HTML dashboards in `reports/`.
- **Player Analytics Engine (`src/analytics.py`):** Computes career and season-level batting, bowling, `DENSE_RANK` leaderboards, and head-to-head player comparison tables adhering to official cricket scoring laws (wides excluded from balls faced, `retired hurt` excluded from dismissals, non-striker innings tracked, byes/leg-byes/penalty runs excluded from bowler runs conceded, and Super Overs separated from career totals).
- **Oracle SQL Warehouse Design (`sql/`):** Normalized 3NF Oracle 12c+ DDL, staging/ETL scripts, 6 analytical views, 10 analytical queries, reconciliation validation queries, and an ER diagram (`assets/ER_Diagram.png`).
- **Dark-Themed 7-Page Streamlit Dashboard (`app.py`, `pages/`):**
  1. **Overview** — Tournament KPIs, seasonal match/run trends, and franchise win leaderboard
  2. **Batting Analytics** — Top run scorers, averages, strike rates, fours, sixes, impact scatter, and player search
  3. **Bowling Analytics** — Top wicket takers, economy rates, bowling averages, strike rates, and control-vs-wickets scatter
  4. **Player Comparison** — Side-by-side KPIs, grouped comparisons, normalized skill radar, and season-by-season trajectory for any two players
  5. **Season Analysis** — Season champion, Orange & Purple Cap leaders, franchise standings, and player table
  6. **Team Analysis** — Matches played, wins, win percentage, multi-season trend, and wins heatmap
  7. **Venue Analysis** — Stadium frequency, average 1st vs. 2nd innings scores, and innings run box plots
  - Every page includes interactive filters and one-click CSV report downloads.
- **Power BI Ready Star Schema (`src/powerbi_prep.py`, `reports/powerbi_documentation.md`):** Normalized dimension/bridge CSVs (`dim_teams.csv`, `dim_players.csv`, `dim_seasons.csv`, `team_season_stats.csv`), DAX measure library, and a 6-page manual Power BI Desktop blueprint.

---

## Technologies Used

- **Language & Data Processing:** Python 3.14, Pandas, NumPy
- **Visualization & Dashboarding:** Streamlit, Plotly, Matplotlib, Seaborn
- **Database Design:** Oracle SQL (3NF DDL, Views, Analytic Window Functions, SQL*Loader / SQL Developer ETL)
- **BI Planning:** Microsoft Power BI (Star Schema & DAX specifications)
- **Version Control & Deployment Target:** Git, GitHub, Render

---

## Project Structure

```text
ipl-analytics/
├── .streamlit/
│   └── config.toml                # Dark sports-analytics Streamlit theme
├── Data/
│   ├── matches.csv                # Raw match records (636 rows, preserved)
│   ├── deliveries.csv             # Raw ball-by-ball records (150,460 rows, preserved)
│   ├── cleaned_matches.csv        # Cleaned matches (636 x 17)
│   ├── cleaned_deliveries.csv     # Cleaned deliveries + validation flags (150,460 x 24)
│   ├── batting_stats.csv          # Career batting KPIs (465 players)
│   ├── bowling_stats.csv          # Career bowling KPIs (356 bowlers)
│   ├── season_stats.csv           # Player-by-season KPIs & cap ranks (1,702 rows)
│   ├── player_rankings.csv        # Top 10 DENSE_RANK leaderboards (50 rows)
│   ├── player_comparison.csv      # Unified head-to-head profiles (495 players)
│   ├── dim_teams.csv              # Power BI Teams dimension (13 franchises)
│   ├── dim_players.csv            # Power BI Players dimension (547 players)
│   ├── dim_seasons.csv            # Power BI Seasons dimension (10 seasons)
│   └── team_season_stats.csv      # Power BI Team-Season summary (84 rows)
├── src/
│   ├── data_cleaning.py           # Phase 2 exploration, cleaning & validation
│   ├── eda.py                     # Phase 2 static & interactive EDA charts
│   ├── analytics.py               # Phase 3 cricket KPI & ranking engine
│   ├── dashboard_data.py          # Cached Streamlit loaders & filtered helpers
│   ├── ui_theme.py                # Shared dark UI cards, CSS & Plotly styling
│   └── powerbi_prep.py            # Phase 6 Star-Schema CSV builder
├── pages/
│   ├── 01_Overview.py
│   ├── 02_Batting_Analytics.py
│   ├── 03_Bowling_Analytics.py
│   ├── 04_Player_Comparison.py
│   ├── 05_Season_Analysis.py
│   ├── 06_Team_Analysis.py
│   └── 07_Venue_Analysis.py
├── sql/
│   ├── schema.sql                 # Oracle 12c+ DDL (6 tables, constraints, indexes)
│   ├── data_loading.sql           # Staging tables + SQL*Loader / ETL inserts
│   ├── views.sql                  # 6 reusable analytical views
│   ├── analysis_queries.sql       # 10 analytical queries with DENSE_RANK/ROW_NUMBER
│   └── validation_queries.sql     # Row-count and KPI reconciliation queries
├── assets/
│   └── ER_Diagram.png             # Relational database ER diagram
├── reports/
│   ├── 01_matches_per_season.png ... 08_dismissal_types.png
│   ├── interactive_*.html         # 4 interactive Plotly EDA dashboards
│   ├── data_quality_report.md
│   ├── kpi_definitions.md
│   ├── sql_documentation.md
│   ├── powerbi_documentation.md
│   └── final_project_report.md
├── app.py                         # Main Streamlit multipage entry point
├── render.yaml                    # Render Blueprint deployment config
├── .python-version                # Pinned Python version for Render (3.14.5)
├── requirements.txt               # Pinned Python dependencies
├── README.md                      # Project documentation
└── .gitignore                     # Git ignore rules
```

---

## Setup & Running Locally

1. **Create and activate a virtual environment (Windows PowerShell):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Run the data & analytics pipelines (optional — cleaned CSVs are already generated):**
   ```powershell
   python src\data_cleaning.py
   python src\analytics.py
   python src\eda.py
   python src\powerbi_prep.py
   ```

4. **Launch the Streamlit dashboard:**
   ```powershell
   streamlit run app.py
   ```
   Open `http://localhost:8501` in your browser.

---

## Deploying to Render

This repository includes [render.yaml](render.yaml), [.python-version](.python-version), and headless settings in [.streamlit/config.toml](.streamlit/config.toml) for one-click Blueprint or manual Web Service deployment on **Render**:

### Option A: Blueprint Deploy (Recommended)
1. Push your latest changes to GitHub (`<repository-url>`).
2. Log in to [Render](https://dashboard.render.com/) and click **New + -> Blueprint**.
3. Connect the `<owner>/<repository>` repository; Render automatically detects `render.yaml` (`runtime: python`, `PYTHON_VERSION: 3.14.5`, build `pip install -r requirements.txt`, start `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT`).
4. Click **Apply** to build and launch the public URL.

### Option B: Manual Web Service Setup
- **Runtime:** Python 3 (`3.14.5` via `.python-version`)
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT`

---
