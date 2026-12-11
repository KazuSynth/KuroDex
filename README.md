<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="KuroDex: Pokédex histórica 100% offline (Gen I–IX) y analizador de equipos para Android, Windows y Linux">
</p>

<p align="center">
  <a href="https://github.com/KazuSynth/KuroDex/actions/workflows/release-desktop.yml"><img src="https://github.com/KazuSynth/KuroDex/actions/workflows/release-desktop.yml/badge.svg" alt="Estado del build de escritorio"></a>
  <a href="https://github.com/KazuSynth/KuroDex/releases"><img src="https://img.shields.io/github/v/release/KazuSynth/KuroDex?display_name=tag&color=DC2626" alt="Último release en GitHub"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/Licencia-MIT-262B34.svg" alt="Licencia MIT"></a>
</p>

Pokédex histórica **100% offline** (**Gen I–IX**, 1,025 especies y 6,542 sprites WebP) y analizador de equipos Pokémon para **Android**, **Windows** y **Linux**.

<p align="center">
  <img src="./assets/readme/screenshot-desktop.png" width="100%" alt="Captura real de KuroDex en modo Generación V mostrando catálogo de especies, sprites pixel art, cadena evolutiva, estadísticas base, debilidades y habilidades">
</p>

## Por qué KuroDex

La mayoría de wikis y Pokédex muestran solo los datos modernos o requieren internet constante. **KuroDex cambia las reglas según el juego que estés jugando** (20 entregas principales, de *Rojo/Azul* a *Escarlata/Púrpura*, más una enciclopedia global) usando una base SQLite local:

- **Fidelidad histórica por generación:** Tipos (ej. Clefairy *Normal* en Gen V vs. *Hada* en Gen VI), habilidades (ej. Gengar con *Levitación* hasta Gen VI), estadísticas base, movimientos, tabla de tipos, división Físico/Especial pre-Gen IV y sprites fieles a cada era.
- **Equipos y análisis:** Arma equipos de 6 Pokémon, revisa debilidades/resistencias considerando habilidades, cobertura ofensiva, sugerencias e importa o exporta en formato [Pokémon Showdown](https://pokemonshowdown.com/).
- **Comparador, Living Dex y Enciclopedia:** Compara dos Pokémon lado a lado, registra capturas por juego de forma independiente y busca movimientos, habilidades o naturalezas al instante.

> **Qué no es:** KuroDex no es un emulador ni un simulador de combates online; está diseñado como compañero offline para tus partidas y armado de equipos.

## Descargar y probar (sin compilar)

Descarga el paquete más reciente desde [Releases](https://github.com/KazuSynth/KuroDex/releases):

- **Android (8.0+):** Instala el archivo `.apk`.
- **Windows (portable — 64 y 32 bits):** Descomprime `KuroDex-Windows-x64.zip` (64 bits) o `KuroDex-Windows-x86.zip` (32 bits) y abre `KuroDex\KuroDex.exe`.
- **Linux (`x86_64` AppImage):** Descarga `KuroDex-Linux-x86_64.AppImage`, dale permiso de ejecución (`chmod +x KuroDex-Linux-x86_64.AppImage`) y ábrelo directamente.

Todas las versiones incluyen la base de datos y los sprites; no requieren conexión a internet tras descargarse.

## Compilar y probar desde el código

### 1. Preparar datos y sprites (una sola vez)

Requiere **Python 3.10+** y **Git**:

```bash
git clone https://github.com/KazuSynth/KuroDex.git
cd KuroDex
pip install pillow

# Crear la base de datos histórica local (data/pokedex.db)
python -m etl.build_database

# Descargar sprites: rápido para probar (solo Gen V) o completo (Gen I–IX + shiny)
python -m etl.sync_sprites --gen 5
# python -m etl.sync_sprites --full-offline
```

### 2. Escritorio — Windows (64/32 bits) y Linux (`.AppImage`)

```bash
# En 64 bits (Linux o Windows x64 — PySide6):
pip install -r requirements.txt
# En Windows 32 bits (PyQt5):
# pip install -r requirements-win32.txt

# Ejecutar directo para probar
python kurodex.py
```

Para generar ejecutables portables:

- **Windows:** `.\packaging\build_windows.ps1` → genera `dist\KuroDex-Windows-x64.zip` (o `x86` en Python 32 bits).
- **Linux:** `./packaging/build_appimage.sh` → genera `dist/KuroDex-Linux-x86_64.AppImage`.
- **Sin compilar en tu equipo:** usa **Actions → Build KuroDex Desktop (Windows & Linux) → Run workflow** (`windows-x64`, `windows-x86` o `linux`).

### 3. Android (Kotlin + Jetpack Compose)

Requiere **Android Studio** (o **JDK 17** + **Android SDK**):

```bash
# Copiar base de datos, sprites e íconos al proyecto Android
python android/prepare_assets.py
```

Abre `android/` en **Android Studio** y pulsa **Run**, o usa Gradle desde terminal *(en Windows usa `gradlew.bat`)*:

```bash
cd android
./gradlew installDebug       # Compila e instala en teléfono o emulador conectado
./gradlew assembleDebug      # Solo genera el APK de prueba
./gradlew testDebugUnitTest  # Ejecuta las pruebas unitarias de dominio
```

## Estructura del repositorio

```text
KuroDex/
├── android/     # App Android (Kotlin + Jetpack Compose) y prepare_assets.py
├── core/        # Lógica compartida en Python (Pokédex, tipos, equipos y Showdown)
├── ui_desktop/  # Interfaz de escritorio en PySide6 (Windows y Linux)
├── etl/         # Scripts para construir pokedex.db y descargar sprites desde PokéAPI
├── packaging/   # Empaquetado PyInstaller (.exe / .zip) y copia limpia de datos
└── tests/       # Pruebas unitarias y de interfaz (pytest)
```

## Estado y licencia

- **Estado:** En desarrollo activo (**v1.1.x**). Binarios disponibles para **Android 8.0+**, **Windows (x64 y x86 / 32 bits)** y **Linux (`x86_64` AppImage)**.
- **Datos:** Construido con datos y sprites de [PokéAPI](https://pokeapi.co/). Proyecto independiente sin afiliación con Nintendo, Game Freak ni The Pokémon Company.
- **Licencia:** Código fuente bajo [MIT](./LICENSE) *(el binario portable de Windows 32 bits empaqueta PyQt5 bajo GPLv3)*.
- **Créditos / IA:** Lo normal es decir *"me apoyé en la IA para hacer esto"*; siendo honestos, **Antigravity** hizo casi todo el trabajo pesado con mi dirección, ideas y apoyo moral.
