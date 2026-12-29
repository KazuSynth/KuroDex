"""Comprehensive unit tests for KuroDex pure-Python core engine and historical DB."""

from __future__ import annotations

import ast
import shutil
from pathlib import Path

import pytest

from core import (
    ALL_GAMES_ID,
    PokedexRepository,
    TeamAnalyzer,
    TeamMember,
    TeamRecommender,
    export_showdown,
    import_showdown,
    set_language_preference,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "pokedex.db"

# Game IDs from etl/build_database.py
GAME_RED_BLUE_GEN1 = 1
GAME_GOLD_SILVER_GEN2 = 3
GAME_EMERALD_GEN3 = 6
GAME_PLATINUM_GEN4 = 9
GAME_BLACK_WHITE_GEN5 = 11
GAME_X_Y_GEN6 = 13
GAME_SUN_MOON_GEN7 = 15
GAME_SCARLET_VIOLET_GEN9 = 20


@pytest.fixture(autouse=True)
def _default_spanish_locale() -> None:
    """Keep tests deterministic on CI runners with en_US / pt_BR system locales (e.g. Windows)."""
    set_language_preference("es")
    yield
    set_language_preference("es")


@pytest.fixture(scope="module")
def repo() -> PokedexRepository:
    assert DB_PATH.exists(), f"Missing database at {DB_PATH}"
    set_language_preference("es")
    r = PokedexRepository(DB_PATH)
    yield r
    r.close()


@pytest.fixture()
def writable_repo(tmp_path: Path) -> PokedexRepository:
    set_language_preference("es")
    copy_db = tmp_path / "pokedex.db"
    shutil.copy2(DB_PATH, copy_db)
    r = PokedexRepository(copy_db)
    yield r
    r.close()
    for suffix in ("", "-wal", "-shm"):
        try:
            Path(f"{copy_db}{suffix}").unlink(missing_ok=True)
        except OSError:
            pass


def test_core_has_zero_qt_imports() -> None:
    """Architectural invariant: core/ must stay 100% pure Python for Android portability."""
    core_dir = PROJECT_ROOT / "core"
    for py_file in core_dir.glob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith(("PySide6", "PyQt")), f"Qt import in {py_file}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith(("PySide6", "PyQt")), f"Qt import in {py_file}"


def test_historical_clefairy_type_and_clefable_stats(repo: PokedexRepository) -> None:
    # Clefairy (form_id=35): Normal in Gen 5, Fairy in Gen 6
    clefairy_g5 = repo.get_pokemon_form(35, GAME_BLACK_WHITE_GEN5)
    clefairy_g6 = repo.get_pokemon_form(35, GAME_X_Y_GEN6)
    assert clefairy_g5 is not None and clefairy_g6 is not None
    assert clefairy_g5.type1.identifier == "normal"
    assert clefairy_g6.type1.identifier == "fairy"

    # Clefable (form_id=36): SpA 85 in Gen 5 -> 95 in Gen 6
    clefable_g5 = repo.get_pokemon_form(36, GAME_BLACK_WHITE_GEN5)
    clefable_g6 = repo.get_pokemon_form(36, GAME_X_Y_GEN6)
    assert clefable_g5 is not None and clefable_g6 is not None
    assert clefable_g5.spa == 85
    assert clefable_g6.spa == 95


def test_historical_gengar_ability_change(repo: PokedexRepository) -> None:
    # Gengar (form_id=94): Levitate in Gen 6 -> Cursed Body in Gen 7
    gengar_g6 = repo.get_pokemon_form(94, GAME_X_Y_GEN6)
    gengar_g7 = repo.get_pokemon_form(94, GAME_SUN_MOON_GEN7)
    assert gengar_g6 is not None and gengar_g7 is not None
    assert gengar_g6.ability1 is not None and gengar_g6.ability1.identifier == "levitate"
    assert gengar_g7.ability1 is not None and gengar_g7.ability1.identifier == "cursed-body"

    eng_g6 = repo.get_type_engine(GAME_X_Y_GEN6)
    eng_g7 = repo.get_type_engine(GAME_SUN_MOON_GEN7)
    ground_id = 5
    assert eng_g6.defensive_multiplier(ground_id, gengar_g6.type1.id, gengar_g6.type2.id, gengar_g6.ability1) == 0.0
    assert eng_g7.defensive_multiplier(ground_id, gengar_g7.type1.id, gengar_g7.type2.id, gengar_g7.ability1) == 2.0


def test_historical_eevee_evolution_chain(repo: PokedexRepository) -> None:
    # Eevee (species_id=133): Gen 5 has no Sylveon; Gen 7 includes Sylveon
    chain_g5 = repo.get_evolution_chain(133, GAME_BLACK_WHITE_GEN5)
    chain_g7 = repo.get_evolution_chain(133, GAME_SUN_MOON_GEN7)
    names_g5 = {s.name for s in chain_g5}
    names_g7 = {s.name for s in chain_g7}
    assert "Sylveon" not in names_g5
    assert "Sylveon" in names_g7
    assert len(chain_g7) == len(chain_g5) + 1


def test_historical_type_charts(repo: PokedexRepository) -> None:
    # Gen 1: Ghost (8) -> Psychic (14) = 0x; Bug (7) -> Poison (4) = 2x; 15 types total
    eng1 = repo.get_type_engine(GAME_RED_BLUE_GEN1)
    assert len(eng1.active_types) == 15
    assert eng1.single_type_multiplier(8, 14) == 0.0
    assert eng1.single_type_multiplier(7, 4) == 2.0
    assert eng1.single_type_multiplier(15, 10) == 1.0  # Ice -> Fire = 1x in Gen 1

    # Gen 5: 17 types (no Fairy), Steel (9) resists Ghost (8) & Dark (17)
    eng5 = repo.get_type_engine(GAME_BLACK_WHITE_GEN5)
    assert len(eng5.active_types) == 17
    assert eng5.single_type_multiplier(8, 9) == 0.5
    assert eng5.single_type_multiplier(17, 9) == 0.5

    # Gen 6: 18 types (Fairy added), Steel neutral to Ghost & Dark
    eng6 = repo.get_type_engine(GAME_X_Y_GEN6)
    assert len(eng6.active_types) == 18
    assert eng6.single_type_multiplier(8, 9) == 1.0
    assert eng6.single_type_multiplier(17, 9) == 1.0


def test_historical_physical_special_split_and_move_changelog(repo: PokedexRepository) -> None:
    # Bite (id=44): Gen 1 Normal/Physical -> Gen 2 Dark/Special -> Gen 4 Dark/Physical
    bite_g1 = repo.find_move_by_name("Bite", 1)
    bite_g2 = repo.find_move_by_name("Bite", 2)
    bite_g4 = repo.find_move_by_name("Bite", 4)
    assert bite_g1 and bite_g2 and bite_g4
    assert bite_g1.type_info.identifier == "normal" and bite_g1.category == "physical"
    assert bite_g2.type_info.identifier == "dark" and bite_g2.category == "special"
    assert bite_g4.type_info.identifier == "dark" and bite_g4.category == "physical"

    # Tackle (id=33): Power 35 in Gen 4, 50 in Gen 5, 40 in Gen 7
    tackle_g4 = repo.find_move_by_name("Tackle", 4)
    tackle_g5 = repo.find_move_by_name("Tackle", 5)
    tackle_g7 = repo.find_move_by_name("Tackle", 7)
    assert tackle_g4 and tackle_g5 and tackle_g7
    assert tackle_g4.power == 35
    assert tackle_g5.power == 50
    assert tackle_g7.power == 40


def test_gen5_unova_catalog_and_samurott_matches_spec(repo: PokedexRepository) -> None:
    unova = repo.list_pokemon(GAME_BLACK_WHITE_GEN5, regional_only=True)
    national_g5 = repo.list_pokemon(GAME_BLACK_WHITE_GEN5, regional_only=False)
    assert len(unova) == 156
    assert len(national_g5) == 649

    samurott = repo.get_pokemon_form(503, GAME_BLACK_WHITE_GEN5)
    assert samurott is not None
    assert samurott.name == "Samurott"
    assert samurott.type1.name == "Agua"
    assert samurott.hp == 95 and samurott.atk == 100 and samurott.defense == 85
    assert samurott.spa == 108 and samurott.spd == 70 and samurott.spe == 70
    assert samurott.bst == 528
    assert samurott.ability1 is not None and samurott.ability1.identifier == "torrent"
    assert samurott.hidden_ability is not None and samurott.hidden_ability.identifier == "shell-armor"


def test_bronzong_ability_defensive_recalculation(repo: PokedexRepository) -> None:
    bronzong = repo.get_pokemon_form(437, GAME_PLATINUM_GEN4)
    assert bronzong is not None
    eng = repo.get_type_engine(GAME_PLATINUM_GEN4)

    levitate = next(ab for ab, _ in bronzong.all_abilities if ab.identifier == "levitate")
    heatproof = next(ab for ab, _ in bronzong.all_abilities if ab.identifier == "heatproof")

    prof_lev = eng.defensive_profile(bronzong, ability=levitate)
    prof_hp = eng.defensive_profile(bronzong, ability=heatproof)

    ground_t = next(t for t in eng.active_types if t.identifier == "ground")
    fire_t = next(t for t in eng.active_types if t.identifier == "fire")

    assert prof_lev.multipliers[ground_t] == 0.0
    assert prof_lev.multipliers[fire_t] == 2.0
    assert prof_hp.multipliers[ground_t] == 2.0
    assert prof_hp.multipliers[fire_t] == 1.0


def test_team_analyzer_alerts_and_recommender(repo: PokedexRepository) -> None:
    # Build a 3-member Gen 5 team weak to Ground (Emboar 500, Zebstrika 523, Excadrill 530)
    emboar = repo.get_pokemon_form(500, GAME_BLACK_WHITE_GEN5)
    zebstrika = repo.get_pokemon_form(523, GAME_BLACK_WHITE_GEN5)
    excadrill = repo.get_pokemon_form(530, GAME_BLACK_WHITE_GEN5)
    assert emboar and zebstrika and excadrill

    members = [
        TeamMember(0, emboar, emboar.ability1),
        TeamMember(1, zebstrika, zebstrika.ability1),
        TeamMember(2, excadrill, excadrill.ability1),
    ]
    game = repo.get_game(GAME_BLACK_WHITE_GEN5)
    analyzer = TeamAnalyzer(game, repo.get_type_engine(GAME_BLACK_WHITE_GEN5))
    report = analyzer.analyze(members, speed_benchmarks=repo.get_top_speed_threats(GAME_BLACK_WHITE_GEN5))

    ground_t = next(t for t in report.active_types if t.identifier == "ground")
    assert report.weak_counts[ground_t] == 3
    assert any("Tierra" in alert for alert in report.critical_alerts)
    assert len(report.speed_tiers) >= 3

    recommender = TeamRecommender(repo, GAME_BLACK_WHITE_GEN5)
    recs = recommender.recommend(members, regional_only=True, limit=5)
    assert len(recs) == 5
    # Top recommendations should resist or be immune to Ground
    top_rec = recs[0]
    eng = repo.get_type_engine(GAME_BLACK_WHITE_GEN5)
    top_ground_mult = eng.defensive_multiplier(
        ground_t.id,
        top_rec.pokemon.type1.id,
        top_rec.pokemon.type2.id if top_rec.pokemon.type2 else None,
        ability=top_rec.suggested_ability,
    )
    assert top_ground_mult <= 0.5


def test_showdown_roundtrip_and_historical_guard(repo: PokedexRepository) -> None:
    samurott = repo.get_pokemon_form(503, GAME_BLACK_WHITE_GEN5)
    assert samurott is not None
    learnset = repo.get_learnset(503, GAME_BLACK_WHITE_GEN5)
    chosen_moves = [e.move for e in learnset[:4]]
    adamant = repo.find_nature_by_name("Adamant")

    original = [
        TeamMember(0, samurott, samurott.ability1, adamant, chosen_moves, item="Leftovers")
    ]
    text = export_showdown(original, has_abilities=True)
    assert "Samurott @ Leftovers" in text
    assert "Ability: Torrent" in text
    assert "Adamant Nature" in text

    # Append a Gen 6 Pokémon (Sylveon) to verify historical filtering warning in Gen 5
    text_with_future = text + "\n\nSylveon @ Choice Specs\nAbility: Pixilate\n- Moonblast"
    parsed, warnings = import_showdown(text_with_future, repo, GAME_BLACK_WHITE_GEN5)
    assert len(parsed) == 1
    assert parsed[0].pokemon.name == "Samurott"
    assert len(parsed[0].moves) == 4
    assert any("Sylveon" in w for w in warnings)


def test_tracker_and_saved_teams_persistence(writable_repo: PokedexRepository) -> None:
    entry = writable_repo.set_tracker_status(
        GAME_BLACK_WHITE_GEN5,
        503,
        caught=True,
        shiny_caught=True,
        nickname="Kuro",
        notes="Inicial de Teselia",
    )
    assert entry.caught is True and entry.shiny_caught is True

    summary_g5 = writable_repo.get_tracker_summary(GAME_BLACK_WHITE_GEN5, regional_only=True)
    summary_g6 = writable_repo.get_tracker_summary(GAME_X_Y_GEN6, regional_only=True)
    assert summary_g5["caught"] == 1 and summary_g5["shiny"] == 1
    # Per-game isolation: catching in Gen 5 does NOT mark caught in Gen 6!
    assert summary_g6["caught"] == 0

    tid = writable_repo.save_team(
        GAME_BLACK_WHITE_GEN5,
        "Equipo Liga Teselia",
        [{"form_id": 503, "ability_id": 67, "nature_id": None, "move_ids": [], "item": "Agua Mística"}],
    )
    teams = writable_repo.list_teams(GAME_BLACK_WHITE_GEN5)
    assert len(teams) == 1 and teams[0].team_id == tid and teams[0].team_name == "Equipo Liga Teselia"
    writable_repo.delete_team(tid)
    assert writable_repo.list_teams(GAME_BLACK_WHITE_GEN5) == []


def test_global_catalog_and_species_versions(repo: PokedexRepository) -> None:
    all_mons = repo.list_pokemon(ALL_GAMES_ID, regional_only=True)
    assert len(all_mons) == 1025

    clefairy_games = repo.get_games_for_species(35)
    samurott_games = repo.get_games_for_species(503)
    assert any(g.generation_id == 1 for g in clefairy_games)
    assert all(g.generation_id >= 5 for g in samurott_games)


def test_tracker_build_hydration_into_team_member(writable_repo: PokedexRepository) -> None:
    samurott = writable_repo.get_pokemon_form(503, GAME_BLACK_WHITE_GEN5)
    assert samurott is not None and samurott.hidden_ability is not None
    adamant = writable_repo.find_nature_by_name("Adamant")
    assert adamant is not None
    learnset = writable_repo.get_learnset(503, GAME_BLACK_WHITE_GEN5)
    move_ids = [e.move.id for e in learnset[:4]]

    writable_repo.set_tracker_status(
        GAME_BLACK_WHITE_GEN5,
        503,
        caught=True,
        nickname="Kuro",
        level=75,
        ability_id=samurott.hidden_ability.id,
        nature_id=adamant.id,
        item="Agua Mística",
        move_ids=move_ids,
    )

    member = writable_repo.build_team_member_from_tracker(503, GAME_BLACK_WHITE_GEN5)
    assert member is not None
    assert member.pokemon.caught_level == 75
    assert member.active_ability is not None and member.active_ability.id == samurott.hidden_ability.id
    assert member.nature is not None and member.nature.id == adamant.id
    assert member.item == "Agua Mística"
    assert [m.id for m in member.moves] == move_ids


def test_custom_tracker_profiles_isolation(writable_repo: PokedexRepository) -> None:
    p1 = writable_repo.create_tracker_profile("Radical Red Nuzlocke", base_game_id=ALL_GAMES_ID)
    p2 = writable_repo.create_tracker_profile("Blanco y Negro Partida 2", base_game_id=GAME_BLACK_WHITE_GEN5)

    writable_repo.set_tracker_status(
        ALL_GAMES_ID, 503, caught=True, nickname="HackSamurott", level=85, profile_id=p1.profile_id
    )
    mon_p1 = writable_repo.get_pokemon_form(503, ALL_GAMES_ID, profile_id=p1.profile_id)
    mon_p2 = writable_repo.get_pokemon_form(503, GAME_BLACK_WHITE_GEN5, profile_id=p2.profile_id)
    assert mon_p1 is not None and mon_p1.caught is True and mon_p1.nickname == "HackSamurott" and mon_p1.caught_level == 85
    assert mon_p2 is not None and mon_p2.caught is False

    renamed = writable_repo.update_tracker_profile(p1.profile_id, name="Radical Red v4.1")
    assert renamed.name == "Radical Red v4.1"

    writable_repo.delete_tracker_profile(p2.profile_id)
    names = [p.name for p in writable_repo.list_tracker_profiles()]
    assert "Radical Red v4.1" in names
    assert "Blanco y Negro Partida 2" not in names


def test_search_by_pokedex_number(repo: PokedexRepository) -> None:
    res = repo.list_pokemon(ALL_GAMES_ID, search="#503")
    assert any(m.species_id == 503 and m.name == "Samurott" for m in res)
    res_plain = repo.list_pokemon(ALL_GAMES_ID, search="133")
    assert any(m.species_id == 133 and m.name == "Eevee" for m in res_plain)


def test_100_percent_offline_database_and_sprites_completeness(repo: PokedexRepository) -> None:
    """Completeness gate: zero missing species/ability/move descriptions, bundled sprites, plus regional/Mega/G-Max forms."""
    import sqlite3

    conn = sqlite3.connect(str(DB_PATH))
    assert conn.execute("SELECT COUNT(*) FROM pokemon_species").fetchone()[0] == 1025
    assert conn.execute("SELECT COUNT(*) FROM pokemon_species WHERE name = '' OR genus = '' OR flavor_text = ''").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM abilities WHERE description = ''").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM moves WHERE description = ''").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM natures WHERE name = ''").fetchone()[0] == 0

    # All 1,025 base species have local bundled normal & shiny sprites
    sprites_dir = PROJECT_ROOT / "data" / "sprites"
    base_paths = {
        p
        for row in conn.execute(
            """
            SELECT pgd.sprite_path, pgd.shiny_path
            FROM pokemon_gen_data pgd
            INNER JOIN pokemon_forms pf ON pf.id = pgd.form_id
            WHERE pf.is_default = 1
            """
        )
        for p in row
        if p
    }
    conn.close()
    missing = [p for p in base_paths if not ((sprites_dir / p).exists() and (sprites_dir / p).stat().st_size > 0)]
    assert len(missing) == 0, f"Missing {len(missing)} base sprites offline, sample: {missing[:10]}"


def test_regional_mega_gmax_forms_and_ephemeral_online_cache(repo: PokedexRepository) -> None:
    from core import EphemeralOnlineSupport

    # Regional, Mega, and Gigantamax forms are queryable in Global Encyclopedia
    regionals = repo.list_pokemon(ALL_GAMES_ID, form_filter="regional")
    megas = repo.list_pokemon(ALL_GAMES_ID, form_filter="mega")
    gmax = repo.list_pokemon(ALL_GAMES_ID, form_filter="gmax")
    assert len(regionals) >= 55
    assert len(megas) >= 90
    assert len(gmax) >= 30

    # Charizard exposes Base + Mega X + Mega Y + Gigamax in Global mode
    char_forms = repo.get_forms_for_species(6, ALL_GAMES_ID)
    char_idents = {f.identifier for f in char_forms}
    assert {"charizard", "charizard-mega-x", "charizard-mega-y", "charizard-gmax"}.issubset(char_idents)

    # Gigantamax Charizard inherits moves cleanly and snaps to Gen VIII
    gmax_char = next(f for f in char_forms if f.identifier == "charizard-gmax")
    assert repo.get_latest_generation_for_form(gmax_char.form_id, 6).generation_id == 8
    assert len(repo.get_learnset(gmax_char.form_id, 17, fallback_to_base_form=True)) > 20

    # Invisible temporary cache lives strictly outside the project workspace and deletes cleanly
    online = EphemeralOnlineSupport(enabled=False)
    tmp_dir = online.temp_dir
    assert tmp_dir.exists()
    assert tmp_dir.name.startswith(".kurodex_tmp_")
    assert PROJECT_ROOT not in tmp_dir.parents
    online._store_temp_sprite("official/10196.webp", b"PNG_TEST_BYTES_1234567890")
    assert online.get_cached_sprite_bytes("official/10196.webp") == b"PNG_TEST_BYTES_1234567890"
    online.cleanup()
    assert not tmp_dir.exists()


def test_form_aware_evolution_chains_regional_and_mega(repo: PokedexRepository) -> None:
    # Vulpix Base -> Kanto Ninetales vs Vulpix Alola -> Ninetales Alola
    vulpix_base = repo.get_evolution_chain(37, ALL_GAMES_ID, form_id=37)
    vulpix_alola = repo.get_evolution_chain(37, ALL_GAMES_ID, form_id=10103)
    assert [s.default_form_id for s in vulpix_base] == [37, 38]
    assert [s.default_form_id for s in vulpix_alola] == [10103, 10104]
    assert vulpix_alola[1].name == "Ninetales (Alola)"
    assert vulpix_alola[1].evolution_detail == "Piedra Hielo"
    assert vulpix_base[1].evolution_detail == "Piedra Fuego"

    # Meowth Base -> Persian | Meowth Alola -> Persian Alola | Meowth Galar -> Perrserker
    meowth_base = repo.get_evolution_chain(52, ALL_GAMES_ID, form_id=52)
    meowth_alola = repo.get_evolution_chain(52, ALL_GAMES_ID, form_id=10107)
    meowth_galar = repo.get_evolution_chain(52, ALL_GAMES_ID, form_id=10161)
    assert [s.species_id for s in meowth_base] == [52, 53]
    assert [s.default_form_id for s in meowth_alola] == [10107, 10108]
    assert [s.species_id for s in meowth_galar] == [52, 863]
    assert meowth_galar[0].default_form_id == 10161

    # Wooper Paldea -> Clodsire (not Quagsire)
    wooper_paldea = repo.get_evolution_chain(194, ALL_GAMES_ID, form_id=10253)
    assert [s.species_id for s in wooper_paldea] == [194, 980]
    assert wooper_paldea[0].default_form_id == 10253

    # Mega-Charizard X appends Mega stage after Charizard
    mega_x_chain = repo.get_evolution_chain(6, ALL_GAMES_ID, form_id=10034)
    assert [s.default_form_id for s in mega_x_chain] == [4, 5, 6, 10034]
    assert mega_x_chain[-1].evolution_detail == "Megaevolución"


def test_i18n_auto_detection_pt_br_en_and_localized_repository(repo: PokedexRepository) -> None:
    from core.i18n import (
        detect_system_language,
        get_active_language,
        localize_form_name,
        localize_type_name,
        resolve_language,
        set_language_preference,
        tr,
    )

    assert detect_system_language("pt_BR.UTF-8") == "pt_BR"
    assert detect_system_language("pt-PT") == "pt_BR"
    assert detect_system_language("en_US.UTF-8") == "en"
    assert detect_system_language("es_MX.UTF-8") == "es"
    assert resolve_language("auto", system_locale="pt_BR") == "pt_BR"
    assert resolve_language("en", system_locale="es_ES") == "en"

    try:
        # Brazilian Portuguese
        set_language_preference("pt_BR")
        assert get_active_language() == "pt_BR"
        repo.reload_caches()
        assert localize_type_name("fire", "Fuego", "Fire") == "Fogo"
        assert localize_type_name("ice", "Hielo", "Ice") == "Gelo"
        assert localize_type_name("steel", "Acero", "Steel") == "Aço"
        assert tr("nav_team") == "Equipes"
        pt_types = {t.identifier: t.name for t in repo.list_types(9)}
        assert pt_types["fire"] == "Fogo"
        assert pt_types["dark"] == "Sombrio"
        pt_moves = {m.identifier: m for m in repo.list_moves(9)}
        assert pt_moves["flamethrower"].name == "Lança-Chamas"
        assert pt_moves["shadow-ball"].name == "Bola Sombria"
        assert "usuário" in pt_moves["flamethrower"].description.lower() or "chamas" in pt_moves["flamethrower"].description.lower()
        assert pt_moves["swords-dance"].category_es == "Status"
        pt_learn = {e.move.identifier: e for e in repo.get_learnset(6, 20)}
        assert pt_learn["flamethrower"].move.name == "Lança-Chamas"
        pt_abs = {a.identifier: a for a in repo.list_abilities(9)}
        assert pt_abs["levitate"].name == "Levitação"
        assert pt_abs["overgrow"].name == "Supercrescimento"
        pt_bulba = repo.get_pokemon_form(1, ALL_GAMES_ID)
        assert pt_bulba is not None and pt_bulba.genus == "Pokémon Semente"
        assert "Monstro" in pt_bulba.egg_groups
        pt_vulpix_evo = repo.get_evolution_chain(37, ALL_GAMES_ID, form_id=10103)
        assert pt_vulpix_evo[1].evolution_detail == "Pedra do Gelo"

        # English
        set_language_preference("en")
        repo.reload_caches()
        assert localize_form_name("Forma de Alola") == "Alolan Form"
        assert tr("nav_team") == "Teams"
        en_types = {t.identifier: t.name for t in repo.list_types(9)}
        assert en_types["fire"] == "Fire"
        assert en_types["ice"] == "Ice"
        en_moves = {m.identifier: m for m in repo.list_moves(9)}
        assert en_moves["flamethrower"].name == "Flamethrower"
        assert "fire" in en_moves["flamethrower"].description.lower() or "flame" in en_moves["flamethrower"].description.lower()
        assert en_moves["earthquake"].category_es == "Physical"
        assert en_moves["swords-dance"].category_es == "Status"
        en_learn = {e.move.identifier: e for e in repo.get_learnset(6, 20)}
        assert en_learn["flamethrower"].move.name == "Flamethrower"
        en_bulba = repo.get_pokemon_form(1, ALL_GAMES_ID)
        assert en_bulba is not None and en_bulba.genus == "Seed Pokémon"
        assert "Monster" in en_bulba.egg_groups
        en_vulpix_evo = repo.get_evolution_chain(37, ALL_GAMES_ID, form_id=10103)
        assert en_vulpix_evo[1].evolution_detail == "Ice Stone"
        vulpix_alola = repo.get_pokemon_form(10103, ALL_GAMES_ID)
        assert vulpix_alola is not None and vulpix_alola.form_name == "Alolan Form"
    finally:
        set_language_preference("es")
        repo.reload_caches()


def test_encyclopedia_db_sanitization_and_no_placeholders() -> None:
    """Verify items table completeness, no junk categories, and 0 leftover placeholders in ES/PT-BR/EN."""
    import sqlite3

    conn = sqlite3.connect(str(DB_PATH))
    try:
        items_count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        assert 480 <= items_count <= 560, f"Unexpected items count: {items_count}"

        forbidden = ("tm-materials", "picnic", "sandwich-ingredients")
        for token in forbidden:
            junk = conn.execute(
                "SELECT COUNT(*) FROM items WHERE category_key LIKE ? OR identifier LIKE ?",
                (f"%{token}%", f"%{token}%"),
            ).fetchone()[0]
            assert junk == 0, f"Found {junk} junk item rows matching {token!r}"

        expected_cats = {"held_battle", "berries", "balls", "evolution", "medicine", "training"}
        actual_cats = {
            r[0] for r in conn.execute("SELECT DISTINCT category_key FROM items").fetchall()
        }
        assert expected_cats.issubset(actual_cats), f"Missing item categories: {expected_cats - actual_cats}"

        # Zero $effect_chance or XXX placeholders across ES, PT-BR, and EN
        text_cols = (
            "name", "name_en", "name_pt_br",
            "effect_es", "effect_en", "effect_pt_br",
            "description", "description_en", "description_pt_br",
        )
        for tbl in ("moves", "abilities", "items"):
            for col in text_cols:
                bad_chance = conn.execute(
                    f"SELECT COUNT(*) FROM {tbl} WHERE {col} LIKE '%$effect_chance%'"
                ).fetchone()[0]
                bad_xxx = conn.execute(
                    f"SELECT COUNT(*) FROM {tbl} WHERE {col} LIKE '%XXX%'"
                ).fetchone()[0]
                assert bad_chance == 0, f"Found {bad_chance} '$effect_chance' in {tbl}.{col}"
                assert bad_xxx == 0, f"Found {bad_xxx} 'XXX' in {tbl}.{col}"
    finally:
        conn.close()


def test_encyclopedia_primary_effects_multilingual(repo: PokedexRepository) -> None:
    """Verify key competitive items, moves, and abilities show exact numeric effects in ES/PT-BR/EN."""
    try:
        for lang in ("es", "pt_BR", "en"):
            set_language_preference(lang)
            repo.reload_caches()

            items = {it.identifier: it for it in repo.list_items(9)}
            moves = {mv.identifier: mv for mv in repo.list_moves(9)}
            abilities = {ab.identifier: ab for ab in repo.list_abilities(9)}

            quick_claw = items["quick-claw"]
            assert "20%" in quick_claw.primary_effect, f"[{lang}] quick-claw: {quick_claw.primary_effect!r}"

            leftovers = items["leftovers"]
            assert ("1/16" in leftovers.primary_effect or "6.25%" in leftovers.primary_effect), (
                f"[{lang}] leftovers: {leftovers.primary_effect!r}"
            )

            life_orb = items["life-orb"]
            assert "30%" in life_orb.primary_effect and "10%" in life_orb.primary_effect, (
                f"[{lang}] life-orb: {life_orb.primary_effect!r}"
            )

            fire_punch = moves["fire-punch"]
            assert fire_punch.effect_chance == 10
            assert "10%" in fire_punch.primary_effect, f"[{lang}] fire-punch: {fire_punch.primary_effect!r}"

            rock_slide = moves["rock-slide"]
            assert rock_slide.effect_chance == 30
            assert "30%" in rock_slide.primary_effect, f"[{lang}] rock-slide: {rock_slide.primary_effect!r}"

            stench = abilities["stench"]
            assert "10%" in stench.primary_effect, f"[{lang}] stench: {stench.primary_effect!r}"
    finally:
        set_language_preference("es")
        repo.reload_caches()


def test_list_items_filters_by_category_search_and_generation(repo: PokedexRepository) -> None:
    # Category filtering across all 6 item categories
    for cat_key in ("held_battle", "berries", "balls", "evolution", "medicine", "training"):
        cat_items = repo.list_items(9, category_key=cat_key)
        assert len(cat_items) > 0, f"No items returned for category {cat_key}"
        assert all(it.category_key == cat_key for it in cat_items)

    # Accent-insensitive search in Spanish
    qc_results = repo.list_items(9, search="garra rapida")
    assert any(it.identifier == "quick-claw" for it in qc_results)

    # Historical debut_generation_id filtering
    for gen_id in (1, 2, 3, 4, 5, 9):
        gen_items = repo.list_items(gen_id)
        assert all(it.debut_generation_id <= gen_id for it in gen_items)
    assert len(repo.list_items(1)) < len(repo.list_items(9))
    # Life Orb debuted in Gen IV
    assert all(it.identifier != "life-orb" for it in repo.list_items(3))
    assert any(it.identifier == "life-orb" for it in repo.list_items(4))
    # Quick Claw debuted in Gen II
    assert all(it.identifier != "quick-claw" for it in repo.list_items(1))
    assert any(it.identifier == "quick-claw" for it in repo.list_items(2))


def test_list_natures_filters_and_neutral_count(repo: PokedexRepository) -> None:
    all_natures = repo.list_natures()
    assert len(all_natures) == 25

    neutral = repo.list_natures(neutral_only=True)
    assert len(neutral) == 5
    assert all(n.is_neutral and n.increased_stat is None and n.decreased_stat is None for n in neutral)

    spe_up_spa_down = repo.list_natures(increased_stat="spe", decreased_stat="spa")
    assert len(spe_up_spa_down) == 1
    assert spe_up_spa_down[0].identifier == "jolly"

    spe_up = repo.list_natures(increased_stat="spe")
    assert len(spe_up) == 4
    assert all(n.increased_stat == "spe" for n in spe_up)

    spa_down = repo.list_natures(decreased_stat="spa")
    assert len(spa_down) == 4
    assert all(n.decreased_stat == "spa" for n in spa_down)

    searched = repo.list_natures(search="alegre")
    assert any(n.identifier == "jolly" for n in searched)
    searched_en = repo.list_natures(search="adamant")
    assert any(n.identifier == "adamant" for n in searched_en)


def test_localize_item_category_multilingual() -> None:
    from core.i18n import localize_item_category

    categories = ("all", "held_battle", "berries", "evolution", "medicine", "balls", "training")
    for lang in ("es", "pt_BR", "en"):
        for cat in categories:
            label = localize_item_category(cat, lang=lang)
            assert isinstance(label, str) and label.strip() != ""
            if cat != "all":
                assert label != cat, f"Category {cat} was not localized for {lang}"

    # Spot-check distinct translations across languages
    assert localize_item_category("berries", lang="es") == "Bayas"
    assert localize_item_category("berries", lang="pt_BR") == "Frutas (Berries)"
    assert localize_item_category("berries", lang="en") == "Berries"
    assert localize_item_category("balls", lang="pt_BR") == "Poké Bolas"
    assert localize_item_category("held_battle", lang="en") == "Battle / Held"
    assert localize_item_category("training", lang="es") == "Entrenamiento"
    assert localize_item_category("training", lang="pt_BR") == "Treino"
    assert localize_item_category("training", lang="en") == "Training"


def test_android_bundled_database_schema_v2_and_items() -> None:
    """Verify bundled DBs have user_version == 2 and populated items (Android DB checked when prepared)."""
    import sqlite3

    # Always verify the primary database generated by ETL
    conn_main = sqlite3.connect(str(DB_PATH))
    try:
        assert conn_main.execute("PRAGMA user_version").fetchone()[0] == 2
        main_items = conn_main.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        assert 480 <= main_items <= 560, f"Unexpected main items count: {main_items}"
    finally:
        conn_main.close()

    android_db = PROJECT_ROOT / "android" / "app" / "src" / "main" / "assets" / "pokedex.db"
    if not android_db.exists():
        pytest.skip("Android bundled DB not prepared in this environment (CI prepare-data/desktop)")

    conn = sqlite3.connect(str(android_db))
    try:
        user_version = conn.execute("PRAGMA user_version").fetchone()[0]
        assert user_version == 2, f"Expected PRAGMA user_version == 2, got {user_version}"
        items_count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        assert 480 <= items_count <= 560, f"Unexpected Android items count: {items_count}"
    finally:
        conn.close()
