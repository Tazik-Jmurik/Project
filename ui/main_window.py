import sys
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QPushButton, QMessageBox, QStackedWidget)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt

from database.db_manager import DBManager
from ui.driver_screen import DriverScreen
from ui.manager_screen import ManagerScreen
from ui.courier_screen import CourierScreen
from ui.login_widget import LoginWidget

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = DBManager()
        self.current_user = None
        self.setWindowTitle("Система управления доставкой")
        self.resize(1000, 800)

        self.stacked = QStackedWidget()
        self.setCentralWidget(self.stacked)

        self.login_page = LoginWidget()
        self.login_page.login_successful.connect(self._on_login_success)
        self.login_page.cancel.connect(self.close)

        self.app_page = QWidget()

        self.stacked.addWidget(self.login_page)   # индекс 0
        self.stacked.addWidget(self.app_page)     # индекс 1

        self.stacked.setCurrentIndex(0)

    def _on_login_success(self, user):
        self.current_user = user
        self._setup_app_page()
        self.stacked.setCurrentIndex(1)

    def _setup_app_page(self):
        self._clear_app_page()

        layout = self.app_page.layout()
        if layout is None:
            layout = QVBoxLayout(self.app_page)
            layout.setContentsMargins(0, 0, 0, 0)

        toolbar = QWidget()
        toolbar.setFixedHeight(50)
        toolbar_layout = QHBoxLayout(toolbar)

        role_title = {
            'driver': 'Панель водителя-экспедитора',
            'manager': 'Панель менеджера',
            'courier': 'Панель курьера'
        }.get(self.current_user['role'], 'Панель пользователя')

        header_label = QLabel(f"{role_title}: {self.current_user['full_name']}")

        header_font = QFont()
        header_font.setPointSize(14)
        header_font.setBold(True)
        
        header_label.setFont(header_font)

        toolbar_layout.addWidget(header_label)

        toolbar_layout.addStretch()

        logout_btn = QPushButton("Выйти")
        logout_btn.setFixedSize(100, 30)
        logout_btn.setStyleSheet("""
            QPushButton {
                background-color: red;
                color: white;
                padding: 5px 15px;
                border-radius: 3px;
            }
        """)
        logout_btn.clicked.connect(self._logout)
        toolbar_layout.addWidget(logout_btn)

        layout.addWidget(toolbar)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(10, 10, 10, 10)

        role = self.current_user['role']
        if role == 'driver':
            screen = DriverScreen(self.current_user)
        elif role == 'manager':
            screen = ManagerScreen(self.current_user)
        elif role == 'courier':
            screen = CourierScreen(self.current_user)
        else:
            screen = QLabel(f"Неизвестная роль: {role}")

        content_layout.addWidget(screen)
        layout.addWidget(content)

        self.statusBar().showMessage("Готов к работе")

    def _clear_app_page(self):
        layout = self.app_page.layout()
        if layout:
            while layout.count():
                child = layout.takeAt(0)
                if child.widget():
                    child.widget().deleteLater()

    def _logout(self):
        reply = QMessageBox.question(
            self, "Выход",
            "Вы уверены, что хотите выйти из системы?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self._clear_app_page()
            self.current_user = None
            self.login_page.reset()
            self.stacked.setCurrentIndex(0)
            self.statusBar().clearMessage()