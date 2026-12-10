"""Complete & selective historical sprite downloader & WebP optimizer for KuroDex.

Supports:
1. Full 100% offline sync (--full-offline): fast sparse git clone of PokeAPI/sprites + local
   parallel WebP conversion for ALL 6,460 unique historical + official normal & shiny sprites.
2. Selective generation sync (--gen N [--game-id G] [--shiny]): HTTP download for one generation.
"""

from __future__ import annotations

import argparse
import io
import shutil
import sqlite3
import subprocess
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable

from PIL import Image

SPRITES_BASE = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon"

GEN_URL_TEMPLATES: dict[int, tuple[str, str]] = {
    1: (
        f"{SPRITES_BASE}/versions/generation-i/yellow/transparent/{{pid}}.png",
        f"{SPRITES_BASE}/versions/generation-i/yellow/transparent/{{pid}}.png",
    ),
    2: (
        f"{SPRITES_BASE}/versions/generation-ii/crystal/transparent/{{pid}}.png",
        f"{SPRITES_BASE}/versions/generation-ii/crystal/transparent/shiny/{{pid}}.png",
    ),
    3: (
        f"{SPRITES_BASE}/versions/generation-iii/emerald/{{pid}}.png",
        f"{SPRITES_BASE}/versions/generation-iii/ruby-sapphire/shiny/{{pid}}.png",
    ),
    4: (
        f"{SPRITES_BASE}/versions/generation-iv/platinum/{{pid}}.png",
        f"{SPRITES_BASE}/versions/generation-iv/platinum/shiny/{{pid}}.png",
    ),
    5: (
        f"{SPRITES_BASE}/versions/generation-v/black-white/{{pid}}.png",
        f"{SPRITES_BASE}/versions/generation-v/black-white/shiny/{{pid}}.png",
    ),
}

SPARSE_SPRITE_DIRS = [
    "sprites/pokemon/shiny",
    "sprites/pokemon/other/official-artwork",
    "sprites/pokemon/other/home",
    "sprites/pokemon/versions/generation-i/yellow/transparent",
    "sprites/pokemon/versions/generation-ii/crystal/transparent",
    "sprites/pokemon/versions/generation-iii/emerald",
    "sprites/pokemon/versions/generation-iii/ruby-sapphire/shiny",
    "sprites/pokemon/versions/generation-iv/platinum",
    "sprites/pokemon/versions/generation-v/black-white",
]


def _save_pil_to_webp(img: Image.Image, dest_path: Path, generation_id: int) -> bool:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    rgba = img.convert("RGBA")
    if max(rgba.size) > 256:
        rgba.thumbnail((256, 256), Image.Resampling.LANCZOS)
    is_pixel_art = generation_id <= 5 and max(rgba.size) <= 128
    rgba.save(
        dest_path,
        format="WEBP",
        lossless=is_pixel_art,
        quality=88,
        method=4,
    )
    return True


def candidate_urls_for(form_id: int, generation_id: int, shiny: bool = False) -> list[str]:
    """Return ordered list of PokéAPI sprite URLs from most historically accurate to fallback."""
    urls: list[str] = []
    if generation_id in GEN_URL_TEMPLATES:
        normal_tpl, shiny_tpl = GEN_URL_TEMPLATES[generation_id]
        urls.append((shiny_tpl if shiny else normal_tpl).format(pid=form_id))
    if shiny:
        urls.append(f"{SPRITES_BASE}/other/home/shiny/{form_id}.png")
        urls.append(f"{SPRITES_BASE}/other/official-artwork/shiny/{form_id}.png")
        urls.append(f"{SPRITES_BASE}/shiny/{form_id}.png")
    else:
        urls.append(f"{SPRITES_BASE}/other/official-artwork/{form_id}.png")
        urls.append(f"{SPRITES_BASE}/other/home/{form_id}.png")
        urls.append(f"{SPRITES_BASE}/{form_id}.png")
    return urls


def _candidate_local_pngs(
    repo_pokemon_dir: Path,
    form_id: int,
    species_id: int,
    generation_id: int,
    shiny: bool,
) -> list[Path]:
    """Return ordered list of local PNG candidates inside cloned PokeAPI/sprites repo."""
    candidates: list[Path] = []
    ids_to_try = [form_id] if form_id == species_id else [form_id, species_id]
    for pid in ids_to_try:
        if generation_id == 1:
            candidates.append(repo_pokemon_dir / f"versions/generation-i/yellow/transparent/{pid}.png")
        elif generation_id == 2:
            sub = "shiny/" if shiny else ""
            candidates.append(repo_pokemon_dir / f"versions/generation-ii/crystal/transparent/{sub}{pid}.png")
        elif generation_id == 3:
            if shiny:
                candidates.append(repo_pokemon_dir / f"versions/generation-iii/ruby-sapphire/shiny/{pid}.png")
            else:
                candidates.append(repo_pokemon_dir / f"versions/generation-iii/emerald/{pid}.png")
        elif generation_id == 4:
            sub = "shiny/" if shiny else ""
            candidates.append(repo_pokemon_dir / f"versions/generation-iv/platinum/{sub}{pid}.png")
        elif generation_id == 5:
            sub = "shiny/" if shiny else ""
            candidates.append(repo_pokemon_dir / f"versions/generation-v/black-white/{sub}{pid}.png")

        if shiny:
            candidates.append(repo_pokemon_dir / f"other/home/shiny/{pid}.png")
            candidates.append(repo_pokemon_dir / f"other/official-artwork/shiny/{pid}.png")
            candidates.append(repo_pokemon_dir / f"shiny/{pid}.png")
            candidates.append(repo_pokemon_dir / f"other/official-artwork/{pid}.png")
            candidates.append(repo_pokemon_dir / f"other/home/{pid}.png")
            candidates.append(repo_pokemon_dir / f"{pid}.png")
        else:
            candidates.append(repo_pokemon_dir / f"other/official-artwork/{pid}.png")
            candidates.append(repo_pokemon_dir / f"other/home/{pid}.png")
            candidates.append(repo_pokemon_dir / f"{pid}.png")
    return candidates


def fetch_and_save_sprite(
    form_id: int,
    generation_id: int,
    dest_path: Path,
    shiny: bool = False,
    timeout: float = 10.0,
) -> bool:
    """Download single sprite via HTTP and store optimized WebP at dest_path."""
    if dest_path.exists() and dest_path.stat().st_size > 0:
        return True

    headers = {"User-Agent": "KuroDex/1.0"}
    for url in candidate_urls_for(form_id, generation_id, shiny=shiny):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
            img = Image.open(io.BytesIO(raw))
            return _save_pil_to_webp(img, dest_path, generation_id)
        except (urllib.error.URLError, urllib.error.HTTPError, OSError, ValueError):
            continue
    return False


def _convert_from_local_repo(
    repo_pokemon_dir: Path,
    form_id: int,
    species_id: int,
    generation_id: int,
    dest_path: Path,
    shiny: bool,
) -> bool:
    if dest_path.exists() and dest_path.stat().st_size > 0:
        return True
    for png in _candidate_local_pngs(repo_pokemon_dir, form_id, species_id, generation_id, shiny):
        if png.exists() and png.stat().st_size > 0:
            try:
                with Image.open(png) as img:
                    return _save_pil_to_webp(img, dest_path, generation_id)
            except OSError:
                continue
    return False


def sync_all_offline_sprites(
    db_path: Path,
    sprites_dir: Path,
    max_workers: int = 12,
) -> tuple[int, int]:
    """Download and convert 100% of all normal & shiny sprites referenced in pokedex.db for full offline use."""
    conn = sqlite3.connect(str(db_path))
    rows = conn.execute(
        """
        SELECT DISTINCT pgd.form_id, pf.species_id, pgd.generation_id, pgd.sprite_path, pgd.shiny_path
        FROM pokemon_gen_data pgd
        INNER JOIN pokemon_forms pf ON pf.id = pgd.form_id
        ORDER BY pgd.generation_id, pgd.form_id
        """
    ).fetchall()
    conn.close()

    # Deduplicate by target relative path (Gen 6..9 all share official/{id}.webp)
    unique_jobs: dict[str, tuple[int, int, int, Path, bool]] = {}
    for form_id, species_id, gen_id, sprite_rel, shiny_rel in rows:
        if sprite_rel and sprite_rel not in unique_jobs:
            unique_jobs[sprite_rel] = (form_id, species_id, gen_id, sprites_dir / sprite_rel, False)
        if shiny_rel and shiny_rel not in unique_jobs:
            unique_jobs[shiny_rel] = (form_id, species_id, gen_id, sprites_dir / shiny_rel, True)

    missing_jobs = [job for job in unique_jobs.values() if not (job[3].exists() and job[3].stat().st_size > 0)]
    total = len(unique_jobs)
    already_done = total - len(missing_jobs)
    if not missing_jobs:
        return total, total

    git_bin = shutil.which("git")
    tmp_repo = sprites_dir.parent / "_pokeapi_sprites_tmp"
    if tmp_repo.exists():
        shutil.rmtree(tmp_repo, ignore_errors=True)

    succeeded = already_done
    try:
        if git_bin:
            print(f"Clonando PokeAPI/sprites (sparse) para generar {len(missing_jobs)} sprites faltantes...")
            subprocess.run(
                [
                    git_bin,
                    "clone",
                    "--depth",
                    "1",
                    "--filter=blob:none",
                    "--sparse",
                    "https://github.com/PokeAPI/sprites.git",
                    str(tmp_repo),
                ],
                check=True,
            )
            subprocess.run(
                [git_bin, "-C", str(tmp_repo), "sparse-checkout", "set", "--cone", *SPARSE_SPRITE_DIRS],
                check=True,
            )
            repo_pokemon_dir = tmp_repo / "sprites" / "pokemon"

            with ThreadPoolExecutor(max_workers=max_workers) as pool:
                futures = [
                    pool.submit(_convert_from_local_repo, repo_pokemon_dir, fid, sid, gen, dest, shiny)
                    for fid, sid, gen, dest, shiny in missing_jobs
                ]
                for fut in as_completed(futures):
                    if fut.result():
                        succeeded += 1
        else:
            with ThreadPoolExecutor(max_workers=max_workers) as pool:
                futures = [
                    pool.submit(fetch_and_save_sprite, fid, gen, dest, shiny)
                    for fid, _sid, gen, dest, shiny in missing_jobs
                ]
                for fut in as_completed(futures):
                    if fut.result():
                        succeeded += 1
    finally:
        if tmp_repo.exists():
            shutil.rmtree(tmp_repo, ignore_errors=True)

    # Second pass: for any rare sprite still missing after sparse checkout (e.g. root pokemon/{id}.png), fetch via HTTP
    still_missing = [job for job in unique_jobs.values() if not (job[3].exists() and job[3].stat().st_size > 0)]
    if still_missing:
        print(f"Completando {len(still_missing)} sprites residuales vía HTTP...")
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = [
                pool.submit(fetch_and_save_sprite, fid, gen, dest, shiny)
                for fid, _sid, gen, dest, shiny in still_missing
            ]
            for fut in as_completed(futures):
                if fut.result():
                    succeeded += 1

    # Final local guarantee: if a rare non-mainline form (e.g. Z-A mega without published artwork) still has no upstream PNG,
    # copy its species' official/default WebP locally so ZERO broken sprites or 2-letter placeholders ever appear offline.
    final_missing = [job for job in unique_jobs.values() if not (job[3].exists() and job[3].stat().st_size > 0)]
    for fid, sid, gen, dest, shiny in final_missing:
        sub = "shiny/" if shiny else ""
        for fallback_rel in (
            f"official/{sub}{fid}.webp",
            f"official/{fid}.webp",
            f"official/{sub}{sid}.webp",
            f"official/{sid}.webp",
            f"gen5/{sub}{sid}.webp",
            f"gen5/{sid}.webp",
        ):
            src = sprites_dir / fallback_rel
            if src.exists() and src.stat().st_size > 0:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dest)
                succeeded += 1
                break

    ready = sum(1 for job in unique_jobs.values() if job[3].exists() and job[3].stat().st_size > 0)
    return ready, total


def sync_sprites_for_generation(
    db_path: Path,
    sprites_dir: Path,
    generation_id: int,
    include_shiny: bool = False,
    regional_game_id: int | None = None,
    max_workers: int = 12,
    progress_cb: Callable[[int, int], None] | None = None,
) -> tuple[int, int]:
    """Download sprites for a single generation (or a specific game's regional dex)."""
    conn = sqlite3.connect(str(db_path))
    if regional_game_id is not None:
        rows = conn.execute(
            """
            SELECT DISTINCT pgd.form_id, pgd.sprite_path, pgd.shiny_path
            FROM pokemon_gen_data pgd
            JOIN pokemon_forms pf ON pf.id = pgd.form_id
            JOIN regional_dex_entries rde ON rde.species_id = pf.species_id
            WHERE pgd.generation_id = ? AND rde.game_id = ? AND pf.is_default = 1
            ORDER BY rde.entry_order
            """,
            (generation_id, regional_game_id),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT form_id, sprite_path, shiny_path
            FROM pokemon_gen_data
            WHERE generation_id = ?
            ORDER BY form_id
            """,
            (generation_id,),
        ).fetchall()
    conn.close()

    tasks: list[tuple[int, int, Path, bool]] = []
    for form_id, sprite_rel, shiny_rel in rows:
        tasks.append((form_id, generation_id, sprites_dir / sprite_rel, False))
        if include_shiny:
            tasks.append((form_id, generation_id, sprites_dir / shiny_rel, True))

    total = len(tasks)
    completed = 0
    succeeded = 0

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [
            pool.submit(fetch_and_save_sprite, fid, gen, path, shiny)
            for fid, gen, path, shiny in tasks
        ]
        for fut in as_completed(futures):
            completed += 1
            if fut.result():
                succeeded += 1
            if progress_cb:
                progress_cb(completed, total)

    return succeeded, total


def main() -> None:
    parser = argparse.ArgumentParser(description="Sincronizador de sprites históricos para KuroDex")
    parser.add_argument("--full-offline", action="store_true", help="Descargar todos los sprites (Gen I–IX, formas y shiny)")
    parser.add_argument("--gen", type=int, default=5, help="Generación a descargar (1..9)")
    parser.add_argument("--game-id", type=int, default=None, help="Opcional: solo Dex regional de este juego")
    parser.add_argument("--shiny", action="store_true", help="Incluir variantes variocolor (shiny)")
    parser.add_argument("--workers", type=int, default=12, help="Hilos paralelos de procesamiento")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    db_path = root / "data" / "pokedex.db"
    sprites_dir = root / "data" / "sprites"

    if args.full_offline:
        ok, total = sync_all_offline_sprites(db_path=db_path, sprites_dir=sprites_dir, max_workers=args.workers)
    else:
        ok, total = sync_sprites_for_generation(
            db_path=db_path,
            sprites_dir=sprites_dir,
            generation_id=args.gen,
            include_shiny=args.shiny,
            regional_game_id=args.game_id,
            max_workers=args.workers,
        )
    print(f"Sprites listos: {ok}/{total} en {sprites_dir}")


if __name__ == "__main__":
    main()
