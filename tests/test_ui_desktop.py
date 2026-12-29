"""Headless PySide6 UI tests for KuroDex (runs cleanly under QT_QPA_PLATFORM=offscreen)."""

from __future__ import annotations

import shutil
import time
from pathlib import Path

import pytest
from ui_desktop.qt_compat import QSettings, Qt
from ui_desktop.qt_compat import QPalette
from ui_desktop.qt_compat import QLabel, QPushButton

from core import ALL_GAMES_ID, set_language_preference
from ui_desktop.app_state import AppController
from ui_desktop.main_window import MainWindow, load_stylesheet

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "pokedex.db"
SPRITES_DIR = PROJECT_ROOT / "data" / "sprites"


@pytest.fixture()
def window(qtbot, tmp_path: Path, qapp):
    # Pin Spanish in QSettings so headless UI assertions are deterministic on en_US Windows runners
    settings = QSettings("KuroDex", "KuroDex")
    prev_lang = settings.value("ui/language")
    settings.setValue("ui/language", "es")
    settings.sync()
    set_language_preference("es")

    copy_db = tmp_path / "pokedex.db"
    shutil.copy2(DB_PATH, copy_db)
    load_stylesheet(qapp)

    ctrl = AppController(db_path=copy_db, sprites_dir=SPRITES_DIR, auto_cache_sprites=False)
    win = MainWindow(ctrl)
    qtbot.addWidget(win)
    win.show()
    qtbot.wait(50)
    yield win
    win.close()
    ctrl.close()
    qapp.processEvents()
    if prev_lang is None:
        settings.remove("ui/language")
    else:
        settings.setValue("ui/language", prev_lang)
    settings.sync()
    set_language_preference("es")
    for suffix in ("", "-wal", "-shm"):
        p = Path(f"{copy_db}{suffix}")
        if p.exists():
            try:
                p.unlink(missing_ok=True)
            except OSError:
                pass


def test_mainwindow_kurodex_branding_generations_respaldo_and_no_sync(window: MainWindow) -> None:
    assert window.windowTitle() == "KuroDex"
    assert window._ctrl.active_game.id == ALL_GAMES_ID
    assert window._gen_badge.text() == "GLOBAL"
    assert window._pokedex_view._counter_lbl.text() == "1025 especies registradas"
    assert window._game_combo.count() == 10  # Global + Gen I..IX
    assert window._game_combo.isEditable()
    assert window._game_combo.completer() is not None

    # Verify cache sync button & online/offline banner were removed
    for btn in window.findChildren(QPushButton):
        assert "Sincronizar" not in btn.text()
    for lbl in window.findChildren(QLabel):
        txt = lbl.text()
        assert "100% Offline" not in txt and "100% Online" not in txt

    # Verify 'Respaldo' replaces 'Ajustes'
    assert window._nav_labels[5] == "Respaldo"
    window._select_nav(5)
    assert window._stack.currentIndex() == 5

    # Verify Pokédex numbers appear right next to Pokémon names
    window._select_nav(0)
    model = window._pokedex_view._model
    assert str(model.data(model.index(0, 0))).startswith("#001 Bulbasaur")
    window._pokedex_view.focus_form_id(503)
    assert window._pokedex_view.detail_panel._name_lbl.text() == "#503 Samurott"


def test_global_per_pokemon_generation_selector(window: MainWindow, qtbot) -> None:
    window._pokedex_view.focus_form_id(35)  # Clefairy
    qtbot.wait(20)
    detail = window._pokedex_view.detail_panel
    assert detail._version_bar.isVisible()

    # Gen V canonical game_id = 11, Gen VI canonical game_id = 14
    idx_g5 = detail._version_combo.findData(11)
    idx_g6 = detail._version_combo.findData(14)
    assert idx_g5 >= 0 and idx_g6 >= 0

    detail._version_combo.setCurrentIndex(idx_g5)
    qtbot.wait(20)
    assert detail._current is not None and detail._current.type1.identifier == "normal"

    detail._version_combo.setCurrentIndex(idx_g6)
    qtbot.wait(20)
    assert detail._current is not None and detail._current.type1.identifier == "fairy"


def test_navigation_across_all_seven_modules(window: MainWindow, qtbot) -> None:
    for idx in range(7):
        window._select_nav(idx)
        qtbot.wait(20)
        assert window._stack.currentIndex() == idx
    window._select_nav(0)


def test_dark_theme_zero_white_menus_popups_and_dialogs(window: MainWindow, qapp, qtbot) -> None:
    pal = qapp.palette()
    for role in (QPalette.Window, QPalette.Base, QPalette.ToolTipBase):
        c = pal.color(role)
        assert (c.red() + c.green() + c.blue()) / 3.0 < 50, f"Light palette leaked in {role}: {c.name()}"

    def corner_bg_brightness(widget) -> float:
        img = widget.grab().toImage()
        assert not img.isNull() and img.width() > 0 and img.height() > 0
        c = img.pixelColor(2, 2)
        return (c.red() + c.green() + c.blue()) / 3.0

    # 1. Context menu (was 255.0 pure white)
    menu = window._search_input.createStandardContextMenu()
    menu.popup(window.pos())
    qtbot.wait(20)
    assert corner_bg_brightness(menu) < 80
    menu.close()

    # 2. ComboBox popup container QFrame (was 230.7 bright white)
    window._type1_combo.showPopup()
    qtbot.wait(20)
    popup_parent = window._type1_combo.view().parentWidget()
    assert popup_parent is not None
    assert corner_bg_brightness(popup_parent) < 80
    window._type1_combo.hidePopup()

    # 3. Team Builder _PokemonPickerDialog QListWidget (was 255.0 pure white)
    from ui_desktop.views.team_view import _PokemonPickerDialog

    dlg = _PokemonPickerDialog(window._ctrl.repo.list_pokemon(ALL_GAMES_ID, regional_only=False)[:10], window)
    dlg.show()
    qtbot.wait(20)
    assert corner_bg_brightness(dlg._list) < 80
    dlg.close()


def test_tiling_wm_compact_mode_master_detail_drilldown(window: MainWindow, qtbot) -> None:
    # Wide mode (>= 1080px): classic side-by-side layout
    window.resize(1380, 840)
    qtbot.wait(40)
    assert window._compact_mode is False
    assert window._rail.width() == 92
    assert window._pokedex_view._catalog_panel.isVisible() is True
    assert window._pokedex_view._detail.isVisible() is True
    assert window._pokedex_view._detail._back_btn.isVisible() is False

    # Split-screen Tiling WM mode (< 1080px): starts showing ONLY Pokémon catalog
    window.resize(860, 960)
    qtbot.wait(40)
    assert window._compact_mode is True
    assert window._rail.width() == 60
    assert window._pokedex_view._catalog_panel.isVisible() is True
    assert window._pokedex_view._detail.isVisible() is False

    # Clicking a Pokémon card hides catalog and shows full-area Detail with Back button
    idx_eevee = window._pokedex_view._model.index(132, 0)
    window._pokedex_view._on_card_clicked(idx_eevee)
    qtbot.wait(30)
    assert window._pokedex_view._catalog_panel.isVisible() is False
    assert window._pokedex_view._detail.isVisible() is True
    assert window._pokedex_view._detail._back_btn.isVisible() is True
    assert window._filter_row.isVisible() is False

    # Clicking '← Volver al catálogo' restores catalog and filters
    window._pokedex_view._detail._back_btn.click()
    qtbot.wait(30)
    assert window._pokedex_view._catalog_panel.isVisible() is True
    assert window._pokedex_view._detail.isVisible() is False
    assert window._filter_row.isVisible() is True

    # Restore wide mode -> both visible side-by-side again
    window.resize(1380, 840)
    qtbot.wait(40)
    assert window._compact_mode is False
    assert window._pokedex_view._catalog_panel.isVisible() is True
    assert window._pokedex_view._detail.isVisible() is True
    assert window._pokedex_view._detail._back_btn.isVisible() is False


def test_tracker_fast_1025_rows_custom_profiles_and_send_to_team(window: MainWindow, qtbot) -> None:
    t0 = time.perf_counter()
    window._select_nav(4)
    qtbot.wait(20)
    elapsed = time.perf_counter() - t0
    assert elapsed < 5.0, f"TrackerView took too long to open: {elapsed:.2f}s"

    tracker = window._tracker_view
    assert tracker._model.rowCount() == 1025

    tracker._profile_name_edit.setText("Radical Red Nuzlocke")
    tracker._on_create_profile()
    qtbot.wait(20)
    assert window._ctrl.active_profile.name == "Radical Red Nuzlocke"

    samurott = window._ctrl.repo.get_pokemon_form(503, ALL_GAMES_ID, profile_id=window._ctrl.active_profile_id)
    assert samurott is not None
    tracker._load_editor(samurott)
    tracker._ed_caught.setChecked(True)
    tracker._ed_nick.setText("Shogun")
    tracker._ed_level.setValue(68)
    tracker._ed_item.setText("Agua Mística")
    if tracker._ed_nature.count() > 2:
        tracker._ed_nature.setCurrentIndex(2)
    if tracker._ed_moves[0].count() > 1:
        tracker._ed_moves[0].setCurrentIndex(1)

    tracker._send_to_team()
    qtbot.wait(30)

    members = window._team_view._active_members()
    assert len(members) == 1
    assert members[0].pokemon.name == "Samurott"
    assert members[0].item == "Agua Mística"
    assert members[0].nature is not None
    assert len(members[0].moves) == 1


def test_generation_switch_updates_historical_rules_and_types(window: MainWindow, qtbot) -> None:
    # Switch to Gen V (canonical game_id = 11)
    idx_g5 = window._game_combo.findData(11)
    assert idx_g5 >= 0
    window._game_combo.setCurrentIndex(idx_g5)
    qtbot.wait(30)
    assert window._gen_badge.text() == "GEN V"
    assert window._pokedex_view._counter_lbl.text() == "649 especies registradas"

    # Switch to Gen I (canonical game_id = 2)
    idx_g1 = window._game_combo.findData(2)
    assert idx_g1 >= 0
    window._game_combo.setCurrentIndex(idx_g1)
    qtbot.wait(30)
    type_names_g1 = [window._type1_combo.itemText(i) for i in range(window._type1_combo.count())]
    assert "Hada" not in type_names_g1
    assert "Acero" not in type_names_g1
    assert "Siniestro" not in type_names_g1


def test_eevee_branched_evolution_tree_has_single_parent_arrow(window: MainWindow, qtbot) -> None:
    window._pokedex_view.focus_form_id(133)
    qtbot.wait(30)
    evo_strip = window._pokedex_view.detail_panel._evo_strip
    arrows = [lbl for lbl in evo_strip.findChildren(QLabel) if lbl.text() == "→"]
    assert len(arrows) == 1


def test_forms_filter_mega_regional_gmax_latest_base_version_and_clean_icon(window: MainWindow, qtbot) -> None:
    from PIL import Image

    # 1. Borderless icon has transparent corners (no outer black square box)
    icon_img = Image.open(PROJECT_ROOT / "ui_desktop" / "assets" / "kurodex_icon.png").convert("RGBA")
    assert icon_img.getpixel((0, 0))[3] == 0
    assert icon_img.getpixel((icon_img.width - 1, icon_img.height - 1))[3] == 0

    # 2. Single-form Pokémon (no extra versions beyond Base, e.g. #001 Bulbasaur) locks to latest gen (Gen IX)
    window._pokedex_view.focus_form_id(1)
    qtbot.wait(20)
    detail = window._pokedex_view.detail_panel
    assert detail._detail_game.generation_id == 9
    assert not detail._form_combo.isEnabled()
    assert "Última versión" in detail._form_combo.currentText()

    # 3. Multi-form Pokémon (Charizard) exposes Base + Mega X + Mega Y + Gigamax in Global mode
    window._pokedex_view.focus_form_id(6)
    qtbot.wait(20)
    assert detail._form_combo.isEnabled()
    form_labels = [detail._form_combo.itemText(i) for i in range(detail._form_combo.count())]
    assert any("Mega" in t for t in form_labels)
    assert any("Gigamax" in t for t in form_labels)

    # Selecting Mega-Charizard X switches types to Fuego / Dragón
    idx_mx = next(i for i, t in enumerate(form_labels) if "Mega-Charizard X" in t or "Mega X" in t)
    detail._form_combo.setCurrentIndex(idx_mx)
    qtbot.wait(20)
    assert detail._current is not None and detail._current.identifier == "charizard-mega-x"
    assert {t.identifier for t in detail._current.types} == {"fire", "dragon"}

    # 4. Top Formas filter lets users browse Regionales, Megas, and Gigamax directly in the catalog grid
    idx_reg = window._form_filter_combo.findData("regional")
    window._form_filter_combo.setCurrentIndex(idx_reg)
    qtbot.wait(30)
    assert window._pokedex_view._model.rowCount() >= 55

    idx_mega = window._form_filter_combo.findData("mega")
    window._form_filter_combo.setCurrentIndex(idx_mega)
    qtbot.wait(30)
    assert window._pokedex_view._model.rowCount() >= 90

    idx_gmax = window._form_filter_combo.findData("gmax")
    window._form_filter_combo.setCurrentIndex(idx_gmax)
    qtbot.wait(30)
    assert window._pokedex_view._model.rowCount() >= 30


def test_pokedex_zero_right_gap_and_ds_style_list_delegates(window: MainWindow, qtbot) -> None:
    from ui_desktop.views.team_view import _PokemonPickerDialog
    from ui_desktop.widgets.ds_list_delegate import (
        DsPokemonListDelegate,
        DsSpeciesCellDelegate,
        DsTypesCellDelegate,
    )

    # 1. Zero dead empty space on the right side of PokedexView in wide mode
    window.resize(1380, 840)
    qtbot.wait(40)
    pv = window._pokedex_view
    gap_right = pv.width() - (pv._detail.geometry().right() + 1)
    assert gap_right <= 2, f"Unexpected right-side empty gap in PokedexView: {gap_right}px"

    # 2. Switching form to Vulpix Alola updates evolution chain to Ninetales (Alola)
    pv.focus_form_id(10103)
    qtbot.wait(20)
    evo_labels = [lbl.text() for lbl in pv.detail_panel._evo_strip.findChildren(QLabel)]
    assert any("Ninetales (Alola)" in t for t in evo_labels)

    # 3. TrackerView uses Nintendo DS Pokédex-style sprite + Poké Ball + type pill delegates
    assert isinstance(window._tracker_view._table.itemDelegateForColumn(0), DsSpeciesCellDelegate)
    assert isinstance(window._tracker_view._table.itemDelegateForColumn(1), DsTypesCellDelegate)

    # 4. Team Builder picker uses DS-style delegate with sprites & type pills
    dlg = _PokemonPickerDialog(
        window._ctrl.repo.list_pokemon(ALL_GAMES_ID, regional_only=False)[:10],
        window,
        sprites=window._ctrl.sprites,
    )
    assert isinstance(dlg._list.itemDelegate(), DsPokemonListDelegate)
    dlg.close()


def test_compare_ds_picker_and_visible_primary_hidden_ability_descriptions(window: MainWindow, qtbot) -> None:
    from ui_desktop.widgets.controls import ClickableAbilityCard

    # 1. Pokédex detail panel uses unified clickable ability cards (no redundant separate buttons)
    window._pokedex_view.focus_form_id(1)
    qtbot.wait(20)
    detail = window._pokedex_view.detail_panel
    assert not hasattr(detail, "_abilities_box")
    detail_cards = detail._ability_desc_frame.findChildren(ClickableAbilityCard)
    assert len(detail_cards) == 2
    detail_desc_texts = [lbl.text() for lbl in detail._ability_desc_frame.findChildren(QLabel)]
    assert any("[Principal]" in t and "Espesura" in t for t in detail_desc_texts)
    assert any("[Oculta]" in t and "Clorofila" in t for t in detail_desc_texts)

    # 2. CompareView replaces old species dropdown + extra button with single DS selector button
    window._select_nav(1)
    qtbot.wait(20)
    cmp = window._compare_view
    assert not hasattr(cmp._left, "_species_combo")
    assert not hasattr(cmp._left, "_ds_pick_btn")
    assert not hasattr(cmp._left, "_ability_combo")
    assert cmp._left._pokemon_pick_btn.isVisible()
    assert cmp._right._pokemon_pick_btn.isVisible()

    # Load #001 Bulbasaur (Left) vs #006 Charizard Mega X (Right)
    cmp._left.set_species_id(1)
    cmp._right.set_species_id(6, form_id=10034)
    qtbot.wait(20)

    assert "Bulbasaur" in cmp._left._pokemon_pick_btn.text()
    assert "Charizard" in cmp._right._pokemon_pick_btn.text()
    left_ab_texts = [lbl.text() for lbl in cmp._left._abilities_desc_frame.findChildren(QLabel)]
    right_ab_texts = [lbl.text() for lbl in cmp._right._abilities_desc_frame.findChildren(QLabel)]
    assert any("[Principal]" in t and "Espesura" in t for t in left_ab_texts)
    assert any("[Oculta]" in t and "Clorofila" in t for t in left_ab_texts)
    assert cmp._right.current is not None and cmp._right.current.identifier == "charizard-mega-x"
    assert any("[Principal]" in t and "Garra Dura" in t for t in right_ab_texts)


def _avg_opaque_rgb(pixmap) -> tuple[float, float, float]:
    img = pixmap.toImage()
    rs = gs = bs = count = 0
    for y in range(img.height()):
        for x in range(img.width()):
            c = img.pixelColor(x, y)
            if c.alpha() > 180:
                rs += c.red()
                gs += c.green()
                bs += c.blue()
                count += 1
    assert count > 20, "Sprite pixmap has no opaque pixels"
    return (rs / count, gs / count, bs / count)


def test_vulpix_alola_pills_shiny_and_compact_reentry_pixels(window: MainWindow, qtbot) -> None:
    """Regression test for the exact Vulpix Alola + Shiny + re-entry bug reported on PC."""
    window.resize(900, 760)  # Compact tiling WM mode (like MangoWC/Hyprland)
    qtbot.wait(40)
    pv = window._pokedex_view
    dp = pv.detail_panel

    # 1. Search Vulpix and click card
    pv.apply_filters(search="vulpix")
    qtbot.wait(30)
    pv._on_card_clicked(pv._model.index(0, 0))
    qtbot.wait(30)

    assert dp._current is not None and dp._current.form_id == 37
    assert not dp._shiny_mode
    assert dp._form_pills_flow.isVisible()
    assert not dp._form_combo.isVisible()
    r_base, g_base, b_base = _avg_opaque_rgb(dp._sprite_lbl.pixmap())
    assert r_base > b_base + 35, f"Expected orange Fire Vulpix, got RGB={(r_base, g_base, b_base)}"

    # 2. Click "Forma de Alola" 1-click pill -> sprite MUST immediately switch to Ice Alola Vulpix
    pills = dp._form_pills_flow.findChildren(QPushButton)
    alola_btn = next(b for b in pills if "Alola" in b.text())
    alola_btn.click()
    qtbot.wait(30)

    assert dp._current is not None and dp._current.form_id == 10103
    assert {t.identifier for t in dp._current.types} == {"ice"}
    r_alola, g_alola, b_alola = _avg_opaque_rgb(dp._sprite_lbl.pixmap())
    assert b_alola >= r_alola - 5, f"Expected ice-white/blue Alola Vulpix, got RGB={(r_alola, g_alola, b_alola)}"
    # Version combo for Vulpix Alola only shows Gen VII..IX
    ver_gens = [dp._version_combo.itemData(i) for i in range(dp._version_combo.count())]
    assert 2 not in ver_gens  # Not Gen I
    assert 16 in ver_gens and 20 in ver_gens  # Gen VII & Gen IX

    # 3. Toggle Shiny ON -> must load Shiny Alola Vulpix (10103), NOT Normal Vulpix
    dp._shiny_btn.click()
    qtbot.wait(30)
    assert dp._shiny_mode is True
    assert dp._current.form_id == 10103
    r_ash, g_ash, b_ash = _avg_opaque_rgb(dp._sprite_lbl.pixmap())
    assert b_ash >= r_ash - 5, f"Expected Shiny Alola Vulpix, got RGB={(r_ash, g_ash, b_ash)}"

    # 4. Exit to catalog ("salgo y entro para buscar vulpix de nuevo")
    pv.show_catalog_in_compact()
    qtbot.wait(30)
    assert dp._shiny_mode is False

    pv.apply_filters(search="")
    pv.apply_filters(search="vulpix")
    qtbot.wait(30)
    pv._on_card_clicked(pv._model.index(0, 0))
    qtbot.wait(30)

    assert dp._current.form_id == 37
    assert dp._shiny_mode is False
    r_base2, _, b_base2 = _avg_opaque_rgb(dp._sprite_lbl.pixmap())
    assert r_base2 > b_base2 + 35

    # 5. Select Alola pill again -> MUST show Alola Normal, then Shiny -> MUST show Shiny Alola (NOT Normal Shiny!)
    alola_btn2 = next(b for b in dp._form_pills_flow.findChildren(QPushButton) if "Alola" in b.text())
    alola_btn2.click()
    qtbot.wait(30)
    assert dp._current.form_id == 10103
    r_alola2, _, b_alola2 = _avg_opaque_rgb(dp._sprite_lbl.pixmap())
    assert b_alola2 >= r_alola2 - 5

    dp._shiny_btn.click()
    qtbot.wait(30)
    assert dp._current.form_id == 10103
    r_ash2, _, b_ash2 = _avg_opaque_rgb(dp._sprite_lbl.pixmap())
    assert b_ash2 >= r_ash2 - 5, f"Re-entry Shiny Alola showed wrong sprite RGB={(r_ash2, b_ash2)}"


def test_all_multiform_species_switch_forms_and_shiny_cleanly(window: MainWindow, qtbot) -> None:
    """Verify every single one of the 208 multi-form species switches forms & shiny without getting stuck."""
    dp = window._pokedex_view.detail_panel
    conn = window._ctrl.repo._conn
    multi_species = [
        int(r[0])
        for r in conn.execute(
            "SELECT species_id FROM pokemon_forms GROUP BY species_id HAVING COUNT(*) > 1 ORDER BY species_id"
        ).fetchall()
    ]
    assert len(multi_species) >= 200

    for sid in multi_species:
        forms = window._ctrl.repo.get_forms_for_species(sid, ALL_GAMES_ID, include_all_forms=True)
        assert len(forms) >= 2
        dp.set_pokemon(forms[0])
        assert dp._current is not None and dp._current.form_id == forms[0].form_id

        # Check pill UI (2..8 forms) vs deferred combo UI (>8 forms)
        if len(forms) <= 8:
            pills = dp._form_pills_flow.findChildren(QPushButton)
            assert len(pills) == len(forms), f"Species {sid}: expected {len(forms)} form pills, got {len(pills)}"
        else:
            assert dp._form_combo.count() == len(forms)

        # Switch through every alternate form (via select_form, same path as pills & deferred combo)
        for alt in forms[1:]:
            dp.select_form(alt.form_id)
            assert dp._current is not None and dp._current.form_id == alt.form_id, (
                f"Species {sid}: failed switching to form {alt.form_id} ({alt.identifier})"
            )
            assert str(alt.form_id) in dp._current.sprite_path
            assert str(alt.form_id) in dp._current.shiny_path

        # Toggle shiny on last alternate form & verify form_id does NOT bounce back to base
        dp._shiny_btn.setChecked(True)
        assert dp._current.form_id == forms[-1].form_id
        dp._shiny_btn.setChecked(False)
        assert dp._current.form_id == forms[-1].form_id

        # Return to base form cleanly
        dp.select_form(forms[0].form_id)
        assert dp._current.form_id == forms[0].form_id


def test_pc_language_switcher_live_pt_br_en_and_lazy_startup(window: MainWindow, qtbot) -> None:
    # 1. Secondary tabs are lazily created on demand (fast startup)
    assert 0 in window._lazy_views
    assert 1 not in window._lazy_views  # CompareView not built until visited

    # 2. Switch language live to Brazilian Portuguese
    window._ctrl.set_language("pt_BR")
    qtbot.wait(30)
    assert window._ctrl.active_language == "pt_BR"
    assert window._nav_buttons[2].text() == "Equipes"
    assert window._clear_btn.text() == "Limpar filtros"
    assert "PT-BR" in window._lang_btn.text()

    # 3. Switch language live to English
    window._ctrl.set_language("en")
    qtbot.wait(30)
    assert window._ctrl.active_language == "en"
    assert window._nav_buttons[2].text() == "Teams"
    assert window._clear_btn.text() == "Clear filters"
    assert "EN" in window._lang_btn.text()

    # Restore Spanish cleanly
    window._ctrl.set_language("es")
    qtbot.wait(20)
    assert window._nav_buttons[2].text() == "Equipos"


def test_encyclopedia_four_tabs_items_natures_and_gen1_abilities(window: MainWindow, qtbot) -> None:
    # Navigate to EncyclopediaView (index 3)
    window._select_nav(3)
    qtbot.wait(30)
    enc = window._encyclopedia_view

    # 1. Exact 4-tab order: Movimientos -> Objetos -> Habilidades -> Naturalezas
    assert enc._tabs.count() == 4
    tab_titles = [enc._tabs.tabText(i) for i in range(4)]
    assert "Movimientos" in tab_titles[0]
    assert "Objetos" in tab_titles[1]
    assert "Habilidades" in tab_titles[2]
    assert "Naturalezas" in tab_titles[3]

    # 2. Items tab lists items and filters by text ("Garra Rápida") and category ("held_battle")
    enc._tabs.setCurrentIndex(1)
    qtbot.wait(20)
    assert enc._items_table.rowCount() >= 480

    idx_held = enc._item_cat_combo.findData("held_battle")
    assert idx_held >= 0
    enc._item_cat_combo.setCurrentIndex(idx_held)
    qtbot.wait(20)
    held_count = enc._items_table.rowCount()
    assert 0 < held_count < 480

    enc._item_search.setText("Garra Rápida")
    qtbot.waitUntil(lambda: enc._items_table.rowCount() == 1, timeout=1500)
    assert enc._items_table.item(0, 0).text() == "Garra Rápida"
    assert "20%" in enc._items_table.item(0, 2).text()

    # 3. Natures tab filters by "Solo neutras" (5 rows) and +10% / −10%
    enc._tabs.setCurrentIndex(3)
    qtbot.wait(20)
    assert enc._natures_table.rowCount() == 25

    enc._nature_neutral_chk.setChecked(True)
    qtbot.wait(20)
    assert enc._natures_table.rowCount() == 5
    assert not enc._nature_up_combo.isEnabled()
    assert not enc._nature_down_combo.isEnabled()

    enc._nature_neutral_chk.setChecked(False)
    qtbot.wait(20)
    assert enc._nature_up_combo.isEnabled()
    assert enc._nature_down_combo.isEnabled()
    assert enc._natures_table.rowCount() == 25

    idx_up_spe = enc._nature_up_combo.findData("spe")
    idx_down_spa = enc._nature_down_combo.findData("spa")
    assert idx_up_spe >= 0 and idx_down_spa >= 0
    assert "+10%" in enc._nature_up_combo.itemText(idx_up_spe)
    assert "−10%" in enc._nature_down_combo.itemText(idx_down_spa)

    enc._nature_up_combo.setCurrentIndex(idx_up_spe)
    enc._nature_down_combo.setCurrentIndex(idx_down_spa)
    qtbot.wait(20)
    assert enc._natures_table.rowCount() == 1
    assert enc._natures_table.item(0, 1).text() == "Jolly"

    # 4. In Gen I, Abilities tab shows the Gen I-II notice banner AND still loads reference abilities
    enc._tabs.setCurrentIndex(2)
    idx_g1 = window._game_combo.findData(2)
    assert idx_g1 >= 0
    window._game_combo.setCurrentIndex(idx_g1)
    qtbot.wait(30)
    assert enc._ab_gen12_banner.isVisible() is True
    assert enc._ab_table.rowCount() > 0


def test_encyclopedia_view_has_no_direct_qt_imports() -> None:
    """Compatibility invariant: ui_desktop/views/encyclopedia_view.py must only import Qt via qt_compat."""
    import ast

    target = PROJECT_ROOT / "ui_desktop" / "views" / "encyclopedia_view.py"
    tree = ast.parse(target.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(("PySide6", "PyQt5", "PyQt")), (
                    f"Direct Qt import {alias.name!r} in {target}"
                )
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith(("PySide6", "PyQt5", "PyQt")), (
                f"Direct Qt import from {node.module!r} in {target}"
            )
