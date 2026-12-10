# KuroDex — Pokédex Histórica y Analizador Estratégico de Equipos

Aplicación de escritorio nativa (**Windows y Linux**) construida con **Python + PySide6 (Qt6)** y base de datos **SQLite local 100% offline**, con arquitectura desacoplada en tres capas lista para portar a Android.

## Características Principales

- **Fidelidad Histórica Estricta (Gen I–IX):** Selecciona cualquier entrega principal (desde *Rojo/Azul* hasta *Escarlata/Púrpura*) y cambia al instante el catálogo, estadísticas base históricas, tipos (ej. Clefairy Normal en Gen V vs. Hada en Gen VI), habilidades (ej. Gengar con Levitación hasta Gen VI), movimientos, división Físico/Especial pre-Gen IV, tabla de efectividades y sprites.
- **Regla Estricta Cero IDs Visibles:** Ninguna tarjeta, lista, tabla o encabezado muestra números de Pokédex ni claves internas de SQLite.
- **Tema Nativo Carbono Mate y Rojo Carmesí:** Diseño de alto contraste con navegación lateral fija, búsqueda instantánea (debounce 150 ms) y ficha técnica compacta.
- **Analizador Estratégico de Equipos:** 6 ranuras editables, matriz defensiva con conciencia de habilidades, cobertura ofensiva con división Físico/Especial histórica, verificador de velocidad (*Speed Tiers*), motor de recomendaciones inteligentes e importación/exportación en formato **Pokémon Showdown**.
- **Enciclopedias Secundarias y Living Dex:** Move Dex, Ability Dex, Tabla de Naturalezas, Comparador lado a lado y Progreso de Captura independiente por juego con apodos y notas personales.

## Estructura del Proyecto

```text
KuroDex/
├── docs/                # Especificaciones PDF, mockups, ícono y notas
├── data/                # Base de datos local (pokedex.db) y sprites WebP
├── etl/                 # Descarga de CSVs de PokéAPI, schema.sql, build_database y sync_sprites
├── core/                # Lógica pura en Python (sin PySide6, portable a Android)
├── ui_desktop/          # Interfaz gráfica nativa PySide6 (Qt6) para Windows y Linux
├── packaging/           # PyInstaller spec y scripts de empaquetado Linux/Windows
└── tests/               # Pruebas unitarias de core/ y pruebas headless de interfaz
```

## Instalación y Uso (Linux y Windows)

### Linux (EndeavourOS / Arch / Ubuntu / Fedora)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Construir la base de datos histórica local (una sola vez)
python -m etl.build_database

# (Opcional) Descargar sprites históricos en WebP (ej. Gen V regional)
python -m etl.sync_sprites --gen 5 --game-id 11 --shiny

# Ejecutar KuroDex
python kurodex.py
```

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Construir la base de datos histórica local (una sola vez)
python -m etl.build_database

# (Opcional) Descargar sprites históricos en WebP
python -m etl.sync_sprites --gen 5 --game-id 11 --shiny

# Ejecutar KuroDex
python kurodex.py
```

## Atajos de Teclado

- `Ctrl + F`: Enfocar el buscador instantáneo
- `S`: Alternar sprite Normal / Variocolor (Shiny)
- `C`: Marcar o desmarcar como Capturado (Living Dex)
- `Ctrl + 1..5`: Cambiar entre Pokédex, Comparador, Constructor de Equipos, Enciclopedia y Progreso

## Empaquetado (Ejecutable Nativo)

- **Linux:** `./packaging/build_linux.sh` → genera `dist/KuroDex/KuroDex`
- **Windows:** `.\packaging\build_windows.ps1` → genera `dist\KuroDex\KuroDex.exe`
- **CI Multiplataforma:** `.github/workflows/release-desktop.yml` compila automáticamente artefactos para Linux y Windows.
