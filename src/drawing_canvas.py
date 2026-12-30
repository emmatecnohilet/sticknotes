import base64
from typing import Callable, Optional

from PySide6.QtCore import QBuffer, QIODevice, QPoint, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QWidget


class DrawingCanvas(QWidget):
    """Lienzo de dibujo a mano alzada para notas adhesivas."""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        on_draw_callback: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(parent)
        self.on_draw_callback = on_draw_callback
        self._pen_color = QColor("#222222")
        self._pen_width = 3
        self._drawing = False
        self._last_point = QPoint()
        self._has_content = False

        self._pixmap = QPixmap(600, 300)
        self._pixmap.fill(Qt.transparent)
        self.setMinimumHeight(140)
        self.setCursor(Qt.CrossCursor)

    def set_pen_color(self, color: QColor) -> None:
        self._pen_color = color

    def get_pen_color(self) -> QColor:
        return self._pen_color

    def set_pen_width(self, width: int) -> None:
        self._pen_width = max(1, width)

    def clear_canvas(self) -> None:
        self._pixmap.fill(Qt.transparent)
        self._has_content = False
        self.update()
        if self.on_draw_callback:
            self.on_draw_callback()

    def has_content(self) -> bool:
        return self._has_content

    def to_base64(self) -> str:
        """Serializa el dibujo a PNG en base64; devuelve cadena vacía si está limpio."""
        if not self._has_content:
            return ""
        buffer = QBuffer()
        buffer.open(QIODevice.WriteOnly)
        self._pixmap.save(buffer, "PNG")
        return base64.b64encode(bytes(buffer.data())).decode("ascii")

    def from_base64(self, data: str) -> None:
        """Carga un dibujo desde PNG en base64."""
        if not data:
            return
        try:
            raw = base64.b64decode(data.encode("ascii"))
            pixmap = QPixmap()
            if pixmap.loadFromData(raw, "PNG"):
                self._pixmap = pixmap
                self._has_content = True
                self.update()
        except Exception:
            pass

    def resizeEvent(self, event) -> None:
        if self.width() > self._pixmap.width() or self.height() > self._pixmap.height():
            new_w = max(self.width(), self._pixmap.width())
            new_h = max(self.height(), self._pixmap.height())
            new_pixmap = QPixmap(new_w, new_h)
            new_pixmap.fill(Qt.transparent)
            painter = QPainter(new_pixmap)
            painter.drawPixmap(0, 0, self._pixmap)
            painter.end()
            self._pixmap = new_pixmap
        super().resizeEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drawing = True
            self._last_point = event.position().toPoint()

    def mouseMoveEvent(self, event) -> None:
        if self._drawing and (event.buttons() & Qt.LeftButton):
            current_point = event.position().toPoint()
            painter = QPainter(self._pixmap)
            painter.setRenderHint(QPainter.Antialiasing)
            pen = QPen(self._pen_color, self._pen_width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            painter.setPen(pen)
            painter.drawLine(self._last_point, current_point)
            painter.end()
            self._last_point = current_point
            self._has_content = True
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self._drawing:
            self._drawing = False
            if self.on_draw_callback:
                self.on_draw_callback()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self._pixmap)
        painter.end()
