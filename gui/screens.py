import os
import random
import time
import webbrowser

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QFrame, QCheckBox, QSlider, QGroupBox,
    QGridLayout, QSizePolicy, QMessageBox, QProgressBar, QScrollArea
)
from PyQt6.QtCore import Qt, QTimer, QUrl
from PyQt6.QtGui import QAction

try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    from PyQt6.QtWebEngineCore import QWebEngineSettings
    HAS_WEBENGINE = True
except Exception:
    HAS_WEBENGINE = False
    QWebEngineSettings = None

from config.settings import NORM_PM25, NORM_CO2, NORM_HUM_LOW, NORM_HUM_HIGH
from data.mock_data import mock_data
from core.ml_system import ml_system
from core.health import (
    get_pm25_norm_diff, get_pm25_effect, get_co2_norm_diff,
    get_co2_effect, get_hum_norm_text, get_hum_effect,
    get_status_panel_info
)
from core.map_generator import generate_russia_map_html, HAS_FOLIUM
from gui.widgets import LineChartWidget


class AirMapScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.map_file = os.path.abspath("russia_air_map.html")
        self.init_ui()
        self.refresh_map()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        title = QLabel("🗺️ Карта качества воздуха в России")
        title.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        title.setStyleSheet("font-size: 18pt; font-weight: bold; margin: 4px; color: #0f172a; background: transparent;")
        layout.addWidget(title, alignment=Qt.AlignmentFlag.AlignTop)

        top = QHBoxLayout()
        top.addWidget(QLabel("Город для графика:"))
        self.city_combo = QComboBox()
        self.city_combo.addItems(mock_data.get_cities())
        self.city_combo.setCurrentText("Москва")
        self.city_combo.currentTextChanged.connect(self.on_city_selected)
        top.addWidget(self.city_combo)

        refresh_btn = QPushButton("🔄 Обновить карту")
        refresh_btn.clicked.connect(self.refresh_map)
        top.addWidget(refresh_btn)

        browser_btn = QPushButton("🌐 В браузере")
        browser_btn.clicked.connect(self.open_in_browser)
        top.addWidget(browser_btn)
        top.addStretch()
        layout.addLayout(top)

        content = QHBoxLayout()
        content.setSpacing(10)

        map_container = QFrame()
        map_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        map_container.setStyleSheet("background: #ffffff; border: 1px solid #cbd5e1; border-radius: 10px;")
        map_layout = QVBoxLayout(map_container)
        map_layout.setContentsMargins(4, 4, 4, 4)

        if HAS_WEBENGINE and HAS_FOLIUM:
            self.web_view = QWebEngineView()
            self.web_view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            settings = self.web_view.settings()
            settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
            settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
            settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
            map_layout.addWidget(self.web_view)
        else:
            self.web_view = None
            fallback = QLabel(
                "Встроенный браузер (PyQt6-WebEngine) или Folium не установлены.\n\n"
                "Установите: python -m pip install PyQt6-WebEngine folium"
            )
            fallback.setAlignment(Qt.AlignmentFlag.AlignCenter)
            fallback.setStyleSheet("color: #475569; font-size: 11pt; padding: 20px; border: none; background: transparent;")
            fallback.setWordWrap(True)
            map_layout.addWidget(fallback)

        content.addWidget(map_container, stretch=3)

        # Правая часть: растянута по высоте на 3 крупные плашки + график
        right_widget = QWidget()
        right_widget.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        right_panel = QVBoxLayout(right_widget)
        right_panel.setContentsMargins(0, 0, 0, 0)
        right_panel.setSpacing(8)

        # 1. Карточка города
        self.block_city = QLabel("Карточка города: Москва (Центр)")
        self.block_city.setObjectName("blockCity")
        self.block_city.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self.block_city.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.block_city.setStyleSheet("""
            QLabel#blockCity {
                background: #ffffff;
                border: 1px solid #cbd5e1;
                border-radius: 10px;
                padding: 12px 14px;
                font-size: 12.5pt;
                font-weight: bold;
                color: #0f172a;
            }
        """)
        right_panel.addWidget(self.block_city, stretch=2)

        # 2. Статус + влияние
        self.block_status = QLabel("🌿 Чисто: воздух безопасен для всех")
        self.block_status.setObjectName("blockStatus")
        self.block_status.setWordWrap(True)
        self.block_status.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self.block_status.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        right_panel.addWidget(self.block_status, stretch=3)

        # 3. Сводка всех показателей с отклонениями и влиянием
        self.block_metrics = QLabel()
        self.block_metrics.setObjectName("blockMetrics")
        self.block_metrics.setWordWrap(True)
        self.block_metrics.setTextFormat(Qt.TextFormat.RichText)
        self.block_metrics.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self.block_metrics.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.block_metrics.setStyleSheet("""
            QLabel#blockMetrics {
                background: #ffffff;
                border: 1px solid #cbd5e1;
                border-radius: 10px;
                padding: 12px 14px;
                font-size: 10.5pt;
                color: #1e293b;
            }
        """)
        right_panel.addWidget(self.block_metrics, stretch=5)

        self.card_bar = QProgressBar()
        self.card_bar.setRange(0, 100)
        self.card_bar.setTextVisible(False)
        self.card_bar.setFixedHeight(10)
        self.card_bar.setStyleSheet("""
            QProgressBar {
                background: #e2e8f0;
                border: none;
                border-radius: 5px;
            }
            QProgressBar::chunk {
                background: #3b82f6;
                border-radius: 5px;
            }
        """)
        right_panel.addWidget(self.card_bar)

        chart_title = QLabel("<b>Динамика PM2.5 (12 измерений)</b>")
        chart_title.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        chart_title.setStyleSheet("margin-top: 4px; font-size: 11pt; color: #0f172a; background: transparent;")
        right_panel.addWidget(chart_title)

        self.chart = LineChartWidget()
        right_panel.addWidget(self.chart, stretch=5)

        content.addWidget(right_widget, stretch=2)
        layout.addLayout(content, 1)

        self.on_city_selected("Москва")

    def on_city_selected(self, city):
        s = mock_data.get_sensor_by_city(city)
        threshold = mock_data.user_thresholds["pm25"]
        pm25 = s["pm25"]
        co2 = s["co2"]
        hum = s["humidity"]

        self.block_city.setText(f"Карточка города: {s['city']} ({s['district']})")

        status_title, status_effect, fg, bg, border = get_status_panel_info(pm25, threshold)
        self.block_status.setText(f"<b>{status_title}:</b> {status_effect}")
        self.block_status.setStyleSheet(f"""
            QLabel#blockStatus {{
                background: {bg};
                border: 1px solid {border};
                border-radius: 10px;
                padding: 12px 14px;
                font-size: 11pt;
                color: {fg};
            }}
        """)

        pm_diff = get_pm25_norm_diff(pm25)
        pm_effect = get_pm25_effect(pm25)
        co2_diff = get_co2_norm_diff(co2)
        co2_effect = get_co2_effect(co2)
        hum_text = get_hum_norm_text(hum)
        hum_effect = get_hum_effect(hum)

        pm_color = "#16a34a" if pm25 <= NORM_PM25 else ("#ca8a04" if pm25 <= NORM_PM25 * 1.5 else "#dc2626")
        co2_color = "#16a34a" if co2 <= NORM_CO2 else "#ca8a04"
        hum_color = "#16a34a" if NORM_HUM_LOW <= hum <= NORM_HUM_HIGH else "#ca8a04"

        metrics_html = (
            f"<b>PM2.5:</b> {pm25} мкг/м³ <span style='color:{pm_color};'>({pm_diff})</span> — {pm_effect}<br><br>"
            f"<b>CO₂:</b> {co2} ppm <span style='color:{co2_color};'>({co2_diff})</span> — {co2_effect}<br><br>"
            f"<b>Температура:</b> {s['temp']} °C<br><br>"
            f"<b>Влажность:</b> {hum}% <span style='color:{hum_color};'>({hum_text})</span> — {hum_effect}<br><br>"
            f"<span style='color:#64748b; font-size:9pt;'>Пост: {s['address']} · Ваш порог: {threshold} мкг/м³</span>"
        )
        self.block_metrics.setText(metrics_html)
        self.card_bar.setValue(min(100, int(pm25)))
        self.chart.set_data(mock_data.history.get(s["city"], []), NORM_PM25)

    def refresh_map(self):
        for s in mock_data.sensors:
            s["pm25"] = round(max(5, min(95, s["pm25"] + random.uniform(-4, 4))), 1)
            if s["pm25"] > 50:
                s["status"] = "danger"
            elif s["pm25"] > 25:
                s["status"] = "warning"
            else:
                s["status"] = "ok"

        if HAS_FOLIUM:
            ok = generate_russia_map_html(self.map_file)
            if ok and self.web_view is not None:
                url = QUrl.fromLocalFile(self.map_file)
                url.setQuery(f"t={int(time.time() * 1000)}")
                self.web_view.load(url)

        self.on_city_selected(self.city_combo.currentText())

    def open_in_browser(self):
        if not HAS_FOLIUM:
            QMessageBox.warning(self, "Нет Folium", "Установите: python -m pip install folium")
            return
        generate_russia_map_html(self.map_file)
        webbrowser.open("file:///" + self.map_file.replace("\\", "/"))


class SensorCard(QFrame):
    def __init__(self, sensor_data):
        super().__init__()
        self.sensor_data = sensor_data
        self.details_visible = False
        self.init_ui()

    def init_ui(self):
        self.setFrameStyle(QFrame.Shape.StyledPanel)
        self.setStyleSheet("""
            SensorCard {
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 10px;
                margin: 5px;
                padding: 12px;
            }
            SensorCard:hover { border-color: #aaa; background-color: #f9f9f9; }
        """)
        layout = QVBoxLayout(self)

        header = QHBoxLayout()
        title = QLabel(f"📍 {self.sensor_data['city']} · {self.sensor_data['district']} ({self.sensor_data['id']})")
        title.setStyleSheet("font-size: 14pt; font-weight: bold; color: #0f172a; background: transparent;")
        header.addWidget(title)
        header.addStretch()

        status = self.sensor_data["status"]
        if status == "ok":
            text, color = "🌿 Чисто", "#16a34a"
        elif status == "warning":
            text, color = "⚠️ Средне", "#ca8a04"
        else:
            text, color = "🆘 Загрязнено", "#dc2626"

        badge = QLabel(text)
        badge.setStyleSheet(f"color: {color}; font-weight: bold; font-size: 12pt; background: transparent;")
        header.addWidget(badge)
        layout.addLayout(header)

        bars = QHBoxLayout()
        pm_bar = QProgressBar()
        pm_bar.setRange(0, 100)
        pm_bar.setValue(min(100, int(self.sensor_data["pm25"])))
        pm_bar.setFormat(f"PM2.5: {self.sensor_data['pm25']} мкг/м³")
        pm_bar.setFixedHeight(22)

        co2_bar = QProgressBar()
        co2_bar.setRange(400, 1500)
        co2_bar.setValue(self.sensor_data["co2"])
        co2_bar.setFormat(f"CO₂: {self.sensor_data['co2']} ppm")
        co2_bar.setFixedHeight(22)

        bars.addWidget(pm_bar)
        bars.addWidget(co2_bar)
        layout.addLayout(bars)

        summary = QLabel(f"🌡 Температура: {self.sensor_data['temp']}°C  |  💧 Влажность: {self.sensor_data['humidity']}%")
        summary.setStyleSheet("color: #475569; margin: 4px 0; background: transparent;")
        layout.addWidget(summary)

        actions = QHBoxLayout()
        self.ack_btn = QPushButton("Всё верно")
        self.ack_btn.setStyleSheet("background: #e8f5e8; border: 1px solid #4CAF50; border-radius: 5px; padding: 5px 10px; color: #1e293b;")
        self.ack_btn.clicked.connect(self.on_ack)

        self.false_btn = QPushButton("Ложная тревога")
        self.false_btn.setStyleSheet("background: #fde8e8; border: 1px solid #f44336; border-radius: 5px; padding: 5px 10px; color: #1e293b;")
        self.false_btn.clicked.connect(self.on_false_alarm)

        self.details_btn = QPushButton("Подробнее ▾")
        self.details_btn.setStyleSheet("background: #e2e8f0; border: 1px solid #cbd5e1; border-radius: 5px; padding: 5px 10px; color: #1e293b;")
        self.details_btn.clicked.connect(self.toggle_details)

        actions.addWidget(self.ack_btn)
        actions.addWidget(self.false_btn)
        actions.addStretch()
        actions.addWidget(self.details_btn)
        layout.addLayout(actions)

        self.details_label = QLabel()
        self.details_label.setWordWrap(True)
        self.details_label.setStyleSheet("background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px; margin-top: 6px; color: #334155;")
        self.details_label.setVisible(False)
        layout.addWidget(self.details_label)
        self.update_details()

    def update_details(self):
        fc = ml_system.get_forecast(self.sensor_data, mock_data.user_thresholds)
        bars = []
        for f in fc["forecast"]:
            n = min(20, max(1, int(f["pm25"] / 3)))
            bars.append(f"+{f['hour']} ч: {'█' * n} {f['pm25']} мкг/м³")
        self.details_label.setText(
            f"<b>Прогноз LSTM на 6 часов (пик: {fc['peak_pm25']} мкг/м³):</b><br>"
            f"Порог: {fc['threshold']} мкг/м³ · Превышение: <b>{'ДА' if fc['exceed_alert'] else 'нет'}</b><br><br>"
            + "<br>".join(bars)
        )

    def toggle_details(self):
        self.details_visible = not self.details_visible
        self.details_label.setVisible(self.details_visible)
        self.details_btn.setText("Скрыть подробности ▴" if self.details_visible else "Подробнее ▾")

    def on_ack(self):
        self.ack_btn.setStyleSheet("background: #4CAF50; color: white;")
        self.false_btn.setEnabled(False)
        q = ml_system.process_feedback(self.sensor_data["id"], "ack", self.sensor_data["district"])
        if q:
            mock_data.add_learning_question(q)
        self.adapt_thresholds()

    def on_false_alarm(self):
        self.false_btn.setStyleSheet("background: #f44336; color: white;")
        self.ack_btn.setEnabled(False)
        q = ml_system.process_feedback(self.sensor_data["id"], "false_alarm", self.sensor_data["district"])
        if q:
            mock_data.add_learning_question(q)
        self.adapt_thresholds()
        self.update_details()

    def adapt_thresholds(self):
        updated = ml_system.update_thresholds_based_on_feedback(
            mock_data.user_thresholds, ml_system.feedback_history
        )
        mock_data.update_user_thresholds(updated)
        self.update_details()
        parent = self.parent()
        while parent is not None:
            if hasattr(parent, "refresh_view"):
                parent.refresh_view()
                break
            parent = parent.parent()


class AirScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.init_ui()
        self.setup_learning_notifications()
        self.refresh_view()

    def init_ui(self):
        layout = QVBoxLayout(self)

        top = QHBoxLayout()
        top.addWidget(QLabel("Регион:"))
        self.district_combo = QComboBox()
        self.district_combo.addItems(["Все районы"] + mock_data.districts)
        self.district_combo.currentTextChanged.connect(self.refresh_view)
        top.addWidget(self.district_combo)

        refresh_btn = QPushButton("🔄 Обновить данные")
        refresh_btn.clicked.connect(self.refresh_view)
        top.addWidget(refresh_btn)
        top.addStretch()
        layout.addLayout(top)

        self.thresholds_label = QLabel()
        self.thresholds_label.setStyleSheet("background: #e3f2fd; padding: 8px; border-radius: 4px; margin: 5px; border: 1px solid #2196F3; color: #0f172a;")
        layout.addWidget(self.thresholds_label)

        self.sensor_count_label = QLabel()
        self.sensor_count_label.setStyleSheet("color: #475569; margin: 2px 5px; background: transparent;")
        layout.addWidget(self.sensor_count_label)

        self.hero_card = QFrame()
        self.hero_card.setObjectName("heroCard")
        hero_layout = QVBoxLayout(self.hero_card)
        self.hero_title = QLabel("Проверяем воздух...")
        self.hero_title.setStyleSheet("font-size: 20pt; font-weight: bold; color: #0f172a; background: transparent;")
        self.hero_advice = QLabel("")
        self.hero_advice.setWordWrap(True)
        self.hero_advice.setStyleSheet("background: transparent; color: #1e293b;")
        hero_layout.addWidget(self.hero_title)
        hero_layout.addWidget(self.hero_advice)
        layout.addWidget(self.hero_card)

        self.scroll_area = QScrollArea()
        self.scroll_widget = QWidget()
        self.cards_layout = QVBoxLayout(self.scroll_widget)
        self.cards_layout.addStretch()
        self.scroll_area.setWidget(self.scroll_widget)
        self.scroll_area.setWidgetResizable(True)
        layout.addWidget(self.scroll_area, 1)

        self.update_thresholds_display()

    def setup_learning_notifications(self):
        self.learning_timer = QTimer()
        self.learning_timer.timeout.connect(self.check_learning_questions)
        self.learning_timer.start(5000)

    def check_learning_questions(self):
        questions = mock_data.get_learning_questions()
        if questions:
            self.show_learning_question(questions[0])
            mock_data.clear_learning_questions()

    def show_learning_question(self, question):
        reply = QMessageBox.question(
            self, "Система учится",
            f"{question['message']}\n\nЭто поможет точнее настроить оповещения.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes
        )
        if reply == QMessageBox.StandardButton.Yes:
            mock_data.user_thresholds["pm25"] = round(max(10.0, mock_data.user_thresholds["pm25"] - 3.0), 1)
            mock_data.user_thresholds["pm25_weight"] = min(1.0, mock_data.user_thresholds["pm25_weight"] + 0.15)
        else:
            mock_data.user_thresholds["pm25"] = round(min(100.0, mock_data.user_thresholds["pm25"] + 3.0), 1)
        self.update_thresholds_display()
        self.refresh_view()

    def update_thresholds_display(self):
        t = mock_data.user_thresholds
        stars = "★" * int(t["pm25_weight"] * 5) + "☆" * (5 - int(t["pm25_weight"] * 5))
        self.thresholds_label.setText(
            f"🎯 Настройки: PM2.5 ≤ {t['pm25']} мкг/м³ {stars} ({t['pm25_weight']:.0%}) | "
            f"CO₂ ≤ {int(t['co2'])} ppm ({t['co2_weight']:.0%}) | Группа: {t['risk_group']}"
        )

    def refresh_view(self, *_):
        district = self.district_combo.currentText()
        sensors = mock_data.get_sensors_by_district(district)
        if not sensors:
            return

        limit = mock_data.user_thresholds["pm25"]
        avg_pm = round(sum(s["pm25"] for s in sensors) / len(sensors), 1)

        if avg_pm > limit:
            self.hero_card.setStyleSheet("QFrame#heroCard { background: #fee2e2; border: 2px solid #ef4444; border-radius: 14px; padding: 18px; }")
            self.hero_title.setText("😖🆘 Воздух загрязнен!")
            self.hero_advice.setText(f"Средний PM2.5: {avg_pm} мкг/м³ (порог {limit}). Останьтесь в помещении, закройте окна.")
        elif avg_pm > limit * 0.7:
            self.hero_card.setStyleSheet("QFrame#heroCard { background: #fef9c3; border: 2px solid #eab308; border-radius: 14px; padding: 18px; }")
            self.hero_title.setText("😯⚠️ Немного душновато.")
            self.hero_advice.setText(f"Средний PM2.5: {avg_pm} мкг/м³ (порог {limit}). Долгие прогулки лучше отложить.")
        else:
            self.hero_card.setStyleSheet("QFrame#heroCard { background: #dcfce7; border: 2px solid #22c55e; border-radius: 14px; padding: 18px; }")
            self.hero_title.setText("😊🌿 Чисто! Можно гулять.")
            self.hero_advice.setText(f"Средний PM2.5: {avg_pm} мкг/м³ (порог {limit}). Загрязнение в пределах нормы.")

        ranked = ml_system.get_ranked_sensors(sensors, mock_data.user_thresholds, limit=15)
        self.sensor_count_label.setText(
            f"В регионе «{district}» городов-постов: {len(sensors)}. Показано {len(ranked)} самых «горячих»."
        )

        while self.cards_layout.count() > 1:
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for s in ranked:
            self.cards_layout.insertWidget(self.cards_layout.count() - 1, SensorCard(s))


class SettingsScreen(QWidget):
    def __init__(self, on_save_callback=None):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.on_save_callback = on_save_callback
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        title = QLabel("🎚️ Настройка порогов и чувствительности")
        title.setStyleSheet("font-size: 18pt; font-weight: bold; margin: 10px; color: #0f172a; background: transparent;")
        layout.addWidget(title)

        desc = QLabel("Настройте пороги ползунками. Чем ниже порог — тем строже окрасится карта России.")
        desc.setStyleSheet("margin: 10px; color: #475569; background: transparent;")
        layout.addWidget(desc)

        group = QGroupBox("Мои параметры")
        group.setStyleSheet("QGroupBox { font-weight: bold; margin: 10px; padding-top: 10px; }")
        g_layout = QVBoxLayout(group)

        self.pm_check, self.pm_slider, self.pm_val_label = self.create_param_widget(
            mock_data.user_thresholds["pm25"], 5, 100, mock_data.user_thresholds["check_pm25"]
        )
        g_layout.addLayout(self._row("PM2.5", self.pm_check, self.pm_slider, self.pm_val_label))
        g_layout.addWidget(self._hint("PM2.5 — мелкая пыль и дым. Норма: до 35 мкг/м³ (ВОЗ советует 15–25)."))

        self.co2_check, self.co2_slider, self.co2_val_label = self.create_param_widget(
            int(mock_data.user_thresholds["co2"]), 400, 2000, mock_data.user_thresholds["check_co2"]
        )
        g_layout.addLayout(self._row("CO₂", self.co2_check, self.co2_slider, self.co2_val_label))
        g_layout.addWidget(self._hint("CO₂ — духота. На улице ~400 ppm, в комнате комфортно до 1000 ppm."))

        self.th_check = QCheckBox("Показывать температуру и влажность")
        self.th_check.setChecked(mock_data.user_thresholds["check_temp_hum"])
        g_layout.addWidget(self.th_check)

        risk_row = QHBoxLayout()
        risk_row.addWidget(QLabel("Группа риска:"))
        self.risk_combo = QComboBox()
        self.risk_combo.addItems(["Обычный человек", "Чувствительный: астма / аллергия", "Ребёнок", "Пожилой человек"])
        self.risk_combo.setCurrentText(mock_data.user_thresholds["risk_group"])
        risk_row.addWidget(self.risk_combo, stretch=1)
        g_layout.addLayout(risk_row)
        layout.addWidget(group)

        save_btn = QPushButton("💾 Сохранить настройки")
        save_btn.setStyleSheet("background: #4CAF50; color: white; border-radius: 5px; padding: 10px; font-size: 12pt; margin: 10px;")
        save_btn.clicked.connect(self.save_settings)
        layout.addWidget(save_btn)
        layout.addStretch()

    def create_param_widget(self, initial, minimum, maximum, checked):
        checkbox = QCheckBox()
        checkbox.setChecked(checked)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setMinimum(int(minimum))
        slider.setMaximum(int(maximum))
        slider.setValue(int(initial))
        slider.setEnabled(checked)
        value_label = QLabel(f"{int(initial)}")
        value_label.setStyleSheet("background: transparent;")
        value_label.setFixedWidth(70)
        checkbox.toggled.connect(slider.setEnabled)
        slider.valueChanged.connect(lambda v: value_label.setText(str(v)))
        return checkbox, slider, value_label

    def _row(self, title, checkbox, slider, value_label):
        row = QHBoxLayout()
        lbl = QLabel(title)
        lbl.setStyleSheet("background: transparent;")
        lbl.setFixedWidth(60)
        row.addWidget(checkbox)
        row.addWidget(lbl)
        row.addWidget(slider, stretch=1)
        row.addWidget(value_label)
        return row

    def _hint(self, text):
        lbl = QLabel(text)
        lbl.setStyleSheet("color: #64748b; font-size: 9.5pt; margin-left: 26px; margin-bottom: 8px; background: transparent;")
        lbl.setWordWrap(True)
        return lbl

    def save_settings(self):
        new_vals = {
            "pm25": float(self.pm_slider.value()),
            "co2": float(self.co2_slider.value()),
            "check_pm25": self.pm_check.isChecked(),
            "check_co2": self.co2_check.isChecked(),
            "check_temp_hum": self.th_check.isChecked(),
            "risk_group": self.risk_combo.currentText()
        }
        mock_data.update_user_thresholds(new_vals)
        QMessageBox.information(self, "Настройки сохранены", "Пороги обновлены!\nКарта России пересчитает цвета точек.")
        if self.on_save_callback:
            self.on_save_callback()


class AdminScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.init_ui()
        self.setup_auto_refresh()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)

        title = QLabel("⚙️ Административная панель")
        title.setStyleSheet("font-size: 18pt; font-weight: bold; margin: 10px; color: #0f172a; background: transparent;")
        layout.addWidget(title)

        refresh_btn = QPushButton("🔄 Обновить метрики")
        refresh_btn.setStyleSheet("background: #2196F3; color: white; border-radius: 5px; padding: 8px;")
        refresh_btn.clicked.connect(self.refresh_metrics)
        layout.addWidget(refresh_btn)

        metrics_group = QGroupBox("📊 Метрики системы")
        metrics_layout = QGridLayout(metrics_group)
        self.metric_labels = {}
        metrics = [
            ("MAE прогноза PM2.5", "mae", "0.0 мкг/м³"),
            ("Доступность сервиса", "availability", "0.0 %"),
            ("Доля ложных тревог", "false_alarms", "0.0 %"),
            ("Активных датчиков", "active_sensors", "0"),
            ("Обработано измерений", "measurements_processed", "0"),
            ("Ср. задержка", "avg_latency", "0.0 сек"),
            ("Обработано отзывов", "total_feedback_processed", "0"),
            ("Точность обучения", "model_accuracy", "0.0 %"),
            ("Уточняющих вопросов", "active_learning_questions", "0"),
            ("Скорость адаптации", "adaptation_rate", "0.0 %"),
        ]
        for i, (name, key, default) in enumerate(metrics):
            label_name = QLabel(name + ":")
            label_name.setStyleSheet("background: transparent;")
            label_value = QLabel(default)
            label_value.setStyleSheet("font-weight: bold; color: #2196F3; background: transparent;")
            metrics_layout.addWidget(label_name, i, 0)
            metrics_layout.addWidget(label_value, i, 1)
            self.metric_labels[key] = label_value
        layout.addWidget(metrics_group)

        actions_group = QGroupBox("🚀 Быстрые действия")
        actions_layout = QHBoxLayout(actions_group)
        retrain_btn = QPushButton("🎯 Дообучить LSTM")
        retrain_btn.setStyleSheet("background: #FF9800; color: white; padding: 8px; border-radius: 4px;")
        retrain_btn.clicked.connect(self.retrain_model)
        clear_cache_btn = QPushButton("🗑️ Очистить кэш Redis")
        clear_cache_btn.setStyleSheet("background: #f44336; color: white; padding: 8px; border-radius: 4px;")
        clear_cache_btn.clicked.connect(self.clear_cache)
        actions_layout.addWidget(retrain_btn)
        actions_layout.addWidget(clear_cache_btn)
        actions_layout.addStretch()
        layout.addWidget(actions_group)

        self.status_label = QLabel("✅ Все системы работают нормально")
        self.status_label.setStyleSheet("color: #4CAF50; font-weight: bold; padding: 8px; background: #E8F5E8; border-radius: 4px;")
        layout.addWidget(self.status_label)
        layout.addStretch()
        self.refresh_metrics()

    def setup_auto_refresh(self):
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_metrics)
        self.timer.start(30000)

    def refresh_metrics(self):
        m = mock_data.metrics
        lm = ml_system.get_learning_metrics()
        self.metric_labels["mae"].setText(f"{m['mae']:.1f} мкг/м³")
        self.metric_labels["availability"].setText(f"{m['availability']:.1f} %")
        self.metric_labels["false_alarms"].setText(f"{m['false_alarms']:.1f} %")
        self.metric_labels["active_sensors"].setText(str(m["active_sensors"]))
        self.metric_labels["measurements_processed"].setText(str(m["measurements_processed"]))
        self.metric_labels["avg_latency"].setText(m["avg_latency"])
        self.metric_labels["total_feedback_processed"].setText(str(lm["total_feedback_processed"]))
        self.metric_labels["model_accuracy"].setText(f"{lm['model_accuracy']:.1%}")
        self.metric_labels["active_learning_questions"].setText(str(lm["active_learning_questions"]))
        self.metric_labels["adaptation_rate"].setText(f"{lm['adaptation_rate']:.1%}")

    def retrain_model(self):
        self.status_label.setText("🔄 Модель LSTM дообучается...")
        QTimer.singleShot(2000, self.on_retrain_complete)

    def on_retrain_complete(self):
        mock_data.metrics["mae"] = 3.8
        mock_data.metrics["availability"] = 99.8
        mock_data.metrics["false_alarms"] = 8.5
        self.refresh_metrics()
        self.status_label.setText("✅ Модель дообучена, MAE улучшен до 3.8 мкг/м³")

    def clear_cache(self):
        self.status_label.setText("🗑️ Очистка кэша Redis...")
        QTimer.singleShot(1000, self.on_cache_cleared)

    def on_cache_cleared(self):
        self.status_label.setText("✅ Кэш Redis очищен, все системы работают нормально")
