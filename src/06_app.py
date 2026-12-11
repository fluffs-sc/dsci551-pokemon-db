"""

extension from demo's simple jupyter interface in 03
Gamer user interface to the pokedb MySQL database.

* no querying knowledge needed from user
* every answer is a live SQL query against MySQL (nothing hard-coded)
* pick from dropdowns/ type to search
* tick "Show the SQL" in the sidebar to see the exact SQL query, MySQL's EXPLAIN plan and the run time.

-->> streamlit run 06_app.py NOT python 06_app.py

## COME BACK TO:
- some of the results text is getting cut off in the web browser display of the app.
- assumes user knows the world of pokemon
- assumes user knows the games
    - insert an explainer page 
- pokemon drop down isnt in alphabet order why??
- units

"""

## IMPORTS 
import os
import time
import warnings

import pandas as pd
import pymysql
import streamlit as st

warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
# ---------------------------------------------------------------------------

## CONNECT TO MySQL SERVER
DB = dict(host=os.getenv("POKEDB_HOST", "localhost"),
          user=os.getenv("POKEDB_USER", "root"),
          password=os.getenv("POKEDB_PASSWORD", "pokemon551"),
          database="pokedb")
# ---------------------------------------------------------------------------

# CONFIG colours & pokemon characters
TYPE_COLORS = {
    "normal": "#A8A77A", "fire": "#EE8130", "water": "#6390F0", "electric": "#F7D02C",
    "grass": "#7AC74C", "ice": "#96D9D6", "fighting": "#C22E28", "poison": "#A33EA1",
    "ground": "#E2BF65", "flying": "#A98FF3", "psychic": "#F95587", "bug": "#A6B91A",
    "rock": "#B6A136", "ghost": "#735797", "dragon": "#6F35FC", "dark": "#705746",
    "steel": "#B7B7CE", "fairy": "#D685AD",
}
SPRITE = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/{}.png"
REAL_TYPES = "t.type_id < 10000 AND t.name <> 'stellar'"   # drop API-only types

st.set_page_config(page_title="Pokédex Explorer", page_icon="🔥", layout="wide")
# ---------------------------------------------------------------------------

## HELDER DEF FUNCTIONS
@st.cache_resource

# connect to pokedb
def connect():
    return pymysql.connect(**DB, autocommit=True)

# run the SQL query for the parameters; show SQL & EXPLAIN in expert mode
def run(sql, params=None, label=None):
    """Run a query live on MySQL. In expert mode also show SQL, EXPLAIN and time."""
    conn = connect()
    conn.ping()
    start = time.perf_counter()
    df = pd.read_sql(sql, conn, params=params)
    ms = (time.perf_counter() - start) * 1000
    if st.session_state.get("expert"):
        with st.expander(f"🔧 SQL behind {label or 'this result'}  ·  {len(df)} rows in {ms:.1f} ms"):
            with conn.cursor() as cur:
                shown = cur.mogrify(sql, params) if params else sql
            st.code(shown, language="sql")
            st.caption("EXPLAIN (MySQL's plan for this query)")
            st.dataframe(pd.read_sql("EXPLAIN " + sql, conn, params=params),
                         hide_index=True, width="stretch")
    return df

# clean names text
def nice(name):
    return name.replace("-", " ").title() if isinstance(name, str) else name

# generate stylised html tag with css
def badge(type_name):
    c = TYPE_COLORS.get(type_name, "#888")
    return (f"<span style='background:{c};color:white;padding:3px 12px;border-radius:12px;"
            f"font-weight:700;text-shadow:0 1px 1px #0006;margin-right:4px'>{type_name.upper()}</span>")

# iterate through a string and create stylised html tags for each
def badges(types_str):
    return "".join(badge(t) for t in str(types_str).split("/") if t)

# display cleaner, stylised table
def show_table(df, sprites=False):
    """Pretty table: nicer column names, optional sprite column."""
    df = df.copy()
    if sprites and "pokemon_id" in df:
        df.insert(0, "sprite", df["pokemon_id"].map(SPRITE.format))
    df = df.drop(columns=[c for c in ["pokemon_id"] if c in df])
    for col in ["name", "pokemon", "move", "ability"]:
        if col in df:
            df[col] = df[col].map(nice)
    df.columns = [c.replace("_", " ") for c in df.columns]
    cfg = {"sprite": st.column_config.ImageColumn("", width="small")}
    st.dataframe(df, hide_index=True, width="stretch", column_config=cfg)
# ---------------------------------------------------------------------------


## DROP DOWN LISTs FUNCT(from pokedb)
@st.cache_data
def type_list():
    return run(f"SELECT name FROM types t WHERE {REAL_TYPES} ORDER BY name")["name"].tolist()


@st.cache_data
def pokemon_list():
    return run("SELECT name FROM pokemon ORDER BY pokemon_id")["name"].tolist()


@st.cache_data
def move_list():
    return run("SELECT name FROM moves ORDER BY name")["name"].tolist()


@st.cache_data
def ability_list():
    return run("SELECT name FROM abilities ORDER BY name")["name"].tolist()


@st.cache_data
def game_list():
    return run("SELECT DISTINCT version_group FROM pokemon_moves")["version_group"].tolist()
# ---------------------------------------------------------------------------

## MORE FANCY APP DISPLAY LAYOUT STUFFS 
st.markdown(
    "<h1 style='margin-bottom:0'>🔥💧🌿 Pokédex Explorer</h1>"
    "<p style='color:#6B6B6B;margin-top:4px'>Pick anything from the menus. "
    "Every answer is a live query on the MySQL database.</p>", unsafe_allow_html=True)

with st.sidebar:
    st.header("⚙️ Settings")
    st.toggle("Expert mode: show the SQL, EXPLAIN plan and time", key="expert")
    st.caption("Novice? Leave it off. Expert? Turn it on to see exactly how MySQL answered.")

try:
    connect()
except Exception as e:  # human friendly message instead of a human hating stack trace
    st.error(f"Could not connect to MySQL ({e}). Is MySQL running and is the password in 06_app.py right?")
    st.stop()

TYPES, MONS, MOVES, GAMES = type_list(), pokemon_list(), move_list(), game_list()
ANY = "(any type)"

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["🔍 Look up a Pokémon", "💪 Find the strongest", "🤺 Who can learn the move?",
     "🛡️ Type interactions", "📜 Queries from report"])
# ---------------------------------------------------------------------------

## TAB 1 => LOOK UP A POKEMON CHARACTER
    # stats
    # profile numbers
    # what element types hurts it by multiplier
    # abilities
    # what moves it can learn by game and learn method 
with tab1:
    who = st.selectbox("Pokémon (type to search)", MONS, index=MONS.index("charizard")
                       if "charizard" in MONS else 0, format_func=nice)
    info = run("""SELECT p.pokemon_id, p.name, p.height / 10 AS height_m, p.weight / 10 AS weight_kg,
                         p.hp, p.attack, p.defense, p.special_attack, p.special_defense, p.speed,
                         p.base_stat_total,
                         GROUP_CONCAT(t.name ORDER BY pt.slot SEPARATOR '/') AS types
                  FROM pokemon p
                  JOIN pokemon_types pt ON pt.pokemon_id = p.pokemon_id
                  JOIN types t ON t.type_id = pt.type_id
                  WHERE p.name = %s
                  GROUP BY p.pokemon_id""", (who,), "the profile").iloc[0]
    left, right = st.columns([1, 2])
    with left:
        st.image(SPRITE.format(int(info.pokemon_id)), width=180)
        st.markdown(f"### {nice(info['name'])}", unsafe_allow_html=True)
        st.markdown(badges(info.types), unsafe_allow_html=True)
        st.caption(f"{info.height_m} m · {info.weight_kg} kg · base stat total **{info.base_stat_total}**")
    with right:
        stats = pd.DataFrame({"stat": ["HP", "Attack", "Defense", "Sp. Atk", "Sp. Def", "Speed"],
                              "value": [info.hp, info.attack, info.defense, info.special_attack,
                                        info.special_defense, info.speed]})
        st.bar_chart(stats, x="stat", y="value", horizontal=True, sort=False,
                     color=TYPE_COLORS.get(info.types.split("/")[0], "#2F3B45"), height=240)

    st.subheader("What hurts it, and what barely does")
    matchups = run(f"""SELECT t.name AS attacking_type,
                         CASE WHEN SUM(e.multiplier = 0) > 0 THEN 0
                              ELSE ROUND(EXP(SUM(LN(COALESCE(e.multiplier, 1)))), 2) END AS multiplier
                       FROM pokemon p
                       JOIN pokemon_types pt ON pt.pokemon_id = p.pokemon_id
                       CROSS JOIN types t
                       LEFT JOIN type_effectiveness e
                              ON e.attacking_type_id = t.type_id AND e.defending_type_id = pt.type_id
                       WHERE p.name = %s AND {REAL_TYPES}
                       GROUP BY t.name
                       HAVING multiplier <> 1
                       ORDER BY multiplier DESC, t.name""", (who,), "the matchups")
    groups = [("💀 4× damage", 4), ("⚠️ 2× damage", 2), ("🛡️ ½ damage", 0.5),
              ("🛡️ ¼ damage", 0.25), ("🚫 no damage", 0)]
    cols = st.columns(len(groups))
    for col, (title, m) in zip(cols, groups):
        hit = matchups[matchups.multiplier.astype(float) == m].attacking_type
        col.markdown(f"**{title}**<br>" + ("<br>".join(badge(t) for t in hit) or "—"),
                     unsafe_allow_html=True)

    st.subheader("Abilities")
    show_table(run("""SELECT ab.name AS ability,
                             IF(pa.is_hidden, 'hidden', 'normal') AS kind, ab.short_effect AS what_it_does
                      FROM pokemon p
                      JOIN pokemon_abilities pa ON pa.pokemon_id = p.pokemon_id
                      JOIN abilities ab ON ab.ability_id = pa.ability_id
                      WHERE p.name = %s ORDER BY pa.slot""", (who,), "the abilities"))

    st.subheader("Moves it learns")
    c1, c2 = st.columns(2)
    my_games = run("SELECT DISTINCT pm.version_group FROM pokemon_moves pm "
                   "JOIN pokemon p ON p.pokemon_id = pm.pokemon_id WHERE p.name = %s",
                   (who,), "the game list")["version_group"].tolist()
    if not my_games:
        st.info("No move data for this Pokémon.")
    else:
        game = c1.selectbox("Game", my_games[::-1], format_func=nice)
        how = c2.selectbox("How", ["level-up", "machine", "egg", "tutor"],
                           format_func=lambda m: {"level-up": "By levelling up", "machine": "By TM / TR",
                                                  "egg": "Egg move (breeding)", "tutor": "From a move tutor"}[m])
        show_table(run("""SELECT pm.level_learned_at AS level, m.name AS move, t.name AS type,
                                 m.damage_class AS category, m.power, m.accuracy, m.pp
                          FROM pokemon p
                          JOIN pokemon_moves pm ON pm.pokemon_id = p.pokemon_id
                          JOIN moves m ON m.move_id = pm.move_id
                          JOIN types t ON t.type_id = m.type_id
                          WHERE p.name = %s AND pm.version_group = %s AND pm.learn_method = %s
                          ORDER BY pm.level_learned_at, m.name""", (who, game, how), "the move list"))
# ---------------------------------------------------------------------------

## TAB 2 => STRONGEST POKEMON OF A TYPE
    # top 10 strongest
    # rank by stats/total
    # filter for min stats
with tab2:
    st.write("Which Pokémon are the strongest? Narrow it down by type and by the stats you care about.")
    c1, c2, c3 = st.columns(3)
    ptype = c1.selectbox("Type", [ANY] + TYPES, index=(TYPES.index("dragon") + 1) if "dragon" in TYPES else 0,
                         format_func=lambda t: t.title())
    sort_by = c2.selectbox("Rank by", ["base_stat_total", "hp", "attack", "defense",
                                       "special_attack", "special_defense", "speed"],
                           format_func=lambda s: "Total of all stats" if s == "base_stat_total" else nice(s))
    top_n = c3.slider("How many", 5, 50, 10)
    c4, c5 = st.columns(2)
    min_speed = c4.slider("Minimum Speed", 0, 200, 0)
    min_attack = c5.slider("Minimum Attack", 0, 200, 0)
    type_filter = "" if ptype == ANY else "AND p.pokemon_id IN (SELECT pt2.pokemon_id FROM pokemon_types pt2 " \
                                           "JOIN types t2 ON t2.type_id = pt2.type_id WHERE t2.name = %s)"
    params = ((ptype,) if ptype != ANY else ()) + (min_speed, min_attack, top_n)
    # sort_by comes from the fixed list above, so it is safe to put in the SQL text
    df = run(f"""SELECT p.pokemon_id, p.name,
                        GROUP_CONCAT(t.name ORDER BY pt.slot SEPARATOR '/') AS types,
                        p.base_stat_total AS total, p.hp, p.attack, p.defense,
                        p.special_attack AS sp_atk, p.special_defense AS sp_def, p.speed
                 FROM pokemon p
                 JOIN pokemon_types pt ON pt.pokemon_id = p.pokemon_id
                 JOIN types t ON t.type_id = pt.type_id
                 WHERE 1 = 1 {type_filter} AND p.speed >= %s AND p.attack >= %s
                 GROUP BY p.pokemon_id
                 ORDER BY p.{sort_by} DESC, p.name
                 LIMIT %s""", params, "this ranking")
    show_table(df, sprites=True)
# ---------------------------------------------------------------------------

# TAB 3 => WHUCH POKEMONS CAN LEARN MOVE X?
    # select a move
    # all pokemon who can learn the move
    # filter by pokemon typw
    # filter by min stat total
with tab3:
    st.write("Planning a team? Pick a move and see which Pokémon can learn it.")
    c1, c2, c3 = st.columns(3)
    move = c1.selectbox("Move (type to search)", MOVES,
                        index=MOVES.index("hydro-pump") if "hydro-pump" in MOVES else 0, format_func=nice)
    mtype = c2.selectbox("Pokémon type", [ANY] + TYPES, format_func=lambda t: t.title(), key="mt")
    min_bst = c3.slider("Minimum stat total", 0, 720, 0, step=10)
    mv = run("""SELECT m.name, t.name AS type, m.damage_class AS category, m.power, m.accuracy, m.pp
                FROM moves m JOIN types t ON t.type_id = m.type_id WHERE m.name = %s""",
             (move,), "the move card").iloc[0]
    st.markdown(f"**{nice(mv['name'])}** {badge(mv.type)} · {mv.category} · power {mv.power or '—'} · "
                f"accuracy {mv.accuracy or '—'} · PP {mv.pp or '—'}", unsafe_allow_html=True)
    type_filter = "" if mtype == ANY else "AND p.pokemon_id IN (SELECT pt2.pokemon_id FROM pokemon_types pt2 " \
                                          "JOIN types t2 ON t2.type_id = pt2.type_id WHERE t2.name = %s)"
    params = (move,) + ((mtype,) if mtype != ANY else ()) + (min_bst,)
    df = run(f"""SELECT p.pokemon_id, p.name,
                        (SELECT GROUP_CONCAT(t.name ORDER BY pt.slot SEPARATOR '/')
                         FROM pokemon_types pt JOIN types t ON t.type_id = pt.type_id
                         WHERE pt.pokemon_id = p.pokemon_id) AS types,
                        p.base_stat_total AS total,
                        GROUP_CONCAT(DISTINCT pm.learn_method ORDER BY pm.learn_method) AS learned_by,
                        COUNT(DISTINCT pm.version_group) AS num_games
                 FROM pokemon p
                 JOIN pokemon_moves pm ON pm.pokemon_id = p.pokemon_id
                 JOIN moves m ON m.move_id = pm.move_id
                 WHERE m.name = %s {type_filter} AND p.base_stat_total >= %s
                 GROUP BY p.pokemon_id
                 ORDER BY total DESC, p.name""", params, "this list")
    st.caption(f"{len(df)} Pokémon can learn it.")
    show_table(df, sprites=True)
# ---------------------------------------------------------------------------

# TAG 4: ATTACKING MOVE TYPES vs DEFENDING POKEMON TYPES -multiplier interaction
    # select the element type of a move
    # what type of pokemon is the move effective against - broken down by multiplier
    # all pokemon that take 4x damage from that move type
with tab4:
    st.write("Pick an attacking type to see who it crushes, and who shrugs it off.")
    atk = st.selectbox("Attacking type", TYPES, index=TYPES.index("ice") if "ice" in TYPES else 0,
                       format_func=lambda t: t.title())
    st.markdown(f"Attacking with {badge(atk)}", unsafe_allow_html=True)
    eff = run(f"""SELECT t.name AS defending_type, e.multiplier
                  FROM type_effectiveness e
                  JOIN types a ON a.type_id = e.attacking_type_id
                  JOIN types t ON t.type_id = e.defending_type_id
                  WHERE a.name = %s AND {REAL_TYPES}
                  ORDER BY e.multiplier DESC, t.name""", (atk,), "the type chart")
    c1, c2, c3 = st.columns(3)
    for col, (title, cond) in zip([c1, c2, c3], [("⚡ Super effective (2×)", eff.multiplier > 1),
                                                ("😐 Not very effective (½×)", (eff.multiplier < 1) & (eff.multiplier > 0)),
                                                ("🚫 No effect (0×)", eff.multiplier == 0)]):
        col.markdown(f"**{title}**<br>" + (" ".join(badge(t) for t in eff[cond].defending_type) or "—"),
                     unsafe_allow_html=True)
    st.subheader(f"Pokémon that take 4× damage from {atk.title()}")
    df = run("""SELECT p.pokemon_id, p.name, CONCAT(t1.name, '/', t2.name) AS types
                FROM pokemon p
                JOIN pokemon_types a ON a.pokemon_id = p.pokemon_id AND a.slot = 1
                JOIN pokemon_types b ON b.pokemon_id = p.pokemon_id AND b.slot = 2
                JOIN types t1 ON t1.type_id = a.type_id
                JOIN types t2 ON t2.type_id = b.type_id
                JOIN type_effectiveness e1 ON e1.defending_type_id = a.type_id
                JOIN type_effectiveness e2 ON e2.defending_type_id = b.type_id
                                          AND e2.attacking_type_id = e1.attacking_type_id
                JOIN types atk ON atk.type_id = e1.attacking_type_id
                WHERE atk.name = %s AND e1.multiplier * e2.multiplier = 4
                ORDER BY p.name""", (atk,), "the 4× list")
    if df.empty:
        st.info("Nobody! No dual type is doubly weak to this.")
    else:
        show_table(df, sprites=True)
# ---------------------------------------------------------------------------

# TAB%: (OTHER) QUERIES FROM THE REPORT
    # Q- 3,4,5,7,8,11
with tab5:
    st.write("The workload queries from the report, run live. "
             "Turn on **Expert mode** in the sidebar to see the SQL and plan for each.")
    q = st.selectbox("Question", [
        "Q3 · Average stat total for each type",
        "Q4 · Most common dual-type combinations",
        "Q5 · Pokémon with a given hidden ability",
        "Q7 · Pokémon that can learn the most moves",
        "Q8 · Types with the most weaknesses",
        "Experiment · Most level-up moves in one game (the index experiment)"])
    if q.startswith("Q3"):
        df = run(f"""SELECT t.name AS type, COUNT(*) AS num_pokemon,
                            ROUND(AVG(p.base_stat_total), 1) AS avg_stat_total
                     FROM pokemon p
                     JOIN pokemon_types pt ON pt.pokemon_id = p.pokemon_id
                     JOIN types t ON t.type_id = pt.type_id
                     WHERE {REAL_TYPES}
                     GROUP BY t.name ORDER BY avg_stat_total DESC""", label="Q3")
        st.bar_chart(df, x="type", y="avg_stat_total", sort="-avg_stat_total",
                     color="#EE8130", height=300)
        show_table(df)
    elif q.startswith("Q4"):
        show_table(run("""SELECT t1.name AS primary_type, t2.name AS secondary_type, COUNT(*) AS num_pokemon
                          FROM pokemon_types a
                          JOIN pokemon_types b ON b.pokemon_id = a.pokemon_id AND a.slot = 1 AND b.slot = 2
                          JOIN types t1 ON t1.type_id = a.type_id
                          JOIN types t2 ON t2.type_id = b.type_id
                          GROUP BY t1.name, t2.name
                          ORDER BY num_pokemon DESC LIMIT 10""", label="Q4"))
    elif q.startswith("Q5"):
        abl = ability_list()
        ab = st.selectbox("Hidden ability", abl, index=abl.index("regenerator") if "regenerator" in abl else 0,
                          format_func=nice)
        show_table(run("""SELECT p.pokemon_id, p.name AS pokemon,
                                 GROUP_CONCAT(t.name ORDER BY pt.slot SEPARATOR '/') AS types
                          FROM abilities ab
                          JOIN pokemon_abilities pa ON pa.ability_id = ab.ability_id
                          JOIN pokemon p ON p.pokemon_id = pa.pokemon_id
                          JOIN pokemon_types pt ON pt.pokemon_id = p.pokemon_id
                          JOIN types t ON t.type_id = pt.type_id
                          WHERE ab.name = %s AND pa.is_hidden = TRUE
                          GROUP BY p.pokemon_id, p.name ORDER BY p.name""", (ab,), "Q5"), sprites=True)
    elif q.startswith("Q7"):
        show_table(run("""SELECT p.pokemon_id, p.name, COUNT(DISTINCT pm.move_id) AS distinct_moves
                          FROM pokemon_moves pm
                          JOIN pokemon p ON p.pokemon_id = pm.pokemon_id
                          GROUP BY p.pokemon_id, p.name
                          ORDER BY distinct_moves DESC LIMIT 10""", label="Q7"), sprites=True)
    elif q.startswith("Q8"):
        show_table(run(f"""SELECT t.name AS defending_type, COUNT(*) AS num_types_weak_to
                           FROM type_effectiveness e
                           JOIN types t ON t.type_id = e.defending_type_id
                           WHERE e.multiplier > 1 AND {REAL_TYPES}
                           GROUP BY t.name ORDER BY num_types_weak_to DESC, t.name""", label="Q8"))
    else:
        g = st.selectbox("Game", GAMES[::-1], format_func=nice)
        show_table(run("""SELECT p.pokemon_id, p.name, COUNT(*) AS levelup_moves
                          FROM pokemon_moves pm
                          JOIN pokemon p ON p.pokemon_id = pm.pokemon_id
                          WHERE pm.version_group = %s AND pm.learn_method = 'level-up'
                          GROUP BY p.pokemon_id, p.name
                          ORDER BY levelup_moves DESC LIMIT 10""", (g,), "the experiment query"),
                   sprites=True)
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
