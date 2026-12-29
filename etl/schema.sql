-- KuroDex Historical Pokédex & Strategic Team Analyzer Schema
-- SQLite 3 (WAL mode, strict foreign keys, zero visible IDs in UI)

PRAGMA foreign_keys = ON;
PRAGMA user_version = 2;

CREATE TABLE IF NOT EXISTS generations (
    id INTEGER PRIMARY KEY,
    roman_numeral TEXT NOT NULL,
    name TEXT NOT NULL,
    region_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY,
    version_group_id INTEGER NOT NULL,
    version_ids_json TEXT NOT NULL,
    name TEXT NOT NULL,
    short_name TEXT NOT NULL,
    region_title TEXT NOT NULL,
    generation_id INTEGER NOT NULL REFERENCES generations(id),
    max_species_id INTEGER NOT NULL,
    has_abilities INTEGER NOT NULL DEFAULT 1,
    has_physical_special_split INTEGER NOT NULL DEFAULT 1,
    has_fairy_type INTEGER NOT NULL DEFAULT 1,
    has_megas INTEGER NOT NULL DEFAULT 0,
    regional_pokedex_id INTEGER
);

CREATE TABLE IF NOT EXISTS types (
    id INTEGER PRIMARY KEY,
    identifier TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    name_en TEXT NOT NULL,
    debut_generation_id INTEGER NOT NULL,
    color_hex TEXT NOT NULL,
    is_special_pre_gen4 INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS abilities (
    id INTEGER PRIMARY KEY,
    identifier TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    name_en TEXT NOT NULL,
    name_pt_br TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    description_en TEXT NOT NULL DEFAULT '',
    description_pt_br TEXT NOT NULL DEFAULT '',
    effect_es TEXT NOT NULL DEFAULT '',
    effect_en TEXT NOT NULL DEFAULT '',
    effect_pt_br TEXT NOT NULL DEFAULT '',
    debut_generation_id INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS ability_modifiers (
    ability_id INTEGER NOT NULL REFERENCES abilities(id),
    attacking_type_id INTEGER NOT NULL REFERENCES types(id),
    multiplier REAL NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (ability_id, attacking_type_id)
);

CREATE TABLE IF NOT EXISTS pokemon_species (
    id INTEGER PRIMARY KEY,
    identifier TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    name_en TEXT NOT NULL,
    genus TEXT NOT NULL DEFAULT '',
    genus_en TEXT NOT NULL DEFAULT '',
    genus_pt_br TEXT NOT NULL DEFAULT '',
    flavor_text TEXT NOT NULL DEFAULT '',
    flavor_text_en TEXT NOT NULL DEFAULT '',
    flavor_text_pt_br TEXT NOT NULL DEFAULT '',
    debut_generation_id INTEGER NOT NULL,
    evolution_chain_id INTEGER,
    evolves_from_species_id INTEGER,
    evolution_detail TEXT NOT NULL DEFAULT '',
    evolution_detail_en TEXT NOT NULL DEFAULT '',
    evolution_detail_pt_br TEXT NOT NULL DEFAULT '',
    is_legendary INTEGER NOT NULL DEFAULT 0,
    is_mythical INTEGER NOT NULL DEFAULT 0,
    is_paradox INTEGER NOT NULL DEFAULT 0,
    gender_rate INTEGER NOT NULL DEFAULT -1,
    capture_rate INTEGER NOT NULL DEFAULT 45,
    base_happiness INTEGER NOT NULL DEFAULT 50,
    growth_rate TEXT NOT NULL DEFAULT '',
    egg_groups TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS pokemon_forms (
    id INTEGER PRIMARY KEY,
    species_id INTEGER NOT NULL REFERENCES pokemon_species(id),
    identifier TEXT NOT NULL UNIQUE,
    form_name TEXT NOT NULL DEFAULT 'Base',
    showdown_name TEXT NOT NULL,
    is_default INTEGER NOT NULL DEFAULT 0,
    is_mega INTEGER NOT NULL DEFAULT 0,
    is_regional INTEGER NOT NULL DEFAULT 0,
    regional_region TEXT,
    debut_generation_id INTEGER NOT NULL,
    height_dm INTEGER NOT NULL DEFAULT 0,
    weight_hg INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS pokemon_gen_data (
    form_id INTEGER NOT NULL REFERENCES pokemon_forms(id),
    generation_id INTEGER NOT NULL REFERENCES generations(id),
    type1_id INTEGER NOT NULL REFERENCES types(id),
    type2_id INTEGER REFERENCES types(id),
    hp INTEGER NOT NULL,
    atk INTEGER NOT NULL,
    def INTEGER NOT NULL,
    spa INTEGER NOT NULL,
    spd INTEGER NOT NULL,
    spe INTEGER NOT NULL,
    ability1_id INTEGER REFERENCES abilities(id),
    ability2_id INTEGER REFERENCES abilities(id),
    hidden_ability_id INTEGER REFERENCES abilities(id),
    sprite_path TEXT NOT NULL DEFAULT '',
    shiny_path TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (form_id, generation_id)
);

CREATE TABLE IF NOT EXISTS moves (
    id INTEGER PRIMARY KEY,
    identifier TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    name_en TEXT NOT NULL,
    name_pt_br TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    description_en TEXT NOT NULL DEFAULT '',
    description_pt_br TEXT NOT NULL DEFAULT '',
    effect_es TEXT NOT NULL DEFAULT '',
    effect_en TEXT NOT NULL DEFAULT '',
    effect_pt_br TEXT NOT NULL DEFAULT '',
    debut_generation_id INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS i18n_lookup (
    category TEXT NOT NULL,
    key_text TEXT NOT NULL,
    text_es TEXT NOT NULL,
    text_pt_br TEXT NOT NULL,
    text_en TEXT NOT NULL,
    PRIMARY KEY (category, key_text)
);

CREATE TABLE IF NOT EXISTS move_gen_data (
    move_id INTEGER NOT NULL REFERENCES moves(id),
    generation_id INTEGER NOT NULL REFERENCES generations(id),
    type_id INTEGER NOT NULL REFERENCES types(id),
    category TEXT NOT NULL, -- 'physical', 'special', 'status'
    power INTEGER,
    accuracy INTEGER,
    pp INTEGER,
    priority INTEGER NOT NULL DEFAULT 0,
    effect_chance INTEGER,
    PRIMARY KEY (move_id, generation_id)
);

CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY,
    identifier TEXT NOT NULL UNIQUE,
    category_key TEXT NOT NULL,
    name TEXT NOT NULL,
    name_en TEXT NOT NULL,
    name_pt_br TEXT NOT NULL DEFAULT '',
    effect_es TEXT NOT NULL DEFAULT '',
    effect_en TEXT NOT NULL DEFAULT '',
    effect_pt_br TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    description_en TEXT NOT NULL DEFAULT '',
    description_pt_br TEXT NOT NULL DEFAULT '',
    fling_power INTEGER,
    cost INTEGER NOT NULL DEFAULT 0,
    debut_generation_id INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS learnsets (
    form_id INTEGER NOT NULL REFERENCES pokemon_forms(id),
    version_group_id INTEGER NOT NULL,
    move_id INTEGER NOT NULL REFERENCES moves(id),
    method TEXT NOT NULL, -- 'level-up', 'machine', 'egg', 'tutor'
    level INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (form_id, version_group_id, move_id, method, level)
);

CREATE TABLE IF NOT EXISTS type_efficacy (
    generation_id INTEGER NOT NULL REFERENCES generations(id),
    attacking_type_id INTEGER NOT NULL REFERENCES types(id),
    defending_type_id INTEGER NOT NULL REFERENCES types(id),
    multiplier REAL NOT NULL,
    PRIMARY KEY (generation_id, attacking_type_id, defending_type_id)
);

CREATE TABLE IF NOT EXISTS encounters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    form_id INTEGER NOT NULL REFERENCES pokemon_forms(id),
    game_id INTEGER NOT NULL REFERENCES games(id),
    location_name TEXT NOT NULL,
    method TEXT NOT NULL,
    min_level INTEGER NOT NULL DEFAULT 1,
    max_level INTEGER NOT NULL DEFAULT 1,
    chance INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS natures (
    id INTEGER PRIMARY KEY,
    identifier TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    name_en TEXT NOT NULL,
    increased_stat TEXT,
    decreased_stat TEXT
);

CREATE TABLE IF NOT EXISTS regional_dex_entries (
    game_id INTEGER NOT NULL REFERENCES games(id),
    species_id INTEGER NOT NULL REFERENCES pokemon_species(id),
    entry_order INTEGER NOT NULL,
    PRIMARY KEY (game_id, species_id)
);

CREATE TABLE IF NOT EXISTS user_teams (
    team_id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER NOT NULL REFERENCES games(id),
    team_name TEXT NOT NULL,
    slots_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_tracker (
    game_id INTEGER NOT NULL REFERENCES games(id),
    form_id INTEGER NOT NULL REFERENCES pokemon_forms(id),
    caught INTEGER NOT NULL DEFAULT 0,
    shiny_caught INTEGER NOT NULL DEFAULT 0,
    nickname TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    level INTEGER NOT NULL DEFAULT 50,
    ability_id INTEGER REFERENCES abilities(id),
    nature_id INTEGER REFERENCES natures(id),
    item TEXT NOT NULL DEFAULT '',
    move_ids_json TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT NOT NULL,
    PRIMARY KEY (game_id, form_id)
);

CREATE TABLE IF NOT EXISTS tracker_profiles (
    profile_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    base_game_id INTEGER NOT NULL DEFAULT 0,
    notes TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profile_tracker (
    profile_id INTEGER NOT NULL REFERENCES tracker_profiles(profile_id) ON DELETE CASCADE,
    form_id INTEGER NOT NULL REFERENCES pokemon_forms(id),
    caught INTEGER NOT NULL DEFAULT 0,
    shiny_caught INTEGER NOT NULL DEFAULT 0,
    nickname TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    level INTEGER NOT NULL DEFAULT 50,
    ability_id INTEGER REFERENCES abilities(id),
    nature_id INTEGER REFERENCES natures(id),
    item TEXT NOT NULL DEFAULT '',
    move_ids_json TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT NOT NULL,
    PRIMARY KEY (profile_id, form_id)
);

CREATE INDEX IF NOT EXISTS idx_profile_tracker_prof ON profile_tracker(profile_id, caught, shiny_caught);

-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_pokemon_species_gen ON pokemon_species(debut_generation_id);
CREATE INDEX IF NOT EXISTS idx_pokemon_species_chain ON pokemon_species(evolution_chain_id);
CREATE INDEX IF NOT EXISTS idx_pokemon_species_name ON pokemon_species(name);
CREATE INDEX IF NOT EXISTS idx_pokemon_forms_species ON pokemon_forms(species_id, is_default);
CREATE INDEX IF NOT EXISTS idx_pokemon_gen_data_gen ON pokemon_gen_data(generation_id, type1_id, type2_id);
CREATE INDEX IF NOT EXISTS idx_learnsets_lookup ON learnsets(form_id, version_group_id, method, level);
CREATE INDEX IF NOT EXISTS idx_learnsets_move ON learnsets(move_id, version_group_id);
CREATE INDEX IF NOT EXISTS idx_encounters_lookup ON encounters(form_id, game_id);
CREATE INDEX IF NOT EXISTS idx_regional_dex_order ON regional_dex_entries(game_id, entry_order);
CREATE INDEX IF NOT EXISTS idx_user_tracker_game ON user_tracker(game_id, caught, shiny_caught);
CREATE INDEX IF NOT EXISTS idx_user_teams_game ON user_teams(game_id);
CREATE INDEX IF NOT EXISTS idx_items_cat_gen ON items(category_key, debut_generation_id);
