from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QGroupBox, QHeaderView, QDateEdit, QMessageBox,
                             QLineEdit, QFormLayout, QAbstractItemView, 
                             QComboBox, QFileDialog, QDialog)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont
from database.db_manager import DBManager
from ui.dialogs import InvoicePrintDialog, QRScanDialog
from services.qr_service import QRService
from datetime import datetime
from PIL import Image


class CourierScreen(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.db = DBManager()
        self.qr_service = QRService()
        self._setup_ui()
        self._load_data()

    def _setup_ui(self):
        layout = QVBoxLayout()

        # ---- Section 1: View delivery invoice ----
        inv_group = QGroupBox("1. Просмотр накладной на доставку")
        inv_layout = QVBoxLayout()

        date_row = QHBoxLayout()
        date_row.addWidget(QLabel("Дата:"))
        self.invoice_date_filter = QDateEdit()
        self.invoice_date_filter.setDate(QDate.currentDate())
        self.invoice_date_filter.setCalendarPopup(True)
        date_row.addWidget(self.invoice_date_filter)

        view_btn = QPushButton("Показать накладную")
        view_btn.clicked.connect(self._view_invoice)
        date_row.addWidget(view_btn)

        inv_layout.addLayout(date_row)

        invoice_info = QLabel("По умолчанию отображается накладная на текущую дату.\n"
                              "Если накладная отсутствует, отображается последняя созданная.")
        invoice_info.setStyleSheet("color: gray; font-size: 10px;")
        invoice_info.setAlignment(Qt.AlignCenter)
        inv_layout.addWidget(invoice_info)

        inv_group.setLayout(inv_layout)
        layout.addWidget(inv_group)

        # ---- Section 2: Mark delivery attempt ----
        delivery_group = QGroupBox("2. Отметка попытки выдачи посылки")
        delivery_layout = QVBoxLayout()

        # Current delivery invoices
        delivery_layout.addWidget(QLabel("Посылки в доставке (на сегодня):"))

        self.delivery_table = QTableWidget()
        self.delivery_table.setColumnCount(7)
        self.delivery_table.setHorizontalHeaderLabels([
            "ID", "Трек-номер", "Отправитель", "Получатель",
            "Номер доставки", "Адрес пол.", "Статус"
        ])
        self.delivery_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.delivery_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.delivery_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        delivery_layout.addWidget(self.delivery_table)

        # Action buttons for delivery
        action_group = QGroupBox("Выберите действие для выбранной посылки:")
        action_layout = QVBoxLayout()

        self.delivered_btn = QPushButton("Выдано адресату (Статус: доставлено)")
        self.delivered_btn.setMinimumHeight(35)
        self.delivered_btn.setStyleSheet("background-color: #4CAF50; color: white;")
        self.delivered_btn.clicked.connect(self._mark_delivered)
        action_layout.addWidget(self.delivered_btn)

        self.failed_btn = QPushButton("Адресат недоступен (Статус: доставка не удалась)")
        self.failed_btn.setMinimumHeight(35)
        self.failed_btn.setStyleSheet("background-color: #f44336; color: white;")
        self.failed_btn.clicked.connect(self._mark_failed)
        action_layout.addWidget(self.failed_btn)

        # Reschedule
        reschedule_layout = QHBoxLayout()
        reschedule_layout.addWidget(QLabel("Перенести доставку на дату:"))
        self.reschedule_date = QDateEdit()
        self.reschedule_date.setDate(QDate.currentDate().addDays(1))
        self.reschedule_date.setCalendarPopup(True)
        reschedule_layout.addWidget(self.reschedule_date)

        self.reschedule_btn = QPushButton("Перенести по просьбе адресата")
        self.reschedule_btn.setMinimumHeight(35)
        self.reschedule_btn.setStyleSheet("background-color: #FF9800; color: white;")
        self.reschedule_btn.clicked.connect(self._reschedule_delivery)
        reschedule_layout.addWidget(self.reschedule_btn)

        action_layout.addLayout(reschedule_layout)
        action_group.setLayout(action_layout)
        delivery_layout.addWidget(action_group)

        delivery_group.setLayout(delivery_layout)
        layout.addWidget(delivery_group)

        # ---- Section 3: QR scan for delivery registration ----
        qr_scan_group = QGroupBox("3. Регистрация доставленных посылок (QR)")
        qr_scan_layout = QVBoxLayout()

        scan_row = QHBoxLayout()
        load_qr_btn = QPushButton("Загрузить изображение QR-кода")
        load_qr_btn.setMinimumHeight(35)
        load_qr_btn.clicked.connect(self._load_qr_image)
        scan_row.addWidget(load_qr_btn)

        scan_dir_btn = QPushButton("Сканировать из директории")
        scan_dir_btn.setMinimumHeight(35)
        scan_dir_btn.clicked.connect(self._scan_qr_directory)
        scan_row.addWidget(scan_dir_btn)

        qr_scan_layout.addLayout(scan_row)
        qr_scan_group.setLayout(qr_scan_layout)
        layout.addWidget(qr_scan_group)

        layout.addStretch()
        self.setLayout(layout)

    def _load_data(self):
        self._refresh_delivery_table()

    def _refresh_delivery_table(self):
        """Refresh the delivery parcels table"""
        today = datetime.now().strftime('%Y-%m-%d')
        
        # Find invoices for today
        invoices = self.db.get_invoices_by_date('delivery', today)
        
        self.delivery_table.setRowCount(0)
        parcels = []
        
        if invoices:
            # Get parcels from today's invoice
            invoice = invoices[0]
            parcels = self.db.get_invoice_items(invoice['id'])
        else:
            # Get latest invoice
            latest = self.db.get_latest_invoice('delivery')
            if latest:
                parcels = self.db.get_invoice_items(latest['id'])

        for p in parcels:
            row = self.delivery_table.rowCount()
            self.delivery_table.insertRow(row)
            self.delivery_table.setItem(row, 0, QTableWidgetItem(str(p['id'])))
            self.delivery_table.setItem(row, 1, QTableWidgetItem(p['track_number']))
            self.delivery_table.setItem(row, 2, QTableWidgetItem(p['sender_name']))
            self.delivery_table.setItem(row, 3, QTableWidgetItem(p['recipient_name']))
            self.delivery_table.setItem(row, 4, QTableWidgetItem(p.get('delivery_number', '') or ''))
            self.delivery_table.setItem(row, 5, QTableWidgetItem(p['recipient_address']))
            
            status_text = {
                'delivered_to_local_office': 'В офисе',
                'prepared_for_delivery': 'Готово',
                'in_delivery': 'В доставке',
                'delivered': 'Доставлено',
                'delivery_failed': 'Не удалась',
                'returned_to_sender': 'Возвращено',
                'error_missing': 'Ошибка'
            }.get(p['status'], p['status'])
            self.delivery_table.setItem(row, 6, QTableWidgetItem(status_text))

    def _view_invoice(self):
        date = self.invoice_date_filter.date().toString("yyyy-MM-dd")
        
        # Try to find invoice for selected date
        invoices = self.db.get_invoices_by_date('delivery', date)
        
        parcels = []
        info = {}
        
        if invoices:
            invoice = invoices[0]
            parcels = self.db.get_invoice_items(invoice['id'])
            info = {
                'invoice_number': f"Доставка №{invoice['invoice_number']}",
                'date': invoice['created_date']
            }
        else:
            # Try latest invoice
            latest = self.db.get_latest_invoice('delivery')
            if latest:
                parcels = self.db.get_invoice_items(latest['id'])
                info = {
                    'invoice_number': f"Доставка №{latest['invoice_number']}",
                    'date': latest['created_date']
                }
                info['notes'] = f"(Последняя доступная накладная, запрошена: {date})"

        if not parcels:
            QMessageBox.information(self, "Информация", 
                f"Накладные на доставку не найдены")
            return

        dialog = InvoicePrintDialog(f"Накладная на доставку", parcels, info)
        dialog.exec_()

    def _get_selected_parcel(self):
        """Get the currently selected parcel from the table"""
        selected = self.delivery_table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Ошибка", "Выберите посылку из таблицы")
            return None
        
        row = selected[0].row()
        parcel_id = int(self.delivery_table.item(row, 0).text())
        return self.db.get_parcel_by_id(parcel_id)

    def _mark_delivered(self):
        parcel = self._get_selected_parcel()
        if not parcel:
            return

        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Подтвердить выдачу посылки {parcel['track_number']}?\n"
            f"Статус будет изменён на 'доставлено'",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.db.update_parcel_fields(parcel['id'], status='delivered')
            self._refresh_delivery_table()
            QMessageBox.information(self, "Готово", 
                f"Посылка {parcel['track_number']} отмечена как доставленная")

    def _mark_failed(self):
        parcel = self._get_selected_parcel()
        if not parcel:
            return

        current_fail_count = parcel['delivery_fail_count'] or 0
        new_fail_count = current_fail_count + 1
        
        msg = f"Подтвердить, что посылка {parcel['track_number']} не доставлена?\n"
        msg += f"Адресат недоступен.\n"
        msg += f"Это {new_fail_count}-я попытка доставки."

        reply = QMessageBox.question(
            self, "Подтверждение", msg,
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            # If second failure, update the delivery date
            today = datetime.now().strftime('%Y-%m-%d')
            
            if new_fail_count >= 2:
                self.db.update_parcel_fields(
                    parcel['id'], 
                    status='delivery_failed',
                    delivery_fail_count=new_fail_count,
                    local_office_delivery_date=today  # Update delivery date
                )
            else:
                self.db.update_parcel_fields(
                    parcel['id'],
                    status='delivery_failed',
                    delivery_fail_count=new_fail_count
                )
            
            self._refresh_delivery_table()
            QMessageBox.information(self, "Готово", 
                f"Посылке {parcel['track_number']} присвоен статус 'доставка не удалась'")

    def _reschedule_delivery(self):
        parcel = self._get_selected_parcel()
        if not parcel:
            return

        new_date = self.reschedule_date.date().toString("yyyy-MM-dd")
        
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Перенести доставку посылки {parcel['track_number']}?\n"
            f"Новая дата: {new_date}\n"
            f"Адресат не может встретиться с курьером.",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.db.update_parcel_fields(
                parcel['id'],
                scheduled_delivery_date=new_date
            )
            
            # Create invoice for the new date
            now = datetime.now()
            invoice_num = f"ПЕР-{now.strftime('%Y%m%d-%H%M%S')}"
            invoice_id = self.db.create_invoice(
                'delivery', invoice_num, new_date, self.user['id']
            )
            self.db.add_parcel_to_invoice(invoice_id, parcel['id'], 
                                          "Перенесено с {0}".format(
                                              parcel.get('local_office_delivery_date', 'неизвестно')))

            self._refresh_delivery_table()
            QMessageBox.information(self, "Готово", 
                f"Доставка перенесена на {new_date}. Посылка добавлена в проект накладной.")

    def _load_qr_image(self):
        """Load a QR image file from disk"""
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Выберите изображение QR-кода",
            "", "Images (*.png *.jpg *.jpeg *.tiff *.tif *.bmp)"
        )
        
        if not filepath:
            return

        # Decode QR
        results = self.qr_service.decode_qr_from_image(filepath)
        if not results:
            QMessageBox.warning(self, "Ошибка", 
                "Не удалось распознать QR-код на изображении")
            return

        self._process_scan_results(results)

    def _scan_qr_directory(self):
        """Scan QR codes from a directory"""
        dialog = QRScanDialog("Сканирование QR-кодов для отметки доставки")
        if dialog.exec_() == QDialog.Accepted:
            scanned_data = dialog.get_scanned_data()
            if not scanned_data:
                return
            self._process_scan_results(scanned_data)

    def _process_scan_results(self, scanned_data):
        """Process decoded QR data to find and load parcel info"""
        for data in scanned_data:
            # Extract track number
            track = ""
            if "TRACK:" in data:
                parts = data.split('|')
                for part in parts:
                    if part.startswith("TRACK:"):
                        track = part.replace("TRACK:", "")
                        break

            if not track:
                continue

            parcel = self.db.get_parcel_by_track(track)
            if parcel:
                # Select this parcel in the table
                for row in range(self.delivery_table.rowCount()):
                    item = self.delivery_table.item(row, 1)  # Track column
                    if item and item.text() == track:
                        self.delivery_table.selectRow(row)
                        
                        QMessageBox.information(
                            self, "Посылка найдена",
                            f"Посылка {track} найдена и выделена в списке.\n"
                            f"Выберите действие для отметки доставки."
                        )
                        return
                
                # Parcel found but not in current delivery list
                QMessageBox.information(
                    self, "Посылка найдена",
                    f"Посылка {track} найдена в системе, но отсутствует\n"
                    f"в текущем списке доставки.\n"
                    f"Текущий статус: {parcel['status']}"
                )
            else:
                QMessageBox.warning(
                    self, "Не найдено",
                    f"Посылка с трек-номером {track} не найдена в системе"
                )