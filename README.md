<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="KuroDex: Pokédex histórica 100% offline (Gen I–IX) y analizador de equipos para Android, Windows y Linux">
</p>

<p align="center">
  <a href="https://github.com/KazuSynth/KuroDex/actions/workflows/release-desktop.yml"><img src="https://github.com/KazuSynth/KuroDex/actions/workflows/release-desktop.yml/badge.svg" alt="Estado del build multiplataforma"></a>
  <a href="https://github.com/KazuSynth/KuroDex/releases"><img src="https://img.shields.io/github/v/release/KazuSynth/KuroDex?display_name=tag&color=DC2626" alt="Último release en GitHub"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/Licencia-MIT-262B34.svg" alt="Licencia MIT"></a>
</p>

Pokédex histórica **offline-first** (**Gen I–IX**, 1,025 especies, 1,296 formas y sprites WebP locales) y analizador de equipos Pokémon para **Android**, **Windows** y **Linux**, disponible en **Español**, **Português (Brasil)** y **English**.

<p align="center">
  <img src="./assets/readme/screenshot-desktop.png" width="100%" alt="Captura real de KuroDex en modo Generación V mostrando catálogo de especies, sprites pixel art, cadena evolutiva, estadísticas base, debilidades y habilidades">
</p>

## Por qué KuroDex

La mayoría de wikis y Pokédex muestran solo los datos modernos o requieren internet constante. **KuroDex cambia las reglas según la generación que estés jugando** (Gen I a Gen IX, de *Kanto* a *Paldea*, más una enciclopedia global) usando una base SQLite local:

- **Fidelidad histórica por generación:** Tipos (ej. Clefairy *Normal* en Gen V vs. *Hada* en Gen VI), habilidades (ej. Gengar con *Levitación* hasta Gen VI), estadísticas base, movimientos, tabla de tipos, división Físico/Especial pre-Gen IV y sprites fieles a cada era.
- **Formas regionales, Megaevoluciones y Gigamax:** Selector de formas por especie (*Alola, Galar, Hisui, Paldea, Mega, Gigamax* y formas alternas) con modo **Shiny**, cadenas evolutivas adaptadas a cada forma y apoyo online temporal opcional (en caché invisible de sesión, sin dejar archivos en disco).
- **Multiidioma completo (ES / PT-BR / EN):** Detecta automáticamente el idioma del dispositivo y permite cambiarlo al vuelo, incluyendo los **920 movimientos**, **315 habilidades**, categorías, descripciones, condiciones de evolución y métodos de encuentro.
- **Equipos, comparador, perfiles de captura y vista estilo DS:** Arma equipos de 6 Pokémon revisando debilidades/resistencias con habilidades e importación/exportación en formato [Pokémon Showdown](https://pokemonshowdown.com/), compara dos Pokémon lado a lado, gestiona múltiples perfiles de captura personalizables (ideal para hackroms o varias partidas) con selector tipo lista DS y consulta la enciclopedia al instante.
- **Optimizado para dispositivos de gama baja:** Carga progresiva del catálogo, decodificación asíncrona de sprites WebP fuera del hilo principal, caché controlada en RAM y diseño compacto automático para *tiling window managers* en escritorio.

> **Qué no es:** KuroDex no es un emulador ni un simulador de combates online; está diseñado como compañero offline para tus partidas y armado de equipos.

## Descargar y probar (sin compilar)

Descarga el paquete más reciente desde [Releases](https://github.com/KazuSynth/KuroDex/releases):

- **Android (8.0+):** Instala `KuroDex-Android.apk`.
- **Windows (portable — 64 y 32 bits):** Descomprime `KuroDex-Windows-x64.zip` (64 bits) o `KuroDex-Windows-x86.zip` (32 bits) y abre `KuroDex\KuroDex.exe`.
- **Linux (`.AppImage` `x86_64`):** Dale permisos de ejecución (`chmod +x KuroDex-Linux-x86_64.AppImage`) y ejecútalo (`./KuroDex-Linux-x86_64.AppImage`). Al actualizar a una nueva versión, migra automáticamente la base de datos conservando tus equipos y perfiles de captura.

Todas las versiones incluyen la base de datos y los sprites; funcionan completamente offline tras descargarse.

## Compilar y probar desde el código

### 1. Preparar datos y sprites (una sola vez)

Requiere **Python 3.10+** y **Git**:

```bash
git clone https://github.com/KazuSynth/KuroDex.git
cd KuroDex
pip install pillow

# Crear la base de datos histórica local (data/pokedex.db) con traducciones ES / PT-BR / EN
python -m etl.build_database

# Descargar sprites: rápido para probar (solo Gen V) o completo (Gen I–IX + shiny)
python -m etl.sync_sprites --gen 5
# python -m etl.sync_sprites --full-offline
```

### 2. Escritorio — Windows (64/32 bits) y Linux

```bash
# En 64 bits (Linux o Windows x64 — PySide6):
pip install -r requirements.txt
# En Windows 32 bits (PyQt5):
# pip install -r requirements-win32.txt

# Ejecutar directo para probar
python kurodex.py
```

Para generar ejecutables portables o compilar todo en la nube:

- **Windows:** `.\packaging\build_windows.ps1` → genera `dist\KuroDex-Windows-x64.zip` (o `x86` en Python 32 bits).
- **Linux:** `./packaging/build_appimage.sh` (`.AppImage` autocontenido) o `./packaging/build_linux.sh` (carpeta portable).
- **Compilar todo en GitHub Actions (sin compilar en tu equipo):** usa **Actions → Build KuroDex (Linux AppImage, Windows & Android) → Run workflow** con `all` (por defecto) para generar a la vez el `.AppImage`, Windows `x64`/`x86` y el `.apk` de Android, o selecciona solo una plataforma (`linux-appimage`, `windows-x64`, `windows-x86` o `android`). Al subir un tag `v*`, los 4 binarios se publican automáticamente en Releases.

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
├── .github/     # Workflow CI/CD unificado (Linux .AppImage, Windows x64/x86 y Android .apk)
├── android/     # App Android nativa (Kotlin + Jetpack Compose + Material 3) y prepare_assets.py
├── core/        # Lógica compartida en Python (Pokédex, i18n ES/PT-BR/EN, tipos, equipos y Showdown)
├── ui_desktop/  # Interfaz de escritorio en PySide6 / PyQt5 (Windows y Linux)
├── etl/         # Construcción de pokedex.db, paquete i18n_pack.json.gz y descarga de sprites
├── packaging/   # Empaquetado PyInstaller (.AppImage / .exe / .zip) y copia limpia de datos
└── tests/       # Pruebas unitarias y de interfaz (pytest)
```

## Estado y licencia

- **Estado:** En desarrollo activo (**v1.2.0**). Binarios disponibles para **Android 8.0+ (`.apk`)**, **Windows (x64 y x86 / 32 bits)** y **Linux (`.AppImage` `x86_64`)**.
- **Datos:** Construido con datos y sprites de [PokéAPI](https://pokeapi.co/). Proyecto independiente sin afiliación con Nintendo, Game Freak ni The Pokémon Company.
- **Licencia:** Código fuente bajo [MIT](./LICENSE) *(el binario portable de Windows 32 bits empaqueta PyQt5 bajo GPLv3)*.
- **Créditos / IA:** Lo normal es decir *"me apoyé en la IA para hacer esto"*; siendo honestos, **Antigravity** hizo casi todo el trabajo pesado con mi dirección, ideas y apoyo moral.
