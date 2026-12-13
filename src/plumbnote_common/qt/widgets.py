"""Small shared components: empty state, inline banner, spinner.

They carry no colours of their own: the stylesheet styles them through the shared
properties, and icons are re-tinted with ``set_icon_color`` when the theme changes.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QTransform
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..design import MOTION
from . import icon_pixmap

__all__ = ["EmptyState", "Banner", "Spinner"]


def _restyle(w: QWidget) -> None:
    w.style().unpolish(w)
    w.style().polish(w)


class EmptyState(QWidget):
    """Centred icon, title, one line of help and an optional action. Used for empty and error pages."""

    action_clicked = Signal()

    def __init__(self, icon_name: str, title: str, body: str = "", action_text: Optional[str] = None,
                 icon_color: str = "#8d919b", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._icon_name = icon_name
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 32, 24, 32)
        lay.setSpacing(6)
        lay.addStretch(1)
        self.icon_label = QLabel(self)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.icon_label)
        lay.addSpacing(6)
        self.title_label = QLabel(title, self)
        self.title_label.setProperty("role", "emptyTitle")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.title_label)
        self.body_label = QLabel(body, self)
        self.body_label.setProperty("role", "emptyBody")
        self.body_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.body_label.setWordWrap(True)
        self.body_label.setVisible(bool(body))
        lay.addWidget(self.body_label)
        self.action = QPushButton(action_text or "", self)
        self.action.setVisible(bool(action_text))
        self.action.clicked.connect(self.action_clicked)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(self.action)
        row.addStretch(1)
        lay.addSpacing(8)
        lay.addLayout(row)
        lay.addStretch(2)
        self.set_icon_color(icon_color)

    def set_icon_color(self, color: str) -> None:
        self.icon_label.setPixmap(icon_pixmap(self._icon_name, color, 28, 1.5))

    def set_text(self, title: str, body: str = "", icon_name: Optional[str] = None) -> None:
        self.title_label.setText(title)
        self.body_label.setText(body)
        self.body_label.setVisible(bool(body))
        if icon_name:
            self._icon_name = icon_name


class Banner(QFrame):
    """One-line inline message (info, success, warning, danger) with an optional action button."""

    action_clicked = Signal()

    def __init__(self, tone: str = "info", text: str = "", action_text: Optional[str] = None,
                 parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setProperty("banner", True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 8, 8, 8)
        lay.setSpacing(10)
        self.label = QLabel(text, self)
        self.label.setWordWrap(True)
        self.label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lay.addWidget(self.label, 1)
        self.action = QPushButton(action_text or "", self)
        self.action.setProperty("size", "sm")
        self.action.setVisible(bool(action_text))
        self.action.clicked.connect(self.action_clicked)
        lay.addWidget(self.action, 0, Qt.AlignmentFlag.AlignVCenter)
        self.set_tone(tone)

    def set_tone(self, tone: str) -> None:
        self.setProperty("tone", tone)
        _restyle(self)

    def show_message(self, tone: str, text: str, action_text: Optional[str] = None) -> None:
        self.set_tone(tone)
        self.label.setText(text)
        self.action.setText(action_text or "")
        self.action.setVisible(bool(action_text))
        self.show()


class Spinner(QLabel):
    """A small rotating loader; hidden while stopped, so it can sit in a header permanently."""

    def __init__(self, color: str = "#8d919b", size: int = 14, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._size = size
        self._angle = 0
        self._timer = QTimer(self)
        self._timer.setInterval(MOTION["spinner_frame"] * 3)
        self._timer.timeout.connect(self._tick)
        self.setFixedSize(size, size)
        self.setAccessibleName("Loading")
        self.set_icon_color(color)
        self.hide()

    def set_icon_color(self, color: str) -> None:
        self._base = icon_pixmap("loader-circle", color, self._size, 2.0)
        self._paint()

    def start(self) -> None:
        self.show()
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()
        self.hide()

    def is_spinning(self) -> bool:
        return self._timer.isActive()

    def _tick(self) -> None:
        self._angle = (self._angle + 30) % 360
        self._paint()

    def _paint(self) -> None:
        pm = self._base.transformed(QTransform().rotate(self._angle), Qt.TransformationMode.SmoothTransformation)
        pm.setDevicePixelRatio(self._base.devicePixelRatio())
        # rotation grows the bounding box; crop back to the centre
        dpr = pm.devicePixelRatio()
        side = round(self._size * dpr)
        x = (pm.width() - side) // 2
        y = (pm.height() - side) // 2
        cropped = pm.copy(x, y, side, side)
        cropped.setDevicePixelRatio(dpr)
        self.setPixmap(cropped)
