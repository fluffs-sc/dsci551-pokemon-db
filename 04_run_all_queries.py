"""
Step 4 -  10 Queries + EXPLAIN/ANALYSE 

run  all 10 queries from the proposal and print/return: 
  1. question in english
  2. SQL query
  3. first rows of result
  4. EXPLAIN = MySQL's plan w/o running the query
  5. EXPLAIN ANALYZE = MySQL runs the query & reports real rows + times
  6. median run time over X (=7) runs

* printed to screen/console & saved in query_results.txt
* sql queries and analysis run in MySQL
* printing and saving run in poython
"""

## IMPORTS 
import sys
import time
import pymysql
# ---------------------------------------------------------------------------

## GLOBAL VARS 
    # CONNECT TO MySQL SERVER
DB = dict(host="localhost", user="root", password="pokemon551", database="pokedb")

OUTFILE = "query_results.txt"
SHOW_ROWS = 15      # no. of result rows to print per query
REPEATS = 7         # no. of timed runs per query (median reported)

    # plug in values for queries
HIDDEN_ABILITY = "regenerator"     # Q5
POKEMON = "charizard"              # Q6
GAME = "scarlet-violet"            # Q6 <=> version group
WATER_MOVE = "hydro-pump"          # Q10 <=> power 110
MIN_BST = 500                      # Q10 base-stat-total threshold

    # filter out:
    #    type_id >= 10000 are fake API types (shadow, unknown), and 
    #    'stellar' is not a real battle type
REAL_TYPE = "{a}.type_id < 10000 AND {a}.name <> 'stellar'"

    # SQL QUERIES to run in MySQL
QUERIES = [
    ("Q1. Which 10 Pokemon have the highest total base stats among Dragon types?",
     """SELECT p.name, p.base_stat_total
FROM pokemon p
JOIN pokemon_types pt ON pt.pokemon_id = p.pokemon_id
JOIN types t          ON t.type_id     = pt.type_id
WHERE t.name = 'dragon'
ORDER BY p.base_stat_total DESC
LIMIT 10"""),

    ("Q2. Which Pokemon have base Speed above 100 and base Attack above 100?",
     """SELECT name, speed, attack, base_stat_total
FROM pokemon
WHERE speed > 100 AND attack > 100
ORDER BY base_stat_total DESC"""),

    ("Q3. What is the average base stat total for each type?",
     f"""SELECT t.name AS type, COUNT(*) AS num_pokemon,
       ROUND(AVG(p.base_stat_total), 1) AS avg_bst
FROM pokemon p
JOIN pokemon_types pt ON pt.pokemon_id = p.pokemon_id
JOIN types t          ON t.type_id     = pt.type_id
WHERE {REAL_TYPE.format(a='t')}
GROUP BY t.name
ORDER BY avg_bst DESC"""),

    ("Q4. Which dual-type combinations are most common?",
     """SELECT t1.name AS primary_type, t2.name AS secondary_type, COUNT(*) AS num_pokemon
FROM pokemon_types a
JOIN pokemon_types b ON b.pokemon_id = a.pokemon_id AND a.slot = 1 AND b.slot = 2
JOIN types t1 ON t1.type_id = a.type_id
JOIN types t2 ON t2.type_id = b.type_id
GROUP BY t1.name, t2.name
ORDER BY num_pokemon DESC
LIMIT 10"""),

    (f"Q5. Which Pokemon have the hidden ability '{HIDDEN_ABILITY}', and what are their types?",
     f"""SELECT p.name AS pokemon,
       GROUP_CONCAT(t.name ORDER BY pt.slot SEPARATOR '/') AS types
FROM abilities ab
JOIN pokemon_abilities pa ON pa.ability_id = ab.ability_id
JOIN pokemon p            ON p.pokemon_id  = pa.pokemon_id
JOIN pokemon_types pt     ON pt.pokemon_id = p.pokemon_id
JOIN types t              ON t.type_id     = pt.type_id
WHERE ab.name = '{HIDDEN_ABILITY}' AND pa.is_hidden = TRUE
GROUP BY p.pokemon_id, p.name
ORDER BY p.name"""),

    (f"Q6. Which Fire moves with power >= 90 can {POKEMON} learn by levelling up ({GAME}), by level?",
     f"""SELECT DISTINCT m.name AS move, m.power, pm.level_learned_at
FROM pokemon p
JOIN pokemon_moves pm ON pm.pokemon_id = p.pokemon_id
JOIN moves m          ON m.move_id     = pm.move_id
JOIN types t          ON t.type_id     = m.type_id
WHERE p.name = '{POKEMON}' AND t.name = 'fire' AND m.power >= 90
  AND pm.learn_method = 'level-up' AND pm.version_group = '{GAME}'
ORDER BY pm.level_learned_at"""),

    ("Q7. Which Pokemon learn the most distinct moves (across all games and methods)?",
     """SELECT p.name, COUNT(DISTINCT pm.move_id) AS distinct_moves
FROM pokemon_moves pm
JOIN pokemon p ON p.pokemon_id = pm.pokemon_id
GROUP BY p.pokemon_id, p.name
ORDER BY distinct_moves DESC
LIMIT 10"""),

    ("Q8. Which defending types are weak (multiplier above 1) to the most attacking types?",
     f"""SELECT d.name AS defending_type, COUNT(*) AS num_attacking_types_weak_to
FROM type_effectiveness e
JOIN types d ON d.type_id = e.defending_type_id
WHERE e.multiplier > 1 AND {REAL_TYPE.format(a='d')}
GROUP BY d.name
ORDER BY num_attacking_types_weak_to DESC, d.name"""),

    ("Q9. Which Pokemon are weak to Ice at a 4x multiplier?",
     """SELECT p.name, t1.name AS type1, t2.name AS type2
FROM pokemon p
JOIN pokemon_types a ON a.pokemon_id = p.pokemon_id AND a.slot = 1
JOIN pokemon_types b ON b.pokemon_id = p.pokemon_id AND b.slot = 2
JOIN types t1 ON t1.type_id = a.type_id
JOIN types t2 ON t2.type_id = b.type_id
JOIN type_effectiveness e1 ON e1.defending_type_id = a.type_id
JOIN type_effectiveness e2 ON e2.defending_type_id = b.type_id
                          AND e2.attacking_type_id = e1.attacking_type_id
JOIN types atk ON atk.type_id = e1.attacking_type_id
WHERE atk.name = 'ice' AND e1.multiplier * e2.multiplier = 4
ORDER BY p.name"""),

    (f"Q10. Water Pokemon that can learn '{WATER_MOVE}' (power > 90) with base stat total >= {MIN_BST}: "
     "name, base stat total, weight",
     f"""SELECT DISTINCT p.name, p.base_stat_total, p.weight
FROM pokemon p
JOIN pokemon_types pt ON pt.pokemon_id = p.pokemon_id
JOIN types t          ON t.type_id     = pt.type_id
JOIN pokemon_moves pm ON pm.pokemon_id = p.pokemon_id
JOIN moves m          ON m.move_id     = pm.move_id
WHERE t.name = 'water' AND m.name = '{WATER_MOVE}' AND m.power > 90
  AND p.base_stat_total >= {MIN_BST}
ORDER BY p.base_stat_total DESC"""),
]
# ---------------------------------------------------------------------------

## OPEN OUTPUT FILE TO WRITE TO
out = open(OUTFILE, "w", encoding="utf-8")
# ---------------------------------------------------------------------------

## HELPER PYTH FUNCTIONs

# print to console + save to ouput file
def say(text=""):
    """Print to the screen AND save to query_results.txt."""
    print(text)
    out.write(text + "\n")

# reformat sql query rows to plain txt tables
def table(cur, rows, limit=None):
    """Turn query rows into a simple text table."""
    cols = [d[0] for d in cur.description]
    shown = rows[:limit] if limit else rows
    data = [[("NULL" if v is None else str(v)) for v in r] for r in shown]
    widths = [max([len(c)] + [len(r[i]) for r in data]) for i, c in enumerate(cols)]
    lines = ["  ".join(c.ljust(w) for c, w in zip(cols, widths)),
             "  ".join("-" * w for w in widths)]
    lines += ["  ".join(v.ljust(w) for v, w in zip(r, widths)) for r in data]
    if limit and len(rows) > limit:
        lines.append(f"... ({len(rows) - limit} more rows)")
    return "\n".join(lines)
# ---------------------------------------------------------------------------

## RUN QUERIES + EXPLAIN/ANALYSE IN MySQL 
conn = pymysql.connect(**DB, autocommit=True)
cur = conn.cursor()
cur.execute("SELECT VERSION()")
version = cur.fetchone()[0]
IS_MARIADB = "MariaDB" in version # to catch/flag mariadb instead of Mysql
say(f"Connected to: {version}")
say(f"Run at: {time.strftime('%Y-%m-%d %H:%M:%S')}")

# see which indexes exist now, so the plans below make sense.
cur.execute("""SELECT table_name, index_name,
                      GROUP_CONCAT(column_name ORDER BY seq_in_index) AS columns_in_index
               FROM information_schema.statistics
               WHERE table_schema = 'pokedb'
               GROUP BY table_name, index_name
               ORDER BY table_name, index_name""")
say("\nIndexes currently in the database:")
say(table(cur, cur.fetchall()))

# loop through sql queries and gather summary outputs for each query
summary = []
for question, sql in QUERIES:
    say("\n" + "=" * 78)
    say(question)
    say("=" * 78)
    say(sql)

    # 1) the answer
    cur.execute(sql)
    rows = cur.fetchall()
    say(f"\n--- Result ({len(rows)} rows) ---")
    say(table(cur, rows, SHOW_ROWS))

    # 2) EXPLAIN: the plan MySQL *would* use (query is not run)
    cur.execute("EXPLAIN " + sql)
    say("\n--- EXPLAIN ---")
    say(table(cur, cur.fetchall()))

    # 3) EXPLAIN ANALYZE: MySQL runs it and reports actual rows and times
    #    (MariaDB spells this ANALYZE FORMAT=JSON)
    try:
        cur.execute(("ANALYZE FORMAT=JSON " if IS_MARIADB else "EXPLAIN ANALYZE ") + sql)
        analyze_out = cur.fetchall()[0][0]
    except pymysql.err.MySQLError as e:
        analyze_out = f"(EXPLAIN ANALYZE not available: {e})"
    say("\n--- EXPLAIN ANALYZE ---")
    say(analyze_out)

    # 4) median time over several runs
    times = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        cur.execute(sql)
        cur.fetchall()
        times.append((time.perf_counter() - start) * 1000)
    median_ms = sorted(times)[REPEATS // 2]
    say(f"\nMedian time over {REPEATS} runs: {median_ms:.2f} ms")
    summary.append((question.split(".")[0], len(rows), median_ms))

say("\n" + "=" * 78)
say("SUMMARY")
say("=" * 78)
say(f"{'query':<6} {'rows':>6} {'median_ms':>10}")
for q, n, ms in summary:
    say(f"{q:<6} {n:>6} {ms:>10.2f}")
# ---------------------------------------------------------------------------

## CLOSE file and MySQL server connection
out.close()
conn.close()
print(f"\nSaved everything to {OUTFILE}")
