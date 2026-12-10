# KuroDex

Pokédex histórica y analizador de equipos Pokémon (**Gen I–IX**) para **Android**, 100% offline.

> [!NOTE]
> Actualmente **solo está disponible la versión de Android (8.0 o superior)**. La versión de PC no está disponible.

## Qué incluye

- **Pokédex por juego (Gen I–IX):** Cambia entre entregas principales (de *Rojo/Azul* a *Escarlata/Púrpura*) y consulta tipos, estadísticas, habilidades, movimientos, evoluciones y sprites fieles a cada generación.
- **Equipos y análisis:** Arma equipos de 6 Pokémon, revisa debilidades, cobertura y sugerencias, e importa o exporta en formato **Pokémon Showdown**.
- **Comparador:** Compara estadísticas y tipos de dos Pokémon lado a lado.
- **Progreso (Living Dex):** Lleva el registro de tus capturas de forma independiente en cada juego.
- **Enciclopedia:** Búsqueda rápida de movimientos, habilidades y naturalezas.

## Probar la app (sin compilar)

1. Descarga el archivo `.apk` más reciente desde [Releases](https://github.com/KazuSynth/KuroDex/releases).
2. Instálalo en tu teléfono o emulador con **Android 8.0+**.
3. No necesita conexión a internet después de instalarse.

## Compilar y probar desde el código

### Requisitos

- **Android Studio** (o **JDK 17** + **Android SDK**)
- **Python 3.10+** y **Git** (solo para generar la base de datos y los sprites offline)

### 1. Preparar datos y sprites

```bash
git clone https://github.com/KazuSynth/KuroDex.git
cd KuroDex
pip install pillow

# Crear la base de datos local (una sola vez)
python -m etl.build_database

# Descargar sprites (rápido para probar: solo Gen V)
python -m etl.sync_sprites --gen 5
# O descargar todos los sprites de Gen I–IX y shiny:
# python -m etl.sync_sprites --full-offline

# Copiar base de datos, sprites e íconos al proyecto Android
python android/prepare_assets.py
```

### 2. Ejecutar o compilar en Android

- **Con Android Studio:** Abre la carpeta `android/` y pulsa **Run**.
- **Desde terminal** *(en Windows usa `gradlew.bat` en lugar de `./gradlew`)*:

```bash
cd android
./gradlew installDebug       # Compila e instala en un teléfono/emulador conectado
./gradlew assembleDebug      # Solo genera el APK de prueba
./gradlew testDebugUnitTest  # Ejecuta las pruebas unitarias
```

## Estructura del repositorio

```text
KuroDex/
├── android/   # App Android (Kotlin + Jetpack Compose) y script de assets
├── etl/       # Scripts en Python para construir la base de datos y sprites
└── docs/      # Notas y recursos de diseño
```
