"""Download official PokéAPI CSV dataset via sparse git checkout or raw GitHub HTTP."""

from __future__ import annotations

import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

REQUIRED_CSVS = [
    "abilities.csv",
    "ability_names.csv",
    "ability_prose.csv",
    "ability_flavor_text.csv",
    "egg_group_prose.csv",
    "encounters.csv",
    "encounter_methods.csv",
    "encounter_method_prose.csv",
    "encounter_slots.csv",
    "evolution_triggers.csv",
    "generations.csv",
    "growth_rate_prose.csv",
    "item_categories.csv",
    "item_flavor_text.csv",
    "item_game_indices.csv",
    "item_names.csv",
    "item_prose.csv",
    "items.csv",
    "location_areas.csv",
    "location_names.csv",
    "locations.csv",
    "move_changelog.csv",
    "move_damage_classes.csv",
    "move_effect_prose.csv",
    "move_flavor_text.csv",
    "move_meta.csv",
    "move_meta_stat_changes.csv",
    "move_names.csv",
    "move_targets.csv",
    "moves.csv",
    "nature_names.csv",
    "natures.csv",
    "pokedex_version_groups.csv",
    "pokemon.csv",
    "pokemon_abilities.csv",
    "pokemon_abilities_past.csv",
    "pokemon_dex_numbers.csv",
    "pokemon_egg_groups.csv",
    "pokemon_evolution.csv",
    "pokemon_form_names.csv",
    "pokemon_forms.csv",
    "pokemon_move_methods.csv",
    "pokemon_moves.csv",
    "pokemon_species.csv",
    "pokemon_species_flavor_text.csv",
    "pokemon_species_names.csv",
    "pokemon_stats.csv",
    "pokemon_stats_past.csv",
    "pokemon_types.csv",
    "pokemon_types_past.csv",
    "stats.csv",
    "type_efficacy.csv",
    "type_efficacy_past.csv",
    "type_names.csv",
    "types.csv",
    "version_groups.csv",
    "versions.csv",
]

RAW_BASE_URL = "https://raw.githubusercontent.com/PokeAPI/pokeapi/master/data/v2/csv"


def download_via_sparse_git(target_dir: Path) -> bool:
    """Use git sparse-checkout to fetch data/v2/csv quickly."""
    git_bin = shutil.which("git")
    if not git_bin:
        return False

    tmp_repo = target_dir.parent / "_pokeapi_sparse_tmp"
    if tmp_repo.exists():
        shutil.rmtree(tmp_repo)

    try:
        subprocess.run(
            [
                git_bin,
                "clone",
                "--depth",
                "1",
                "--filter=blob:none",
                "--sparse",
                "https://github.com/PokeAPI/pokeapi.git",
                str(tmp_repo),
            ],
            check=True,
        )
        subprocess.run(
            [git_bin, "-C", str(tmp_repo), "sparse-checkout", "set", "data/v2/csv"],
            check=True,
        )
        src_csv = tmp_repo / "data" / "v2" / "csv"
        target_dir.mkdir(parents=True, exist_ok=True)
        for csv_file in src_csv.glob("*.csv"):
            shutil.copy2(csv_file, target_dir / csv_file.name)
        return True
    except subprocess.CalledProcessError as exc:
        print(f"Git sparse checkout failed: {exc}", file=sys.stderr)
        return False
    finally:
        if tmp_repo.exists():
            shutil.rmtree(tmp_repo, ignore_errors=True)


def download_via_http(target_dir: Path) -> None:
    """Fallback: download required CSVs directly from GitHub raw."""
    target_dir.mkdir(parents=True, exist_ok=True)
    for filename in REQUIRED_CSVS:
        dest = target_dir / filename
        if dest.exists() and dest.stat().st_size > 0:
            continue
        url = f"{RAW_BASE_URL}/{filename}"
        print(f"Downloading {filename}...")
        urllib.request.urlretrieve(url, dest)


def ensure_pokeapi_csvs(target_dir: Path) -> Path:
    """Ensure PokéAPI CSVs exist in target_dir."""
    if target_dir.exists() and all((target_dir / name).exists() for name in ("pokemon.csv", "pokemon_species.csv", "moves.csv", "pokemon_moves.csv")):
        return target_dir

    print(f"Fetching official PokéAPI CSV dataset into {target_dir}...")
    if not download_via_sparse_git(target_dir):
        download_via_http(target_dir)
    return target_dir


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    out = ensure_pokeapi_csvs(project_root / "data" / "pokeapi_csv")
    csv_count = len(list(out.glob("*.csv")))
    print(f"Ready: {csv_count} CSV files in {out}")
