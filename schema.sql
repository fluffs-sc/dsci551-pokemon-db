-- =========================================================
-- Pokémon database SQL schema 
-- run in script 2 which flattens the cache json data 
--      gathered from script 1 into the organised tables
-- =========================================================



DROP DATABASE IF EXISTS pokedb;
CREATE DATABASE pokedb CHARACTER SET utf8mb4; -- full 4B unicode for unusual chars in names incl chinese, korean, japanse chars
USE pokedb;


-- MAIN 4 THINGS TABLES 

-- One row per *Pokémon* (including alternate forms)
CREATE TABLE pokemon (
    pokemon_id       INT UNSIGNED PRIMARY KEY,
    name             VARCHAR(60)  NOT NULL UNIQUE,
    height           SMALLINT UNSIGNED,          -- decimetres from API docs, avoid decimals
    weight           SMALLINT UNSIGNED,          -- hectograms from API docs, avoid decimals
    base_experience  SMALLINT UNSIGNED NULL,     -- missing for some forms
    hp               TINYINT UNSIGNED NOT NULL,  -- all stats are in [1,255]
    attack           TINYINT UNSIGNED NOT NULL,
    defense          TINYINT UNSIGNED NOT NULL,
    special_attack   TINYINT UNSIGNED NOT NULL,
    special_defense  TINYINT UNSIGNED NOT NULL,
    speed            TINYINT UNSIGNED NOT NULL,
    -- MySQL adds the six stats up for us and stores the result
    base_stat_total  SMALLINT UNSIGNED AS
        (hp + attack + defense + special_attack + special_defense + speed) STORED
);

-- 21 elemental *types* (fire, water, dragon, ...)
    -- one row per element
CREATE TABLE types ( 
    type_id   INT UNSIGNED PRIMARY KEY, -- unique ID for each element type, pk unique default
    name      VARCHAR(20)  NOT NULL UNIQUE -- max 8 char names
);

-- one row per passive operk/ *ability*
CREATE TABLE abilities (
    ability_id    INT UNSIGNED PRIMARY KEY,
    name          VARCHAR(60) NOT NULL UNIQUE,
    generation    VARCHAR(20),
    short_effect  TEXT
);

-- one row per  *move*
CREATE TABLE moves (
    move_id       INT UNSIGNED PRIMARY KEY,
    name          VARCHAR(60) NOT NULL UNIQUE,
    type_id       INT UNSIGNED NOT NULL,
    power         SMALLINT UNSIGNED NULL,   -- NULL for status moves (e.g. Growl)
    accuracy      TINYINT UNSIGNED NULL,    -- NULL for moves that never miss
    pp            TINYINT UNSIGNED NULL,
    priority      TINYINT NOT NULL DEFAULT 0, -- can be negative
    damage_class  VARCHAR(10),              -- physical / special / status
    generation    VARCHAR(20),
    FOREIGN KEY (type_id) REFERENCES types(type_id)
);


-- 4 LINKING TABLES: how the 4 things relate to each oither 

-- Linking table: *which types each Pokémon has* 
    -- one row per Pokémon+type
CREATE TABLE pokemon_types (
    pokemon_id  INT UNSIGNED NOT NULL,
    type_id     INT UNSIGNED NOT NULL,
    slot        TINYINT UNSIGNED NOT NULL, -- (slot 1 = primary, 2 = secondary)
    PRIMARY KEY (pokemon_id, type_id),
    FOREIGN KEY (pokemon_id) REFERENCES pokemon(pokemon_id),
    FOREIGN KEY (type_id)    REFERENCES types(type_id)
);

-- Linking table: *which abilities each Pokémon can have*
    -- one row per Pokémon+abilitiy
CREATE TABLE pokemon_abilities (
    pokemon_id  INT UNSIGNED NOT NULL,
    ability_id  INT UNSIGNED NOT NULL,
    is_hidden   BOOLEAN NOT NULL,
    slot        TINYINT UNSIGNED NOT NULL, -- (slot 1 = 1st normal ability, 2 = 2nd normal ability, not common, 3 = hidden ability, rarer )
    PRIMARY KEY (pokemon_id, ability_id),
    FOREIGN KEY (pokemon_id) REFERENCES pokemon(pokemon_id),
    FOREIGN KEY (ability_id) REFERENCES abilities(ability_id)
);

-- Linking table: *which moves each Pokémon can learn, in which game, and how*.
    -- the big table (about 600,000+ rows).
    -- one row per Pokémon+move+version+learn_method
CREATE TABLE pokemon_moves (
    pokemon_id        INT UNSIGNED NOT NULL,
    move_id           INT UNSIGNED NOT NULL,
    version_group     VARCHAR(40)  NOT NULL,  -- which game, e.g. 'scarlet-violet' is one of the newest
    learn_method      VARCHAR(40)  NOT NULL,  -- how move was learned'level-up', 'machine' (TM), 'egg', 'tutor', ...
    level_learned_at  TINYINT UNSIGNED NOT NULL DEFAULT 0, -- 0 unless learned by level-up, incl in key to distinguish entries by level skilll learend at
    PRIMARY KEY (pokemon_id, move_id, version_group, learn_method, level_learned_at),
    FOREIGN KEY (pokemon_id) REFERENCES pokemon(pokemon_id),
    FOREIGN KEY (move_id)    REFERENCES moves(move_id)
);

-- Linking table: *How much damage an attacking type does to a defending type*.
    -- one row per attacking+defending combo
    -- combos w/ 1x multiplier aren't stored by collection design 
CREATE TABLE type_effectiveness (
    attacking_type_id  INT UNSIGNED NOT NULL, -- type of attacking move
    defending_type_id  INT UNSIGNED NOT NULL, -- type of defending/attacked pokemon
    multiplier         DECIMAL(3,2) NOT NULL,  -- (2 = super effective, 0.5 = not very effective, 0 = no effect, combo missing from table means =1x)
    PRIMARY KEY (attacking_type_id, defending_type_id),
    FOREIGN KEY (attacking_type_id) REFERENCES types(type_id),
    FOREIGN KEY (defending_type_id) REFERENCES types(type_id)
);
