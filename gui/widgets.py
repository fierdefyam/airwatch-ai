from PyQt6.QtWidgets import QWidget, QSizePolicy
from PyQt6.QtCore import Qt, QPointF
from PyQt6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPainterPath

from config.settings import NORM_PM25


class LineChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.values = []
        self.threshold = NORM_PM25
        self.setMinimumHeight(180)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px;")

    def set_data(self, values, threshold):
        self.values = values
        self.threshold = threshold
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        ml, mr, mt, mb = 40, 18, 16, 24
        pw, ph = w - ml - mr, h - mt - mb

        painter.setPen(QPen(QColor("#94a3b8"), 1))
        painter.drawLine(ml, mt, ml, h - mb)
        painter.drawLine(ml, h - mb, w - mr, h - mb)

        painter.setFont(QFont("Segoe UI", 8))
        for i in range(5):
            val = int(i * 25)
            y = h - mb - int(ph * i / 4)
            painter.setPen(QColor("#64748b"))
            painter.drawText(4, y + 4, f"{val}")
            painter.setPen(QPen(QColor("#e2e8f0"), 1, Qt.PenStyle.DotLine))
            painter.drawLine(ml, y, w - mr, y)

        y_norm = h - mb - int(ph * (NORM_PM25 / 100.0))
        painter.setPen(QPen(QColor("#ef4444"), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(ml, y_norm, w - mr, y_norm)
        painter.drawText(w - mr - 76, y_norm - 4, f"Норма {NORM_PM25:.0f}")

        if len(self.values) >= 2:
            path = QPainterPath()
            pts = []
            n = len(self.values)
            for idx, val in enumerate(self.values):
                x = ml + int(pw * idx / max(1, n - 1))
                y = h - mb - int(ph * min(100, val) / 100.0)
                pts.append((x, y))
                if idx == 0:
                    path.moveTo(x, y)
                else:
                    path.lineTo(x, y)
            painter.setPen(QPen(QColor("#2563eb"), 2.5))
            painter.drawPath(path)
            painter.setBrush(QBrush(QColor("#2563eb")))
            for x, y in pts:
                painter.drawEllipse(QPointF(x, y), 4, 4)
        painter.end()
