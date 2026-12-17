from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QStackedWidget, QLabel, QStatusBar, QSizePolicy
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction

from gui.screens import AirScreen, AirMapScreen, SettingsScreen, AdminScreen


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AirWatch AI — Воздух России")
        self.setGeometry(80, 60, 1320, 840)

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #f3f6fb;
                color: #1e293b;
                font-family: 'Segoe UI', Arial;
                font-size: 11pt;
            }
            QLabel {
                background-color: transparent;
                color: #1e293b;
            }
            QPushButton {
                color: #1e293b;
                background-color: #e2e8f0;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 8px 12px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #cbd5e1; }
            QComboBox {
                background: #ffffff;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 4px;
                color: #1e293b;
            }
        """)

        central = QWidget()
        central.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        self.nav_layout = QVBoxLayout()
        self.create_navigation()
        main_layout.addLayout(self.nav_layout, stretch=1)

        self.content_stack = QStackedWidget()
        self.content_stack.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        main_layout.addWidget(self.content_stack, stretch=4)

        self.air_screen = AirScreen()
        self.map_screen = AirMapScreen()
        self.settings_screen = SettingsScreen(on_save_callback=self.on_settings_saved)
        self.admin_screen = AdminScreen()

        self.content_stack.addWidget(self.air_screen)
        self.content_stack.addWidget(self.map_screen)
        self.content_stack.addWidget(self.settings_screen)
        self.content_stack.addWidget(self.admin_screen)

        self.create_menu()
        self.setStatusBar(QStatusBar())
        self.show_air_screen()

    def create_navigation(self):
        nav_label = QLabel("AirWatch AI")
        nav_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav_label.setStyleSheet("font-weight: bold; font-size: 14pt; margin: 10px; color: #0f172a; background: transparent;")
        self.nav_layout.addWidget(nav_label)

        self.air_btn = QPushButton("🏠 Воздух сейчас")
        self.map_btn = QPushButton("🗺️ Карта России")
        self.settings_btn = QPushButton("🎚️ Мои настройки")
        self.admin_btn = QPushButton("⚙️ Админка")

        for btn in (self.air_btn, self.map_btn, self.settings_btn, self.admin_btn):
            btn.setFixedHeight(42)
            btn.setStyleSheet("""
                QPushButton {
                    text-align: left; padding: 10px; border: 1px solid #cbd5e1;
                    background-color: #e2e8f0; border-radius: 6px; margin: 2px; color: #1e293b;
                }
                QPushButton:hover { background-color: #cbd5e1; }
            """)
            self.nav_layout.addWidget(btn)

        self.air_btn.clicked.connect(self.show_air_screen)
        self.map_btn.clicked.connect(self.show_map_screen)
        self.settings_btn.clicked.connect(self.show_settings_screen)
        self.admin_btn.clicked.connect(self.show_admin_screen)
        self.nav_layout.addStretch()

    def create_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("Файл")
        exit_action = QAction("Выход", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        view_menu = menubar.addMenu("Вид")
        for title, handler in [
            ("Воздух сейчас", self.show_air_screen),
            ("Карта России", self.show_map_screen),
            ("Мои настройки", self.show_settings_screen),
            ("Админка", self.show_admin_screen),
        ]:
            act = QAction(title, self)
            act.triggered.connect(handler)
            view_menu.addAction(act)

    def on_settings_saved(self):
        self.air_screen.update_thresholds_display()
        self.air_screen.refresh_view()
        self.map_screen.refresh_map()

    def show_air_screen(self):
        self.content_stack.setCurrentWidget(self.air_screen)
        self.air_screen.update_thresholds_display()
        self.air_screen.refresh_view()
        self.statusBar().showMessage("Главный экран: сводка по регионам")

    def show_map_screen(self):
        self.content_stack.setCurrentWidget(self.map_screen)
        self.map_screen.refresh_map()
        self.statusBar().showMessage("Интерактивная карта качества воздуха в России")

    def show_settings_screen(self):
        self.content_stack.setCurrentWidget(self.settings_screen)
        self.statusBar().showMessage("Настройки порогов и чувствительности")

    def show_admin_screen(self):
        self.content_stack.setCurrentWidget(self.admin_screen)
        self.statusBar().showMessage("Административная панель и диагностика")
