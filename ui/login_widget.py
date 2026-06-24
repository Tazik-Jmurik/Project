from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QMessageBox, QGroupBox,
                             QFormLayout)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
from database.db_manager import DBManager

class LoginWidget(QWidget):
    login_successful = pyqtSignal(object)
    cancel = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.db = DBManager()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout()

        title = QLabel("Система управления доставкой")
        title.setAlignment(Qt.AlignCenter)
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        
        layout.addWidget(title)

        form_group = QGroupBox("Вход в систему")
        form_layout = QFormLayout()

        self.username_edit = QLineEdit()
        self.username_edit.setPlaceholderText("Введите имя пользователя")
        self.username_edit.setMinimumHeight(30)
        form_layout.addRow("Пользователь:", self.username_edit)

        self.password_edit = QLineEdit()
        self.password_edit.setPlaceholderText("Введите пароль")
        self.password_edit.setEchoMode(QLineEdit.Password)
        self.password_edit.setMinimumHeight(30)
        form_layout.addRow("Пароль:", self.password_edit)

        hint = QLabel("Тестовые учётные записи:\ndriver1 / manager1 / courier1\nПароль: 12345")
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet("color: gray;")

        form_layout.addRow(hint)

        form_group.setLayout(form_layout)

        layout.addWidget(form_group)

        layout.addSpacing(10)

        btn_layout = QHBoxLayout()
        self.login_btn = QPushButton("Войти")
        self.login_btn.setMinimumHeight(35)
        self.login_btn.clicked.connect(self._handle_login)
        btn_layout.addWidget(self.login_btn)

        self.cancel_btn = QPushButton("Отмена")
        self.cancel_btn.setMinimumHeight(35)
        self.cancel_btn.clicked.connect(self.cancel.emit)
        btn_layout.addWidget(self.cancel_btn)

        layout.addLayout(btn_layout)

        self.setLayout(layout)

        self.password_edit.returnPressed.connect(self._handle_login)

    def _handle_login(self):
        username = self.username_edit.text().strip()
        password = self.password_edit.text().strip()

        if not username or not password:
            QMessageBox.warning(self, "Ошибка", "Пожалуйста, заполните все поля")
            return

        user = self.db.authenticate(username, password)
        if user:
            self.login_successful.emit(user)
        else:
            QMessageBox.warning(self, "Ошибка", "Неверное имя пользователя или пароль")

    def reset(self):
        """Очищает поля ввода"""
        self.username_edit.clear()
        self.password_edit.clear()