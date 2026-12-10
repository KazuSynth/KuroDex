"""Hybrid 50/50 Online PokéAPI support with strictly invisible temporary caching.

- Local SQLite (data/pokedex.db) and bundled sprites remain primary and instant.
- When a sprite (e.g. Gigantamax, alternate/battle form, or shiny) or extra
  metadata is missing locally, this module fetches it from PokéAPI / PokéAPI
  Sprites over HTTPS in the background.
- Downloaded bytes are stored ONLY in a dot-prefixed OS temporary directory
  (tempfile.TemporaryDirectory) and RAM, NEVER inside visible project folders,
  and are automatically deleted when KuroDex exits.
"""

from __future__ import annotations

import atexit
import hashlib
import json
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

SPRITE_BASE = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon"
API_BASE = "https://pokeapi.co/api/v2"
USER_AGENT = "KuroDex/1.0 (Hybrid Local+Online Pokedex)"


def build_sprite_candidate_urls(form_id: int, generation_id: int, shiny: bool = False) -> list[str]:
    """Return ordered PokéAPI sprite URLs for a form/generation/shiny combination."""
    shiny_seg = "shiny/" if shiny else ""
    urls: list[str] = []

    if form_id <= 1025:
        if generation_id == 1:
            if not shiny:
                urls.append(f"{SPRITE_BASE}/versions/generation-i/yellow/transparent/{form_id}.png")
                urls.append(f"{SPRITE_BASE}/versions/generation-i/red-blue/transparent/{form_id}.png")
        elif generation_id == 2:
            urls.append(f"{SPRITE_BASE}/versions/generation-ii/crystal/transparent/{shiny_seg}{form_id}.png")
        elif generation_id == 3:
            urls.append(f"{SPRITE_BASE}/versions/generation-iii/emerald/{shiny_seg}{form_id}.png")
            urls.append(f"{SPRITE_BASE}/versions/generation-iii/ruby-sapphire/{shiny_seg}{form_id}.png")
        elif generation_id == 4:
            urls.append(f"{SPRITE_BASE}/versions/generation-iv/platinum/{shiny_seg}{form_id}.png")
        elif generation_id == 5:
            urls.append(f"{SPRITE_BASE}/versions/generation-v/black-white/{shiny_seg}{form_id}.png")

    # High-res modern artwork + Home + standard sprites (covers Megas, Regional, G-Max, Shinies)
    urls.extend(
        [
            f"{SPRITE_BASE}/other/official-artwork/{shiny_seg}{form_id}.png",
            f"{SPRITE_BASE}/other/home/{shiny_seg}{form_id}.png",
            f"{SPRITE_BASE}/{shiny_seg}{form_id}.png",
        ]
    )
    return urls


class EphemeralOnlineSupport:
    """Thread-safe 50/50 online PokéAPI helper backed by an invisible OS temp directory."""

    def __init__(self, enabled: bool = True, timeout: float = 5.0) -> None:
        self._enabled = enabled
        self._timeout = timeout
        self._lock = threading.Lock()
        self._tmp_dir_obj = tempfile.TemporaryDirectory(prefix=".kurodex_tmp_")
        self._tmp_root = Path(self._tmp_dir_obj.name)
        self._mem_sprites: dict[str, bytes] = {}
        self._mem_json: dict[str, dict[str, Any]] = {}
        self._failed_keys: set[str] = set()
        self._closed = False
        atexit.register(self.cleanup)

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled

    @property
    def temp_dir(self) -> Path:
        """Hidden OS temp directory (auto-removed on exit, never inside project workspace)."""
        return self._tmp_root

    def _cache_file_for_key(self, key: str, ext: str) -> Path:
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]
        return self._tmp_root / f".{digest}.{ext}"

    def _http_get(self, url: str) -> bytes | None:
        if not self._enabled or self._closed:
            return None
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                if resp.status == 200:
                    data = resp.read()
                    if data:
                        return data
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
            return None
        return None

    def get_cached_sprite_bytes(self, rel_key: str) -> bytes | None:
        with self._lock:
            if rel_key in self._mem_sprites:
                return self._mem_sprites[rel_key]
        if self._closed:
            return None
        fpath = self._cache_file_for_key(rel_key, "bin")
        if fpath.exists() and fpath.stat().st_size > 0:
            try:
                data = fpath.read_bytes()
                with self._lock:
                    if len(self._mem_sprites) < 250:
                        self._mem_sprites[rel_key] = data
                return data
            except OSError:
                return None
        return None

    def fetch_sprite_bytes(
        self,
        rel_key: str,
        form_id: int,
        generation_id: int,
        shiny: bool = False,
    ) -> bytes | None:
        """Fetch sprite from PokéAPI into invisible temporary cache only (never visible workspace)."""
        cached = self.get_cached_sprite_bytes(rel_key)
        if cached is not None:
            return cached
        if not self._enabled or self._closed:
            return None
        with self._lock:
            if rel_key in self._failed_keys:
                return None

        for url in build_sprite_candidate_urls(form_id, generation_id, shiny=shiny):
            data = self._http_get(url)
            if data and len(data) > 64:
                self._store_temp_sprite(rel_key, data)
                return data

        with self._lock:
            self._failed_keys.add(rel_key)
        return None

    def _store_temp_sprite(self, rel_key: str, data: bytes) -> None:
        if self._closed:
            return
        try:
            fpath = self._cache_file_for_key(rel_key, "bin")
            fpath.write_bytes(data)
        except OSError:
            pass
        with self._lock:
            if len(self._mem_sprites) >= 250:
                self._mem_sprites.pop(next(iter(self._mem_sprites)))
            self._mem_sprites[rel_key] = data

    def fetch_pokemon_enrichment(self, identifier: str, species_id: int) -> dict[str, Any] | None:
        """Fetch lightweight supplemental PokéAPI metadata into invisible temp cache."""
        cache_key = f"poke:{identifier}:{species_id}"
        with self._lock:
            if cache_key in self._mem_json:
                return self._mem_json[cache_key]
            if cache_key in self._failed_keys:
                return None
        if not self._enabled or self._closed:
            return None

        fpath = self._cache_file_for_key(cache_key, "json")
        if fpath.exists():
            try:
                parsed = json.loads(fpath.read_text(encoding="utf-8"))
                with self._lock:
                    self._mem_json[cache_key] = parsed
                return parsed
            except (OSError, ValueError):
                pass

        raw = self._http_get(f"{API_BASE}/pokemon/{identifier}")
        if not raw:
            with self._lock:
                self._failed_keys.add(cache_key)
            return None

        try:
            payload = json.loads(raw.decode("utf-8"))
        except ValueError:
            return None

        sprites = payload.get("sprites") or {}
        other = sprites.get("other") or {}
        official = other.get("official-artwork") or {}
        home = other.get("home") or {}

        enriched: dict[str, Any] = {
            "identifier": identifier,
            "species_id": species_id,
            "height_dm": int(payload.get("height") or 0),
            "weight_hg": int(payload.get("weight") or 0),
            "base_experience": payload.get("base_experience"),
            "sprite_url": official.get("front_default") or home.get("front_default") or sprites.get("front_default") or "",
            "shiny_url": official.get("front_shiny") or home.get("front_shiny") or sprites.get("front_shiny") or "",
            "moves_count": len(payload.get("moves") or []),
        }

        try:
            fpath.write_text(json.dumps(enriched, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass
        with self._lock:
            self._mem_json[cache_key] = enriched
        return enriched

    def clear_failed(self) -> None:
        with self._lock:
            self._failed_keys.clear()

    def cleanup(self) -> None:
        if self._closed:
            return
        self._closed = True
        with self._lock:
            self._mem_sprites.clear()
            self._mem_json.clear()
            self._failed_keys.clear()
        try:
            self._tmp_dir_obj.cleanup()
        except OSError:
            pass
