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

    def __init__(self, controller: AppController | None = None, parent=None) -> None:
        super().__init__(parent)
        self._ctrl = controller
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
        self._t1 = QLabel(tr("help_shortcuts_title"))
        self._t1.setProperty("role", "pageTitle")
        c1_lay.addWidget(self._t1)

        self._sc_labels: list[tuple[QLabel, QLabel, str, str]] = []
        shortcuts = [
            ("Ctrl + F", "", "help_sc_1"),
            ("S", "", "help_sc_2"),
            ("C", "", "help_sc_3"),
            ("Ctrl + 1 .. 5", "", "help_sc_4"),
            ("", "help_sc_arrows", "help_sc_5"),
        ]
        for key_fixed, key_tr, desc_tr in shortcuts:
            row = QHBoxLayout()
            k_lbl = QLabel(tr(key_tr) if key_tr else key_fixed)
            k_lbl.setProperty("role", "totalBadge")
            k_lbl.setFixedWidth(135)
            k_lbl.setAlignment(Qt.AlignCenter)
            d_lbl = QLabel(tr(desc_tr))
            d_lbl.setWordWrap(True)
            row.addWidget(k_lbl)
            row.addWidget(d_lbl, stretch=1)
            c1_lay.addLayout(row)
            self._sc_labels.append((k_lbl, d_lbl, key_tr, desc_tr))
        lay.addWidget(c1)

        # Historical Rules Guide
        c2 = QFrame()
        c2.setProperty("surface", "panel")
        c2_lay = QVBoxLayout(c2)
        c2_lay.setContentsMargins(18, 16, 18, 16)
        c2_lay.setSpacing(8)
        self._t2 = QLabel(tr("help_rules_title"))
        self._t2.setProperty("role", "pageTitle")
        c2_lay.addWidget(self._t2)

        self._rule_labels: list[tuple[QLabel, QLabel, str, str]] = []
        for idx in range(1, 5):
            hk = f"help_r{idx}_h"
            tk = f"help_r{idx}_t"
            h_lbl = QLabel(tr(hk))
            h_lbl.setProperty("role", "sectionTitle")
            p_lbl = QLabel(tr(tk))
            p_lbl.setWordWrap(True)
            p_lbl.setProperty("role", "muted")
            c2_lay.addWidget(h_lbl)
            c2_lay.addWidget(p_lbl)
            self._rule_labels.append((h_lbl, p_lbl, hk, tk))
        lay.addWidget(c2)
        lay.addStretch()

        scroll.setWidget(body)
        outer.addWidget(scroll)
        if self._ctrl is not None:
            self._ctrl.language_changed.connect(self.retranslate_ui)

    def retranslate_ui(self, _lang: str = "") -> None:
        self._t1.setText(tr("help_shortcuts_title"))
        self._t2.setText(tr("help_rules_title"))
        for k_lbl, d_lbl, key_tr, desc_tr in self._sc_labels:
            if key_tr:
                k_lbl.setText(tr(key_tr))
            d_lbl.setText(tr(desc_tr))
        for h_lbl, p_lbl, hk, tk in self._rule_labels:
            h_lbl.setText(tr(hk))
            p_lbl.setText(tr(tk))
