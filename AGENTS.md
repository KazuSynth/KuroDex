# KuroDex — Guía de Proyecto y Equipo de Agentes

KuroDex es una Pokédex histórica **offline-first (Gen I–IX)** y analizador de equipos para **Android (Kotlin + Jetpack Compose)**, **Windows (x64/x86)** y **Linux (x86_64)**, con soporte multiidioma completo (**ES / PT-BR / EN**) sobre una base SQLite compartida (`data/pokedex.db`).

## Reglas Invariantes del Proyecto

1. **Paridad Python ↔ Kotlin:** `core/` (Python) y `android/app/src/main/kotlin/com/kurodex/app/domain/` (Kotlin) implementan el mismo dominio (reglas históricas Gen I–IX, tabla de tipos, analizador/recomendador de equipos, codec Showdown, i18n). Todo cambio de reglas o esquema SQLite debe mantenerse en paridad.
2. **Compatibilidad PySide6 + PyQt5:** `ui_desktop/` debe funcionar en **PySide6** (Linux/Windows 64 bits) y **PyQt5** (Windows 32 bits) usando siempre `ui_desktop/qt_compat.py`. Nunca importar PySide6 directamente fuera de `qt_compat.py`.
3. **Offline-first y gama baja:** No depender de red para funciones base. Mantener carga progresiva, decodificación asíncrona de sprites WebP fuera del hilo principal y bajo consumo de RAM.
4. **Multiidioma (ES / PT-BR / EN):** Toda cadena visible en UI o datos nuevos debe existir en los 3 idiomas (`core/i18n.py`, `etl/i18n_pack.json.gz`, `KuroStrings.kt`).
5. **Verificación obligatoria antes de cerrar:**
   - Python/Desktop: `.venv/bin/pytest` (o `pytest`)
   - Android: `cd android && ./gradlew testDebugUnitTest`

## Equipo de Agentes (Google AI Pro)

Estrategia de modelos optimizada para la cuota de **Google AI Pro** (ventanas de 5 horas y semanales): usar **Carbon** solo para arquitectura crítica, **Neon** para implementación de código principal y **Helium / Hydrogen** para tareas rápidas, QA y CI/CD en paralelo.

| Agente | Rol | Propiedad de archivos (Scope) | Modelo recomendado (AI Pro) |
| :--- | :--- | :--- | :--- |
| **Coordinador** (sesión principal) | Planificación, división de tareas, integración y merge gates | Orquestación general | `Orchestrator (Neon)` o `Gemini Neon (Medium)` |
| `kurodex-architect` | Arquitectura, esquema SQLite, contratos y auditoría de paridad | Solo lectura en todo el repo | `Gemini Carbon (Medium)` (crítico: `High`) / `Gemini Neon (High)` |
| `kurodex-core-etl` | Dominio Python, SQLite ETL, sprites WebP, i18n | `core/`, `etl/`, `android/prepare_assets.py` | `Gemini Neon (Medium)` (complejo: `High`) |
| `kurodex-desktop` | UI escritorio PySide6/PyQt5, QSS y tiling WMs | `ui_desktop/`, `kurodex.py` | `Gemini Neon (Medium)` (ajustes menores: `Gemini Hydrogen (Medium)`) |
| `kurodex-android` | App Android Kotlin + Jetpack Compose + Material 3 | `android/app/src/main/`, `android/app/build.gradle.kts` | `Gemini Neon (High)` (UI/dominio) / `Gemini Neon (Medium)` |
| `kurodex-qa` | Tests Python/Kotlin, paridad de motores y regresión | `tests/`, `android/app/src/test/` | `Gemini Helium (High)` |
| `kurodex-release` | Empaquetado PyInstaller, AppImage, Windows x86/x64, CI/CD y docs | `packaging/`, `.github/`, `pyproject.toml`, `requirements*.txt`, `README.md` | `Gemini Helium (Medium)` / `Gemini Hydrogen (Medium)` |

> Para instrucciones detalladas de invocación, prompts de delegación y flujos multiagente, activar la skill `.agents/skills/kurodex-team/SKILL.md`.
