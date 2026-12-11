"""
figures for the final report (trials & errs incl)

* reads pokedb from local MySQL
* saves 5 PNGs (300 dpi) to /report_figures/ in /src:
    * fig_type_effectiveness.png   attacker x defender multiplier heat map like matrix
    * fig_avg_bst_by_type.png      mean base stat total per type horzintl bars
    * fig_bst_histogram.png        histgrm distrbtn of base stat total
    * fig_stat_profile.png         1 pokes spider chart six base stats vs. dataset median
    * fig_example_record.png       1 pokemons profile card
    * fig_query_coverage.png.      which tables does each query use

"""

## IMPORTS
import argparse
import os
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
import numpy as np
import pandas as pd
import warnings
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
import pymysql
# ----------------------------------------------------------------


## CONFIG - colours pokémon inspired :) + gloabal vars
# internet said these colours were the usual colours; no specific sources searched that was too time consuming and not worth it
TYPE_COLORS = {
    "normal": "#A8A77A", "fire": "#EE8130", "water": "#6390F0", "electric": "#F7D02C",
    "grass": "#7AC74C", "ice": "#96D9D6", "fighting": "#C22E28", "poison": "#A33EA1",
    "ground": "#E2BF65", "flying": "#A98FF3", "psychic": "#F95587", "bug": "#A6B91A",
    "rock": "#B6A136", "ghost": "#735797", "dragon": "#6F35FC", "dark": "#705746",
    "steel": "#B7B7CE", "fairy": "#D685AD",
}
TYPES = list(TYPE_COLORS)          # kist of types from the color dict
INK = "#222222"                    # text colour
MUTED = "#6B6B6B"                  # colour for axis labels, notes
GRID = "#E3E3E3"                    # colour for grid 
NEUTRAL = "#5B6770"                # colour histogram

plt.rcParams.update({ # chart params/styl;e config
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
    "axes.labelcolor": INK, "axes.edgecolor": "#9A9A9A", "xtick.color": INK,
    "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.facecolor": "white",
})

## DATA GLOBAL VARS 
STATS = ["hp", "attack", "defense", "special_attack", "special_defense", "speed"]
STAT_LABELS = ["HP", "Attack", "Defense", "Sp. Atk", "Sp. Def", "Speed"]
QUERY_TABLES = {
    "Q1":  {"pokemon": 1, "pokemon_types": 1, "types": 1},
    "Q2":  {"pokemon": 1},
    "Q3":  {"pokemon": 1, "pokemon_types": 1, "types": 1},
    "Q4":  {"pokemon_types": 2, "types": 2},
    "Q5":  {"abilities": 1, "pokemon_abilities": 1, "pokemon": 1, "pokemon_types": 1, "types": 1},
    "Q6":  {"pokemon": 1, "pokemon_moves": 1, "moves": 1, "types": 1},
    "Q7":  {"pokemon_moves": 1, "pokemon": 1},
    "Q8":  {"type_effectiveness": 1, "types": 1},
    "Q9":  {"pokemon": 1, "pokemon_types": 2, "types": 3, "type_effectiveness": 2},
    "Q10": {"pokemon": 1, "pokemon_types": 1, "types": 1, "pokemon_moves": 1, "moves": 1},
    "Q11": {"pokemon_moves": 1, "pokemon": 1},   # experiment, run in 03_
}
ENTITY_TABLES = ["pokemon", "types", "abilities", "moves"]
LINK_TABLES = ["pokemon_types", "pokemon_abilities", "pokemon_moves", "type_effectiveness"]
# ---------------------------------------------------------------- 


## HELPER FUNCTIONS 
# helper fucntion = get darker shade of given colour , darker by a set factor
def darker(hex_color, f=0.65):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(b * f))

# help func = connect to mysql server and call pokedb to get data 
def load_mysql(pokemon_name):
    conn = pymysql.connect(host=os.getenv("DB_HOST", "localhost"), user=os.getenv("DB_USER", "root"),
                           password=os.getenv("DB_PASSWORD", "pokemon551"), database="pokedb")
    q = lambda sql, p=None: pd.read_sql(sql, conn, params=p) # helper func= retrun pd table for a sql query

        # get data from type_effectivenss
    eff = q("""SELECT a.name AS attacker, d.name AS defender, e.multiplier
               FROM type_effectiveness e
               JOIN types a ON a.type_id = e.attacking_type_id
               JOIN types d ON d.type_id = e.defending_type_id""")
    
        # get avg base stat total for each type of pokemon (not moves)
    avg = q("""SELECT t.name AS type, COUNT(*) AS n, AVG(p.base_stat_total) AS avg_bst
               FROM pokemon p
               JOIN pokemon_types pt ON pt.pokemon_id = p.pokemon_id
               JOIN types t ON t.type_id = pt.type_id
               GROUP BY t.name""")

        # get stats for stats for all pokemons
    stats = q("SELECT " + ", ".join(STATS) + ", base_stat_total FROM pokemon")

        # get a row for a pokemon, stop w/mesg is pokemon isnt found
    row = q("SELECT * FROM pokemon WHERE name = %s", (pokemon_name,))
    if row.empty:
        raise SystemExit(f"No Pokemon named '{pokemon_name}' in pokedb.pokemon")

        # get types 
    types = q("""SELECT t.name FROM pokemon_types pt JOIN types t ON t.type_id = pt.type_id
                 WHERE pt.pokemon_id = %s ORDER BY pt.slot""", (int(row.pokemon_id[0]),))
    conn.close() 
    return dict(eff=eff, avg=avg, stats=stats, row=row.iloc[0].to_dict(), types=list(types.name))

# helper func = fig => attack type vs defend type multip heat like grid
def fig_effectiveness(d, out):
    m = pd.DataFrame(1.0, index=TYPES, columns=TYPES) # initalze df
    for r in d["eff"].itertuples(): # iterate throygh type combos to fill grid
        if r.attacker in m.index and r.defender in m.columns:
            m.loc[r.attacker, r.defender] = float(r.multiplier)
    cmap = {0.0: "#3A3A3A", 0.5: "#8FB0D8", 1.0: "#F5F5F5", 2.0: "#D9725B"}
    fig, ax = plt.subplots(figsize=(7.2, 6.8))
    for i, a in enumerate(TYPES):
        for j, df in enumerate(TYPES):
            v = m.loc[a, df]
            ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, facecolor=cmap[v], edgecolor="white", lw=1.2))
            if v != 1.0:
                ax.text(j, i, {0.0: "0", 0.5: "½", 2.0: "2"}[v], ha="center", va="center", fontsize=7,
                        color="white" if v == 0.0 else INK)
    ax.set_xlim(-0.5, len(TYPES) - 0.5); ax.set_ylim(len(TYPES) - 0.5, -0.5)
    ax.set_xticks(range(len(TYPES))); ax.set_xticklabels(TYPES, rotation=60, ha="left")
    ax.set_yticks(range(len(TYPES))); ax.set_yticklabels(TYPES)
    ax.xaxis.tick_top(); ax.xaxis.set_label_position("top")
    ax.tick_params(length=0, pad=10)
    ax.tick_params(axis="y", pad=16)
    for s in ax.spines.values(): s.set_visible(False)
    for i, name in enumerate(TYPES):   # colour swatches beside labels
        ax.add_patch(Rectangle((-0.95, i - 0.25), 0.3, 0.5, color=TYPE_COLORS[name], clip_on=False))
        ax.add_patch(Rectangle((i - 0.25, -0.95), 0.5, 0.3, color=TYPE_COLORS[name], clip_on=False))
    ax.set_xlabel("Defending type", labelpad=8); ax.set_ylabel("Attacking type")
    handles = [Rectangle((0, 0), 1, 1, facecolor=cmap[k], edgecolor="#BBBBBB", lw=0.5) for k in (0.0, 0.5, 1.0, 2.0)]
    ax.legend(handles, ["0× (no effect)", "0.5×", "1× (not stored)", "2×"], loc="upper center",
              bbox_to_anchor=(0.5, -0.02), ncol=4, frameon=False, handlelength=1.2)
    fig.savefig(out / "fig_type_effectiveness.png"); plt.close(fig)

# helper func = fig => avg base stat tot by types horz bars
def fig_avg_bst(d, out):
    a = d["avg"][d["avg"].type.isin(TYPES)].sort_values("avg_bst")
    fig, ax = plt.subplots(figsize=(6.5, 5.2))
    y = np.arange(len(a))
    ax.barh(y, a.avg_bst, height=0.72, color=[TYPE_COLORS[t] for t in a.type],
            edgecolor=[darker(TYPE_COLORS[t]) for t in a.type], linewidth=0.6)
    ax.set_yticks(y); ax.set_yticklabels([f"{t}  (n={n})" for t, n in zip(a.type, a.n)])
    for yi, v in zip(y, a.avg_bst):
        ax.text(v + 4, yi, f"{v:.1f}", va="center", fontsize=8, color=INK)
    lo = max(0, int(a.avg_bst.min() // 50 * 50) - 50)
    ax.set_xlim(lo, a.avg_bst.max() + 40)
    ax.set_xlabel("Mean base stat total")
    ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.text(0, -0.13, f"Note: x-axis starts at {lo}. A dual-type Pokémon is counted under both of its types.",
            transform=ax.transAxes, fontsize=7.5, color=MUTED)
    fig.savefig(out / "fig_avg_bst_by_type.png"); plt.close(fig)

# helper func = fig => base stat tot histo
def fig_hist(d, out):
    bst = d["stats"].base_stat_total.astype(float)
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    bins = np.arange(150, bst.max() + 25, 20)
    ax.hist(bst, bins=bins, color=NEUTRAL, edgecolor="white", linewidth=1)
    med = bst.median()
    ax.axvline(med, color=INK, lw=1, ls="--")
    ax.text(med + 6, ax.get_ylim()[1] * 0.93, f"median = {med:.0f}", fontsize=8, color=INK)
    ax.set_xlabel("Base stat total"); ax.set_ylabel("Number of Pokémon")
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.text(0, -0.22, f"n = {len(bst):,} rows of pokemon (includes alternate forms). Bin width = 20.",
            transform=ax.transAxes, fontsize=7.5, color=MUTED)
    fig.savefig(out / "fig_bst_histogram.png"); plt.close(fig)

# helper func = fig =>  spider stats charts for 1 pokemon vs avg
def fig_radar(d, out):
    r, t1 = d["row"], d["types"][0]
    vals = [float(r[s]) for s in STATS]
    meds = [float(d["stats"][s].median()) for s in STATS]
    ang = np.linspace(0, 2 * np.pi, len(STATS), endpoint=False).tolist()
    close = lambda v: v + v[:1]
    fig, ax = plt.subplots(figsize=(4.6, 4.6), subplot_kw=dict(polar=True))
    ax.set_theta_offset(np.pi / 2); ax.set_theta_direction(-1)
    top = max(150, int(np.ceil(max(vals) / 50) * 50))
    ax.set_ylim(0, top)
    ax.plot(close(ang), close(meds), color=MUTED, lw=1.2, ls="--", label="Median of all Pokémon")
    ax.plot(close(ang), close(vals), color=darker(TYPE_COLORS[t1]), lw=2, label=r["name"])
    ax.fill(close(ang), close(vals), color=TYPE_COLORS[t1], alpha=0.25)
    ax.set_xticks(ang); ax.set_xticklabels([f"{l}\n{v:.0f}" for l, v in zip(STAT_LABELS, vals)])
    ax.set_yticks(range(50, top + 1, 50)); ax.set_yticklabels([str(v) for v in range(50, top + 1, 50)],
                                                                fontsize=7, color=MUTED)
    ax.grid(color=GRID); ax.spines["polar"].set_color(GRID)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=2, frameon=False)
    fig.savefig(out / "fig_stat_profile.png"); plt.close(fig)

# helper func = fig => profile "card" for a pokemon
def fig_card(d, out):
    r, types = d["row"], d["types"]
    fig = plt.figure(figsize=(6.5, 2.7))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 100); ax.set_ylim(0, 42); ax.axis("off")
    ax.add_patch(FancyBboxPatch((1, 1), 98, 40, boxstyle="round,pad=0,rounding_size=1.5",
                                facecolor="white", edgecolor="#BBBBBB", lw=0.8))
    ax.add_patch(Rectangle((1, 35.5), 98, 0.35, color=TYPE_COLORS[types[0]]))
    ax.text(3.5, 38.2, f"#{int(r['pokemon_id']):04d}", fontsize=10, color=MUTED, va="center", family="DejaVu Sans Mono")
    nm = ax.text(13.5, 38.2, r["name"], fontsize=12, weight="bold", va="center")
    bb = nm.get_window_extent(fig.canvas.get_renderer()).transformed(ax.transData.inverted())
    x = bb.x1 + 2
    for t in types:   # type pills
        w = 1.05 * len(t) + 3
        ax.add_patch(FancyBboxPatch((x, 36.6), w, 3.2, boxstyle="round,pad=0,rounding_size=1.4",
                                    facecolor=TYPE_COLORS[t], edgecolor="none"))
        ax.text(x + w / 2, 38.2, t, ha="center", va="center", fontsize=7.5, color=INK)
        x += w + 1.5
    ax.text(97, 38.2, "pokemon JOIN pokemon_types", ha="right", va="center", fontsize=7.5, color=MUTED,
            family="DejaVu Sans Mono")
    # left column: scalar attributes
    attrs = [("height", f"{r['height']} dm"), ("weight", f"{r['weight']} hg"),
             ("base_experience", "NULL" if pd.isna(r["base_experience"]) else f"{int(r['base_experience'])}"),
             ("base_stat_total", f"{int(r['base_stat_total'])}"),
             ("type (slot 1, 2)", ", ".join(types))]
    for i, (k, v) in enumerate(attrs):
        y = 30.5 - i * 6
        ax.text(3.5, y, k, fontsize=8, color=MUTED, family="DejaVu Sans Mono", va="center")
        ax.text(36, y, v, fontsize=8.5, ha="right", va="center")
    ax.plot([39, 39], [4, 33], color=GRID, lw=1)
    # right column: six stat bars (scale 0-255)
    for i, (s, lab) in enumerate(zip(STATS, STAT_LABELS)):
        y = 30.5 - i * 5
        v = float(r[s])
        ax.text(42, y, lab, fontsize=8, color=MUTED, va="center")
        ax.text(57, y, f"{v:.0f}", fontsize=8.5, ha="right", va="center")
        ax.add_patch(Rectangle((59, y - 1.1), 37, 2.2, color="#EFEFEF"))
        ax.add_patch(Rectangle((59, y - 1.1), 37 * v / 255, 2.2, color=TYPE_COLORS[types[0]]))
    ax.text(96, 2.8, "bar scale 0-255", ha="right", fontsize=6.5, color=MUTED)
    fig.savefig(out / "fig_example_record.png"); plt.close(fig)

# helper func=> fig queries vs table coverage
def fig_query_coverage(d, out):
    tables = ENTITY_TABLES + LINK_TABLES
    queries = list(QUERY_TABLES)
    fig, ax = plt.subplots(figsize=(6.8, 4.6))
    for i, q in enumerate(queries):
        used = QUERY_TABLES[q]
        for j, t in enumerate(tables):
            k = used.get(t, 0)
            if k:
                color = "#2F3B45" if t in ENTITY_TABLES else "#EE8130"
                ax.scatter(j, i, s=150, color=color, zorder=3)
                if k > 1:   # self-join: show how many copies
                    ax.text(j, i, f"{k}", ha="center", va="center", fontsize=7,
                            color="white", weight="bold", zorder=4)
        # right-hand column: number of joins = table references - 1
        joins = sum(used.values()) - 1
        ax.text(len(tables) - 0.2, i, f"{joins}", ha="center", va="center", fontsize=8.5, color=INK)
    # bottom row: how many queries use each table
    for j, t in enumerate(tables):
        n = sum(t in QUERY_TABLES[q] for q in queries)
        ax.text(j, len(queries) - 0.2, f"{n}", ha="center", va="center", fontsize=8.5, color=INK)
    ax.text(len(tables) - 0.2, len(queries) - 0.2, "joins ↑", ha="center", va="center", fontsize=8, color=MUTED)
    ax.text(-0.9, len(queries) - 0.2, "queries using it", ha="right", va="center", fontsize=8, color=MUTED)

    ax.set_xticks(range(len(tables))); ax.set_xticklabels(tables, rotation=40, ha="left")
    ax.set_yticks(range(len(queries))); ax.set_yticklabels(queries)
    ax.xaxis.tick_top()
    ax.set_xlim(-0.6, len(tables) + 0.2); ax.set_ylim(len(queries) + 0.3, -0.6)
    ax.axvline(len(ENTITY_TABLES) - 0.5, color="#BBBBBB", lw=0.8, ls="--")  # entity | linking
    for i in range(len(queries)):
        ax.axhline(i, color=GRID, lw=0.6, zorder=1)
    for j in range(len(tables)):
        ax.axvline(j, color=GRID, lw=0.6, zorder=1)
    ax.axhline(len(queries) - 0.6, color="#9A9A9A", lw=0.8)
    ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)
    h = [plt.Line2D([], [], marker="o", ls="", color="#2F3B45", ms=8, label="entity table"),
         plt.Line2D([], [], marker="o", ls="", color="#EE8130", ms=8, label="linking table")]
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=2, frameon=False)
    ax.text(0, -0.13, "Number inside a dot = the query uses that table that many times (self-join). Right column = number of JOINs.",
            transform=ax.transAxes, fontsize=7.5, color=MUTED)
    fig.savefig(out / "fig_query_coverage.png"); plt.close(fig)

# ----------------------------------------------------------------

## MAIN FUNCT 
    # set default arguments, allows for python file.py -- args 
    # make output dir
    # run all helper functions to 
    # load data 
    # create 5 figs 
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pokemon", default="shedinja") # default pokemon shedinja, eternatus-eternamax, magikarp
    ap.add_argument("--out", default="report_figures") # output folder
    a = ap.parse_args() 
    out = pathlib.Path(a.out); out.mkdir(exist_ok=True) # create outpiut fold if no exist
    d = load_mysql(a.pokemon) # load data got from querying pokedb in mysql
    for f in (fig_effectiveness, fig_avg_bst, fig_hist, fig_radar, fig_card, fig_query_coverage):# loop through helper fig funcs to create +save 
        f(d, out)
    print("Saved to", out.resolve())


if __name__ == "__main__":
    main()

# ----------------------------------------------------------------
# ----------------------------------------------------------------
# ----------------------------------------------------------------