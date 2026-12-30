import random
from typing import List, Optional, Tuple

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class SnakeBoard(QWidget):
    """Tablero de juego de la viborita (Snake)."""

    GRID_SIZE = 20
    CELL_SIZE = 18

    def __init__(self, on_score_change, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.on_score_change = on_score_change
        self.setFixedSize(self.GRID_SIZE * self.CELL_SIZE, self.GRID_SIZE * self.CELL_SIZE)
        self.setFocusPolicy(Qt.StrongFocus)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._step)
        self.reset_game()

    def reset_game(self) -> None:
        self.snake: List[Tuple[int, int]] = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.paused = False
        self._spawn_food()
        self.on_score_change(self.score)
        self._timer.start(115)
        self.update()
        self.setFocus()

    def _spawn_food(self) -> None:
        free_cells = [
            (x, y)
            for x in range(self.GRID_SIZE)
            for y in range(self.GRID_SIZE)
            if (x, y) not in self.snake
        ]
        self.food = random.choice(free_cells) if free_cells else (0, 0)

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
                self._timer.start(max(60, 115 - self.score * 2))
            self.update()
            return

        dx, dy = self.direction
        if key in (Qt.Key_Up, Qt.Key_W) and dy != 1:
            self.next_direction = (0, -1)
        elif key in (Qt.Key_Down, Qt.Key_S) and dy != -1:
            self.next_direction = (0, 1)
        elif key in (Qt.Key_Left, Qt.Key_A) and dx != 1:
            self.next_direction = (-1, 0)
        elif key in (Qt.Key_Right, Qt.Key_D) and dx != -1:
            self.next_direction = (1, 0)

    def _step(self) -> None:
        if self.game_over or self.paused:
            return
        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_head = (head_x + dx, head_y + dy)

        if (
            not (0 <= new_head[0] < self.GRID_SIZE)
            or not (0 <= new_head[1] < self.GRID_SIZE)
            or new_head in self.snake
        ):
            self.game_over = True
            self._timer.stop()
            self.update()
            return

        self.snake.insert(0, new_head)
        if new_head == self.food:
            self.score += 1
            self.on_score_change(self.score)
            self._spawn_food()
            self._timer.setInterval(max(60, 115 - self.score * 2))
        else:
            self.snake.pop()
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Fondo
        painter.fillRect(self.rect(), QColor("#1E1E2E"))

        # Comida
        fx, fy = self.food
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#F38BA8"))
        painter.drawEllipse(
            fx * self.CELL_SIZE + 2,
            fy * self.CELL_SIZE + 2,
            self.CELL_SIZE - 4,
            self.CELL_SIZE - 4,
        )

        # Viborita
        for i, (sx, sy) in enumerate(self.snake):
            color = QColor("#A6E3A1") if i == 0 else QColor("#74C7EC")
            painter.setBrush(color)
            painter.drawRoundedRect(
                sx * self.CELL_SIZE + 1,
                sy * self.CELL_SIZE + 1,
                self.CELL_SIZE - 2,
                self.CELL_SIZE - 2,
                4,
                4,
            )

        if self.paused or self.game_over:
            painter.fillRect(self.rect(), QColor(0, 0, 0, 150))
            painter.setPen(QColor("#CDD6F4"))
            painter.setFont(QFont("Segoe UI", 14, QFont.Bold))
            msg = "PAUSA\n(Espacio para seguir)" if self.paused else f"GAME OVER\nPuntaje: {self.score}\n(Enter para reiniciar)"
            painter.drawText(self.rect(), Qt.AlignCenter, msg)

        painter.end()


class SnakeGameWindow(QWidget):
    """Ventana independiente para el minijuego de la viborita."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent, Qt.Window)
        self.setWindowTitle("🐍 Viborita - StickNotes")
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

        self.board = SnakeBoard(self._update_score, self)
        btn_restart.clicked.connect(self.board.reset_game)
        layout.addWidget(self.board)

        lbl_help = QLabel("Controles: Flechas / WASD  |  Espacio: Pausa", self)
        lbl_help.setFont(QFont("Segoe UI", 8))
        lbl_help.setStyleSheet("color: #A6ADC8;")
        lbl_help.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_help)

        self.setFixedSize(self.sizeHint())

    def _update_score(self, score: int) -> None:
        self.lbl_score.setText(f"Puntaje: {score}")
