"""Backup placeholder view (Respaldo) and Help view for KuroDex."""

from __future__ import annotations

from ui_desktop.qt_compat import Qt
from ui_desktop.qt_compat import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.i18n import tr
from ui_desktop.app_state import AppController


class BackupView(QWidget):
    """Clean empty placeholder module named 'Respaldo' reserved for future backup/sync tools."""

    def __init__(self, controller: AppController | None = None, parent=None) -> None:
        super().__init__(parent)
        self._ctrl = controller

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        panel = QFrame()
        panel.setProperty("surface", "panel")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(10)

        self._title = QLabel(tr("backup_title"))
        self._title.setProperty("role", "pageTitle")
        lay.addWidget(self._title)

        lay.addStretch()

        self._hint = QLabel(tr("backup_hint"))
        self._hint.setAlignment(Qt.AlignCenter)
        self._hint.setWordWrap(True)
        self._hint.setProperty("role", "muted")
        lay.addWidget(self._hint)

        lay.addStretch()
        outer.addWidget(panel)
        if self._ctrl is not None:
            self._ctrl.language_changed.connect(self.retranslate_ui)

    def retranslate_ui(self, _lang: str = "") -> None:
        self._title.setText(tr("backup_title"))
        self._hint.setText(tr("backup_hint"))


# Backwards-compatible alias
SettingsView = BackupView


class HelpView(QWidget):
    """Quick reference guide for KuroDex historical mechanics and keyboard shortcuts."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)

        # Shortcuts Card
        c1 = QFrame()
        c1.setProperty("surface", "panel")
        c1_lay = QVBoxLayout(c1)
        c1_lay.setContentsMargins(18, 16, 18, 16)
        c1_lay.setSpacing(8)
        t1 = QLabel("KuroDex — Atajos de Teclado")
        t1.setProperty("role", "pageTitle")
        c1_lay.addWidget(t1)

        shortcuts = [
            ("Ctrl + F", "Enfocar el buscador instantáneo (nombre, tipo, habilidad o #número)"),
            ("S", "Alternar entre sprite Normal y Variocolor (Shiny) en la ficha técnica"),
            ("C", "Marcar o desmarcar la especie activa como Capturada en tu partida"),
            ("Ctrl + 1 .. 5", "Cambiar entre Pokédex, Comparador, Equipos, Enciclopedia y Progreso"),
            ("Flechas ↑ ↓ ← →", "Navegar por la cuadrícula de especies sin usar el ratón"),
        ]
        for key, desc in shortcuts:
            row = QHBoxLayout()
            k_lbl = QLabel(key)
            k_lbl.setProperty("role", "totalBadge")
            k_lbl.setFixedWidth(135)
            k_lbl.setAlignment(Qt.AlignCenter)
            d_lbl = QLabel(desc)
            d_lbl.setWordWrap(True)
            row.addWidget(k_lbl)
            row.addWidget(d_lbl, stretch=1)
            c1_lay.addLayout(row)
        lay.addWidget(c1)

        # Historical Rules Guide
        c2 = QFrame()
        c2.setProperty("surface", "panel")
        c2_lay = QVBoxLayout(c2)
        c2_lay.setContentsMargins(18, 16, 18, 16)
        c2_lay.setSpacing(8)
        t2 = QLabel("Reglas Históricas por Generación")
        t2.setProperty("role", "pageTitle")
        c2_lay.addWidget(t2)

        rules = [
            ("Generación I — Kanto",
             "15 tipos (sin Acero, Siniestro ni Hada). Fantasma no afecta a Psíquico (0x), Bicho y Veneno son mutuamente supereficaces (2x), Hielo es neutro contra Fuego, sin habilidades y ataque Físico/Especial determinado por el tipo."),
            ("Generación II–III — Johto y Hoenn",
             "Se incorporan Acero y Siniestro (Acero resiste Fantasma y Siniestro). En Gen III nacen las habilidades (sin habilidades ocultas). La división Físico/Especial sigue dependiendo del tipo elemental."),
            ("Generación IV–V — Sinnoh y Teselia",
             "A partir de Gen IV cada movimiento tiene categoría propia (Físico/Especial/Estado). En Gen V aparecen las Habilidades Ocultas. Especies como Clefairy siguen siendo tipo Normal."),
            ("Generación VI–IX — Kalos, Alola, Galar y Paldea",
             "Se añade el tipo Hada, Acero deja de resistir Fantasma y Siniestro, se aplican ajustes históricos de estadísticas y habilidades (ej. Gengar pierde Levitación en Gen VII), formas regionales y Megaevoluciones según generación."),
        ]
        for heading, text in rules:
            h_lbl = QLabel(heading)
            h_lbl.setProperty("role", "sectionTitle")
            p_lbl = QLabel(text)
            p_lbl.setWordWrap(True)
            p_lbl.setProperty("role", "muted")
            c2_lay.addWidget(h_lbl)
            c2_lay.addWidget(p_lbl)
        lay.addWidget(c2)
        lay.addStretch()

        scroll.setWidget(body)
        outer.addWidget(scroll)
