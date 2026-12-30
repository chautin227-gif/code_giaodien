import os
import random
import sys
from datetime import datetime

from PyQt5 import uic
from PyQt5.QtCore import QPointF, Qt, QTimer
from PyQt5.QtGui import QColor, QKeySequence, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import QApplication, QShortcut, QGraphicsDropShadowEffect, QWidget

UI_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.ui")


NAMES = ["Đèn hồ", "Máy làm lạnh", "Máy sủi oxy", "Bơm thay nước"]


def drawing(i, on):
    """Hình SVG của thiết bị thứ i (0 đến 3) khi bật hoặc tắt."""
    if i == 0:  # đèn
        rays = ('<path stroke="#f59f00" d="M60 4v8M28 16l6 6M92 16l-6 6M16 46h9M104 46h-9"/>'
                if on else "")
        return f'''{rays}<path d="M49 78C49 67 35 61 35 44a25 25 0 0 1 50 0C85 61 71 67 71 78Z"
          fill="{'#ffd83d' if on else '#e2e8f0'}"/><path d="M53 78l-3-28 10 7 10-7-3 28"/>
          <path d="M49 85h22M49 92h22M54 99h12" stroke-width="5"/>'''
    if i == 1:  # máy làm lạnh nước (chiller)
        ice = "#0ea5e9" if on else "#94a3b8"
        return f'''<rect x="14" y="20" width="92" height="76" rx="10" fill="#f8fafc"/>
          <path stroke="{ice}" stroke-width="4" d="M46 36v44M27 47l38 22M65 47L27 69"/>
          <rect x="74" y="34" width="22" height="14" rx="3" fill="{'#bae6fd' if on else '#e2e8f0'}"/>
          <path d="M76 62h18M76 72h18M76 82h18M28 96v8M92 96v8"/>'''
    if i == 2:  # máy sủi oxy
        bubbles = "".join(
            f'<circle cx="{x}" cy="{y}" r="{r}" stroke="#38bdf8" fill="#e0f2fe"/>'
            for x, y, r in ((48, 62, 7), (68, 48, 9), (52, 30, 6), (72, 16, 5))) if on else ""
        return f'''<rect x="30" y="80" width="60" height="22" rx="11"
          fill="{'#38bdf8' if on else '#cbd5e1'}"/>{bubbles}'''
    water = ('<path stroke="#38bdf8" stroke-width="5" d="M92 44h10q8 0 8 10v30M110 94v6"/>'
             if on else "")  # bơm thay nước
    return f'''<circle cx="54" cy="60" r="34" fill="{'#bae6fd' if on else '#e2e8f0'}"/>
      <circle cx="54" cy="60" r="10" fill="#475569"/><path d="M54 26h38v18H82M24 102h60"
      stroke-width="6"/>{water}'''


def device_pixmap(i, on):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="120" height="110" '
           'viewBox="0 0 120 110" fill="none" stroke="#475569" stroke-width="3" '
           f'stroke-linecap="round" stroke-linejoin="round">{drawing(i, on)}</svg>')
    pix = QPixmap()
    pix.loadFromData(svg.encode(), "SVG")
    pix = pix.scaledToHeight(76, Qt.SmoothTransformation)
    return pix


class Chart(QWidget):
    """Nhiệt độ (trục trái, 20-40 °C) và độ pH (trục phải, 0-14)."""

    def __init__(self):
        super().__init__()
        self.temps = []
        self.phs = []
        self.setMinimumWidth(360)

    def add(self, temp, ph):
        self.temps = (self.temps + [temp])[-40:]
        self.phs = (self.phs + [ph])[-40:]
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        left, top = 38, 36
        w, h = self.width() - 90, self.height() - top - 12
        orange, blue = QColor("#f97316"), QColor("#1c7ed6")

        # Chú thích
        p.setPen(orange)
        p.drawText(left, 16, "● Nhiệt độ nước (°C)")
        p.setPen(blue)
        p.drawText(left + 180, 16, "● Độ pH")

        # Lưới và hai trục
        for k in range(5):
            y = int(top + h * k / 4)
            p.setPen(QColor("#dbe3ef"))
            p.drawLine(left, y, left + w, y)
            p.setPen(orange)
            p.drawText(5, y + 5, f"{40 - 5 * k}°")
            p.setPen(blue)
            p.drawText(left + w + 8, y + 5, f"{14 - 3.5 * k:g}")

        for values, low, high, color in ((self.temps, 20, 40, orange),
                                         (self.phs, 0, 14, blue)):
            p.setPen(QPen(color, 3))
            points = [QPointF(left + w * i / 39, top + h * (high - v) / (high - low))
                      for i, v in enumerate(values)]
            for start, end in zip(points, points[1:]):
                p.drawLine(start, end)


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        uic.loadUi(UI_FILE, self)

        # Đặt file logo.png cạnh main.py để hiện logo trường
        logo = QPixmap(os.path.join(os.path.dirname(UI_FILE), "logo.png"))
        if not logo.isNull():
            self.lblLogo.setPixmap(logo.scaled(
                180, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation))

        for i in range(1, 5):
            getattr(self, f"name{i}").setText(NAMES[i - 1])
            button = getattr(self, f"btn{i}")
            button.toggled.connect(lambda on, i=i: self.set_light(i, on))
            getattr(self, f"bulb{i}").setPixmap(device_pixmap(i - 1, False))

        for box in (self.room1, self.room2, self.chartBox):
            shadow = QGraphicsDropShadowEffect(self)
            shadow.setBlurRadius(28)
            shadow.setOffset(0, 8)
            shadow.setColor(QColor(30, 64, 120, 50))
            box.setGraphicsEffect(shadow)

        self.chart = Chart()
        self.chartLayout.addWidget(self.chart)

        self.temp, self.ph, self.oxy = 27.0, 7.2, 6.0
        self.btnAuto.toggled.connect(self.set_auto)
        self.btnTest.hide()  # nút ẩn, nhấn Ctrl+T để giả lập sự cố khi demo
        QShortcut(QKeySequence("Ctrl+T"), self, activated=self.simulate)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.read_sensors)
        self.timer.start(1000)
        self.read_sensors()

    def set_light(self, i, on):
        getattr(self, f"bulb{i}").setPixmap(device_pixmap(i - 1, on))
        getattr(self, f"btn{i}").setText("BẬT" if on else "TẮT")
        print(f"{NAMES[i - 1]}: {'ON' if on else 'OFF'}")  # gửi lệnh phần cứng tại đây

    def set_auto(self, on):
        self.btnAuto.setText(f"CHẾ ĐỘ TỰ ĐỘNG: {'BẬT' if on else 'TẮT'}")
        self.control()

    def simulate(self):
        """Tạo sự cố để kiểm tra chế độ tự động."""
        self.temp, self.ph, self.oxy = 32.0, 8.8, 4.0
        self.show_data()
        self.control()

    def switch(self, number, turn_on, turn_off):
        button = getattr(self, f"btn{number}")
        if turn_on:
            button.setChecked(True)
        elif turn_off:
            button.setChecked(False)

    def control(self):
        if not self.btnAuto.isChecked():
            return
        day = 7 <= datetime.now().hour < 18
        self.switch(1, day, not day)                           # đèn theo giờ
        self.switch(2, self.temp > 29, self.temp <= 27)        # máy làm lạnh
        self.switch(3, self.oxy < 5, self.oxy >= 6)            # sủi oxy
        self.switch(4, self.ph > 8 or self.ph < 6.5,
                    6.8 <= self.ph <= 7.6)                     # thay nước

    def show_data(self):
        warnings = []
        if self.temp > 29:
            warnings.append("Nước quá nóng")
        if self.ph > 8:
            warnings.append("pH quá cao")
        if self.ph < 6.5:
            warnings.append("pH quá thấp")
        if self.oxy < 5:
            warnings.append("Thiếu oxy")
        self.temp1.setText(f"Nhiệt độ: {self.temp:.1f} °C")
        self.hum1.setText(f"Độ pH: {self.ph:.1f}")
        self.temp2.setText(f"Oxy hòa tan: {self.oxy:.1f} mg/L")
        self.lblAlert.setText("CẢNH BÁO: " + ", ".join(warnings)
                              if warnings else "Môi trường hồ ổn định")
        self.lblAlert.setStyleSheet(
            "padding: 6px; border-radius: 10px; font-weight: bold;"
            + ("background: #fee2e2; color: #b91c1c;" if warnings
               else "background: #dcfce7; color: #15803d;"))

    def read_sensors(self):
        # Số liệu MÔ PHỎNG, thay đổi theo thiết bị đang bật
        chiller = self.btn2.isChecked()
        self.temp += random.uniform(-0.1, 0.1) - 0.4 * chiller
        self.ph += random.uniform(-0.03, 0.03)
        if self.btn4.isChecked():
            self.ph += (7.2 - self.ph) * 0.2
        self.oxy += random.uniform(-0.08, 0.05) + 0.3 * self.btn3.isChecked()
        self.oxy = max(3.0, min(7.5, self.oxy))
        self.show_data()
        self.control()
        self.chart.add(self.temp, self.ph)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
