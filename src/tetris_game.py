import random
from typing import List, Optional, Tuple

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


SHAPES = [
    ([[1, 1, 1, 1]], "#89DCEB"),          # I
    ([[1, 1], [1, 1]], "#F9E2AF"),        # O
    ([[0, 1, 0], [1, 1, 1]], "#CBA6F7"),  # T
    ([[0, 1, 1], [1, 1, 0]], "#A6E3A1"),  # S
    ([[1, 1, 0], [0, 1, 1]], "#F38BA8"),  # Z
    ([[1, 0, 0], [1, 1, 1]], "#89B4FA"),  # J
    ([[0, 0, 1], [1, 1, 1]], "#FAB387"),  # L
]


class TetrisBoard(QWidget):
    """Tablero de juego de Tetris."""

    COLS = 10
    ROWS = 20
    CELL = 22

    def __init__(self, on_score_change, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.on_score_change = on_score_change
        self.setFixedSize(self.COLS * self.CELL, self.ROWS * self.CELL)
        self.setFocusPolicy(Qt.StrongFocus)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._step)
        self.reset_game()

    def reset_game(self) -> None:
        self.grid: List[List[Optional[str]]] = [
            [None for _ in range(self.COLS)] for _ in range(self.ROWS)
        ]
        self.score = 0
        self.game_over = False
        self.paused = False
        self.on_score_change(self.score)
        self._spawn_piece()
        self._timer.start(420)
        self.update()
        self.setFocus()

    def _spawn_piece(self) -> None:
        shape, color = random.choice(SHAPES)
        self.piece = [row[:] for row in shape]
        self.piece_color = color
        self.px = self.COLS // 2 - len(self.piece[0]) // 2
        self.py = 0
        if not self._valid(self.piece, self.px, self.py):
            self.game_over = True
            self._timer.stop()

    def _valid(self, shape: List[List[int]], ox: int, oy: int) -> bool:
        for r, row in enumerate(shape):
            for c, val in enumerate(row):
                if val:
                    nx, ny = ox + c, oy + r
                    if nx < 0 or nx >= self.COLS or ny >= self.ROWS:
                        return False
                    if ny >= 0 and self.grid[ny][nx] is not None:
                        return False
        return True

    def _rotate(self) -> None:
        rotated = [list(row) for row in zip(*self.piece[::-1])]
        if self._valid(rotated, self.px, self.py):
            self.piece = rotated

    def _lock_piece(self) -> None:
        for r, row in enumerate(self.piece):
            for c, val in enumerate(row):
                if val and self.py + r >= 0:
                    self.grid[self.py + r][self.px + c] = self.piece_color

        new_grid = [row for row in self.grid if any(cell is None for cell in row)]
        cleared = self.ROWS - len(new_grid)
        if cleared > 0:
            self.score += cleared * 100
            self.on_score_change(self.score)
            for _ in range(cleared):
                new_grid.insert(0, [None for _ in range(self.COLS)])
            self.grid = new_grid
            self._timer.setInterval(max(120, 420 - (self.score // 100) * 15))

        self._spawn_piece()

    def keyPressEvent(self, event) -> None:
        key = event.key()
        if self.game_over and key in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.reset_game()
            return
        if key == Qt.Key_Space:
            self.paused = not self.paused
            if self.paused:
                self._timer.stop()
            else:
                self._timer.start(max(120, 420 - (self.score // 100) * 15))
            self.update()
            return
        if self.paused or self.game_over:
            return

        if key in (Qt.Key_Left, Qt.Key_A) and self._valid(self.piece, self.px - 1, self.py):
            self.px -= 1
        elif key in (Qt.Key_Right, Qt.Key_D) and self._valid(self.piece, self.px + 1, self.py):
            self.px += 1
        elif key in (Qt.Key_Down, Qt.Key_S):
            if self._valid(self.piece, self.px, self.py + 1):
                self.py += 1
            else:
                self._lock_piece()
        elif key in (Qt.Key_Up, Qt.Key_W):
            self._rotate()
        self.update()

    def _step(self) -> None:
        if self.game_over or self.paused:
            return
        if self._valid(self.piece, self.px, self.py + 1):
            self.py += 1
        else:
            self._lock_piece()
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#1E1E2E"))

        # Grilla sutil
        painter.setPen(QColor("#2A2B3C"))
        for x in range(0, self.width(), self.CELL):
            painter.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), self.CELL):
            painter.drawLine(0, y, self.width(), y)

        # Bloques fijos
        painter.setPen(Qt.NoPen)
        for r in range(self.ROWS):
            for c in range(self.COLS):
                color = self.grid[r][c]
                if color:
                    painter.setBrush(QColor(color))
                    painter.drawRoundedRect(
                        c * self.CELL + 1, r * self.CELL + 1, self.CELL - 2, self.CELL - 2, 3, 3
                    )

        # Pieza actual
        if not self.game_over:
            painter.setBrush(QColor(self.piece_color))
            for r, row in enumerate(self.piece):
                for c, val in enumerate(row):
                    if val:
                        painter.drawRoundedRect(
                            (self.px + c) * self.CELL + 1,
                            (self.py + r) * self.CELL + 1,
                            self.CELL - 2,
                            self.CELL - 2,
                            3,
                            3,
                        )

        if self.paused or self.game_over:
            painter.fillRect(self.rect(), QColor(0, 0, 0, 150))
            painter.setPen(QColor("#CDD6F4"))
            painter.setFont(QFont("Segoe UI", 13, QFont.Bold))
            msg = "PAUSA\n(Espacio)" if self.paused else f"GAME OVER\nPuntaje: {self.score}\n(Enter para reiniciar)"
            painter.drawText(self.rect(), Qt.AlignCenter, msg)

        painter.end()


class TetrisGameWindow(QWidget):
    """Ventana independiente para el minijuego de Tetris."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent, Qt.Window)
        self.setWindowTitle("🧱 Tetris - StickNotes")
        self.setStyleSheet("background-color: #181825; color: #CDD6F4;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        top = QHBoxLayout()
        self.lbl_score = QLabel("Puntaje: 0", self)
        self.lbl_score.setFont(QFont("Segoe UI", 11, QFont.Bold))
        top.addWidget(self.lbl_score)
        top.addStretch()

        btn_restart = QPushButton("Reiniciar", self)
        btn_restart.setStyleSheet(
            "QPushButton { background-color: #313244; border: none; border-radius: 5px; padding: 4px 10px; color: #CDD6F4; }"
            "QPushButton:hover { background-color: #45475A; }"
        )
        top.addWidget(btn_restart)
        layout.addLayout(top)

        self.board = TetrisBoard(self._update_score, self)
        btn_restart.clicked.connect(self.board.reset_game)
        layout.addWidget(self.board)

        lbl_help = QLabel("↑ Rotar | ← → Mover | ↓ Bajar | Espacio: Pausa", self)
        lbl_help.setFont(QFont("Segoe UI", 8))
        lbl_help.setStyleSheet("color: #A6ADC8;")
        lbl_help.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_help)

        self.setFixedSize(self.sizeHint())

    def _update_score(self, score: int) -> None:
        self.lbl_score.setText(f"Puntaje: {score}")
