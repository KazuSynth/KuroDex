---
name: kurodex-team
description: >-
  Orquestación del equipo de agentes especializados de KuroDex con asignación de
  modelos optimizada para Google AI Pro (Carbon, Neon, Helium, Hydrogen y
  Orchestrator). Activar al delegar features multiplataforma, auditorías de
  paridad Python/Kotlin, QA o releases.
---

# Equipo de Agentes de KuroDex (Google AI Pro)

Esta skill define cómo coordinar el equipo de 6 especialistas de **KuroDex** maximizando calidad técnica y cuidando las cuotas de **Google AI Pro** (ventanas deslizantes de 5 horas y semanales).

## 1. Matriz de Modelos para Google AI Pro

| Nivel de tarea | Modelo en Antigravity | Cuándo usarlo |
| :--- | :--- | :--- |
| **Arquitectura y migraciones críticas** | `Gemini Carbon (Medium)` / `Gemini Carbon (High)` | Cambios de `etl/schema.sql`, rediseños cross-platform, auditorías profundas de paridad o bugs muy complejos. Usar con moderación para conservar cuota. |
| **Coordinación diaria** | `Orchestrator (Neon)` o `Gemini Neon (Medium)` | Sesión principal: planifica con precisión y ejecuta/delega sin gastar cuota de Carbon en pasos rutinarios. |
| **Implementación principal** | `Gemini Neon (Medium)` / `Gemini Neon (High)` | Código de producción en `core/`, `ui_desktop/` (PySide6/PyQt5) y `android/` (Kotlin + Jetpack Compose). |
| **Subagentes paralelos, QA y exploración** | `Gemini Helium (High)` / `Gemini Helium (Medium)` | Suites de pruebas (`pytest`, Gradle unit tests), búsquedas en el repo, validación de i18n, auditorías repetitivas y workers en paralelo. |
| **Ediciones rutinarias y CI/Packaging** | `Gemini Hydrogen (Medium)` / `Gemini Helium (Medium)` | Scripts de `packaging/`, workflows de `.github/`, ajustes menores de QSS/strings y documentación. |

## 2. Especialistas y Contratos de Propiedad

Para evitar escrituras solapadas cuando trabajen en paralelo, cada agente tiene un alcance estricto:

### `kurodex-architect` (Solo lectura)
- **Modelo:** `Gemini Carbon (Medium)` (o `Gemini Neon (High)` para revisiones rápidas).
- **Alcance:** Todo el repositorio (sin escritura).
- **Responsabilidades:**
  - Diseñar especificaciones de features que cruzan `etl/`, `core/`, `ui_desktop/` y `android/`.
  - Definir cambios en `etl/schema.sql` y contratos de datos.
  - Auditar diffs y verificar paridad exacta entre Python y Kotlin antes de hacer merge.

### `kurodex-core-etl` (Escritura)
- **Modelo:** `Gemini Neon (Medium)` (subir a `High` en lógica compleja de generaciones o Showdown).
- **Alcance:** `core/`, `etl/`, `android/prepare_assets.py`.
- **Responsabilidades:**
  - Reglas históricas Gen I–IX (`type_engine.py`, `team_analyzer.py`, `recommender.py`, `showdown.py`, `repository.py`, `models.py`).
  - Traducciones ES/PT-BR/EN (`core/i18n.py`, `etl/i18n_pack.json.gz`).
  - Pipeline SQLite (`etl/build_database.py`, `etl/schema.sql`) y sprites (`etl/sync_sprites.py`).

### `kurodex-desktop` (Escritura)
- **Modelo:** `Gemini Neon (Medium)` (o `Gemini Hydrogen (Medium)` para retoques visuales).
- **Alcance:** `ui_desktop/`, `kurodex.py`.
- **Responsabilidades:**
  - Vistas y widgets en PySide6/PyQt5 respetando `ui_desktop/qt_compat.py` (obligatorio para Windows 32 bits).
  - Estilos `ui_desktop/styles/carbon_crimson.qss`, lista estilo DS, rendimiento en gama baja y tiling window managers.

### `kurodex-android` (Escritura)
- **Modelo:** `Gemini Neon (High)` para UI Compose compleja o paridad de dominio; `Gemini Neon (Medium)` para mantenimiento diario.
- **Alcance:** `android/app/src/main/`, `android/app/build.gradle.kts`, `android/gradle/`.
- **Responsabilidades:**
  - Paridad de `domain/` y `data/` con `core/`.
  - Pantallas Jetpack Compose + Material 3 (`PokedexScreen`, `TeamBuilderScreen`, `CompareScreen`, `TrackerScreen`, `MoreScreens`), `KuroDexViewModel`, `SpriteLoader` asíncrono y `KuroStrings.kt`.

### `kurodex-qa` (Escritura en tests)
- **Modelo:** `Gemini Helium (High)`.
- **Alcance:** `tests/`, `android/app/src/test/`.
- **Responsabilidades:**
  - Ejecutar y ampliar `tests/test_core.py`, `tests/test_ui_desktop.py` y `android/app/src/test/kotlin/com/kurodex/app/domain/DomainEngineTest.kt`.
  - Escribir pruebas de paridad (mismos inputs → mismos outputs entre Python y Kotlin).
  - Reportar evidencia real de ejecución (`pytest` y `./gradlew testDebugUnitTest`).

### `kurodex-release` (Escritura en packaging/CI/docs)
- **Modelo:** `Gemini Helium (Medium)` o `Gemini Hydrogen (Medium)`.
- **Alcance:** `packaging/`, `.github/`, `pyproject.toml`, `requirements*.txt`, `README.md`.
- **Responsabilidades:**
  - Builds portables Linux (`.tar.gz`, AppImage), Windows (`x64`/`x86` `.zip`) y Android (`.apk`).
  - Mantener `.github/workflows/release-desktop.yml` y `packaging/kurodex.spec`.

## 3. Flujo Recomendado para una Feature Multiplataforma

1. **Planificación (`kurodex-architect` en `Gemini Carbon (Medium)`):**
   Produce el contrato de datos/reglas y la lista exacta de archivos por plataforma.
2. **Implementación en paralelo (sin solapar archivos):**
   - `kurodex-core-etl` (`Gemini Neon (Medium)`) actualiza `core/` / `etl/`.
   - `kurodex-desktop` (`Gemini Neon (Medium)`) actualiza `ui_desktop/`.
   - `kurodex-android` (`Gemini Neon (High)` o `Medium`) actualiza `android/app/src/main/`.
   *(Si `ui_desktop` y `android` dependen de un cambio de esquema en `core`/`etl`, ejecutar `kurodex-core-etl` primero y luego Desktop + Android en paralelo).*
3. **Verificación (`kurodex-qa` en `Gemini Helium (High)`):**
   Añade/actualiza tests y ejecuta `pytest` + `./gradlew testDebugUnitTest`.
4. **Release / CI (`kurodex-release` en `Gemini Helium (Medium)`):**
   Solo si cambian dependencias, assets empaquetados o workflows.

## 4. Merge Gates (Criterios de Aceptación)

- [ ] Paridad verificada entre `core/` (Python) y `android/.../domain/` (Kotlin).
- [ ] Cero imports directos de PySide6 fuera de `ui_desktop/qt_compat.py`.
- [ ] Textos completos en ES, PT-BR y EN.
- [ ] `pytest` pasa sin errores.
- [ ] `cd android && ./gradlew testDebugUnitTest` pasa sin errores.
