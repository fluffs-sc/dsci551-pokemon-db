# dsci551-pokemon-db
Fall 2026 DSCI 551 final project

# Pokémon Team-Builder Database 
DSCI 551 Fall 2026
Grace Chowdhry

Desc: MySQL database built from PokéAPI data, with a query workload, an index experiment and query-plan analysis.

## What is in `/src/`

**`01_get_data.ipynb`**
asks PokéAPI for every instance of the "4 things" - type, move, ability and Pokémon; caches each response as JSON. Python only.
→ Output: `cache/` (not uploaded, about 238 MB; this notebook rebuilds it)

**`02_load_mysql.ipynb`**
runs `schema.sql`; flattens the JSON and loads the 8 tables; database shapes. Python for data cleaning, MySQL for creating database tables
→ Output: `pokedb` MySQL database; `db_stats.txt` under `/src`

**`03_demo.ipynb`**
Live Demo Presentation: sample queries; the index experiment on Q11; alternative index designs; sorting test; simple jupyter widget interface. python for displays, sql for queries
→ Output: plans and timings and widget in the notebook

**`04_run_all_queries.py`**
runs all 10 workload queries with EXPLAIN, EXPLAIN ANALYZE and median timings. SQL for the queries, python for house keeping. 
→ Output: `query_results.txt` under `/src`

**`05_report_figures.py`**
creates figures from the sql database. SQL to get the data, python to make+save the figs.
→ Output: 6 png in `report_figures/`

**`06_app.py`**
streamlit web app live queries against the database. SQL to query database, python+html+css housekeeping and web design (use streamlit run 06_app.py to run in terminal not python 06_app.py)
→ Output: web page at http://localhost:8501

**`schema.sql`**
drops and rebuilds the 8 tables in `pokedb`; details data types, primary and foreign keys.

**`requirements.txt`** only file not in `/src/` but in main directory with README.md
Python packages.


## How to run
1. Install MySQL using homebrew (the project used MySQL 26.7) and start the server.
2. Install the Python packages: `pip install -r requirements.txt`
3. Set the MySQL password. 02, 03 and 04 use the explicit `DB` dictionary at the top of each file. 05 and 06 read the `DB_PASSWORD` and `POKEDB_PASSWORD` environment variables. All default to `pokemon551`. 
4. Run order:
   1. `01_get_data.ipynb` (~5 mins first time, seconds if cache already present)
   2. `02_load_mysql.ipynb`
   3. `03_demo.ipynb`
   4. `python 04_run_all_queries.py`
   5. `python 05_report_figures.py`
   6. `streamlit run 06_app.py`

