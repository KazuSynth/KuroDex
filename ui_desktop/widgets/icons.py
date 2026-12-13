"""Crisp cross-platform vector SVG icons for KuroDex (Windows & Linux HiDPI)."""

from __future__ import annotations

from ui_desktop.qt_compat import QByteArray, Qt
from ui_desktop.qt_compat import QIcon, QPainter, QPixmap
from ui_desktop.qt_compat import QSvgRenderer

_SVG_PATHS: dict[str, str] = {
    "pokedex": """
        <rect x="4" y="3" width="16" height="18" rx="2.5" stroke="{color}" stroke-width="1.8" fill="none"/>
        <circle cx="9.5" cy="8.5" r="2" fill="{color}"/>
        <line x1="14" y1="8.5" x2="17" y2="8.5" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>
        <rect x="7.5" y="13" width="9" height="5" rx="1" stroke="{color}" stroke-width="1.6" fill="none"/>
    """,
    "compare": """
        <path d="M4 8h13m0 0-3.5-3.5M17 8l-3.5 3.5" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
        <path d="M20 16H7m0 0 3.5-3.5M7 16l3.5 3.5" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
    """,
    "team": """
        <circle cx="9" cy="8" r="3" stroke="{color}" stroke-width="1.8" fill="none"/>
        <path d="M3.5 18.5c0-2.8 2.5-4.5 5.5-4.5s5.5 1.7 5.5 4.5" stroke="{color}" stroke-width="1.8" stroke-linecap="round" fill="none"/>
        <circle cx="16.5" cy="9.5" r="2.3" stroke="{color}" stroke-width="1.7" fill="none"/>
        <path d="M15 14.5c2.4.2 4.5 1.6 4.5 4" stroke="{color}" stroke-width="1.7" stroke-linecap="round" fill="none"/>
    """,
    "encyclopedia": """
        <path d="M5 4.5A2.5 2.5 0 0 1 7.5 2H19v18H7.5A2.5 2.5 0 0 0 5 22V4.5Z" stroke="{color}" stroke-width="1.8" stroke-linejoin="round" fill="none"/>
        <line x1="9" y1="7" x2="15.5" y2="7" stroke="{color}" stroke-width="1.7" stroke-linecap="round"/>
        <line x1="9" y1="11" x2="15.5" y2="11" stroke="{color}" stroke-width="1.7" stroke-linecap="round"/>
    """,
    "tracker": """
        <polyline points="4 17 9 11.5 13 14.5 20 7" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
        <polyline points="15 7 20 7 20 12" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
    """,
    "settings": """
        <circle cx="12" cy="12" r="3" stroke="{color}" stroke-width="1.8" fill="none"/>
        <path d="M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1-1.5 1.7 1.7 0 0 0-1.9.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.9 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1 1.7 1.7 0 0 0-.3-1.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.9.3h.1a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.9-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.9v.1a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z" stroke="{color}" stroke-width="1.5" fill="none"/>
    """,
    "backup": """
        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
        <polyline points="7 10 12 15 17 10" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
        <line x1="12" y1="15" x2="12" y2="3" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>
    """,
    "help": """
        <circle cx="12" cy="12" r="9" stroke="{color}" stroke-width="1.8" fill="none"/>
        <path d="M9.5 9.3a2.6 2.6 0 0 1 5 .9c0 1.8-2.5 2.1-2.5 3.8" stroke="{color}" stroke-width="1.8" stroke-linecap="round" fill="none"/>
        <circle cx="12" cy="17.2" r="1" fill="{color}"/>
    """,
    "sync": """
        <path d="M20 11a8 8 0 0 0-14.5-4.5L4 8m0-4v4h4" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
        <path d="M4 13a8 8 0 0 0 14.5 4.5L20 16m0 4v-4h-4" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
    """,
    "search": """
        <circle cx="11" cy="11" r="6.5" stroke="{color}" stroke-width="1.9" fill="none"/>
        <line x1="16" y1="16" x2="20.5" y2="20.5" stroke="{color}" stroke-width="1.9" stroke-linecap="round"/>
    """,
    "check": """
        <circle cx="12" cy="12" r="9" stroke="{color}" stroke-width="1.8" fill="none"/>
        <polyline points="8.5 12.2 11 14.8 15.8 9.6" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
    """,
    "globe": """
        <circle cx="12" cy="12" r="9" stroke="{color}" stroke-width="1.8" fill="none"/>
        <ellipse cx="12" cy="12" rx="4" ry="9" stroke="{color}" stroke-width="1.6" fill="none"/>
        <line x1="3.5" y1="9" x2="20.5" y2="9" stroke="{color}" stroke-width="1.5"/>
        <line x1="3.5" y1="15" x2="20.5" y2="15" stroke="{color}" stroke-width="1.5"/>
    """,
}


def make_svg_icon(name: str, color: str = "#f3f4f6", size: int = 22) -> QIcon:
    """Render an inline SVG icon into a crisp QIcon."""
    body = _SVG_PATHS.get(name, _SVG_PATHS["pokedex"]).format(color=color)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{body}</svg>'
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)
