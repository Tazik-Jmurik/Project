from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QGroupBox, QHeaderView, QDateEdit, QMessageBox,
                             QLineEdit, QFormLayout, QAbstractItemView, QDialog)
from PyQt5.QtCore import QDate
from database.db_manager import DBManager
from ui.dialogs import InvoicePrintDialog, QRScanDialog
from services.qr_service import QRService
from datetime import datetime


class DriverScreen(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.db = DBManager()
        self.qr_service = QRService()
        self._setup_ui()
        self._load_data()

    def _setup_ui(self):
        layout = QVBoxLayout()

        # ---- Section 1: Batch parcel registration ----
        reg_group = QGroupBox("1. Регистрация посылок, доставленных в локальный офис")
        reg_layout = QVBoxLayout()

        # Parcel entry form
        form_layout = QFormLayout()

        self.track_edit = QLineEdit()
        self.track_edit.setPlaceholderText("RU-**-*********")
        form_layout.addRow("Трек-номер:", self.track_edit)

        self.sender_name_edit = QLineEdit()
        form_layout.addRow("Отправитель:", self.sender_name_edit)

        self.sender_addr_edit = QLineEdit()
        form_layout.addRow("Адрес отправителя:", self.sender_addr_edit)

        self.recipient_name_edit = QLineEdit()
        form_layout.addRow("Получатель:", self.recipient_name_edit)

        self.recipient_addr_edit = QLineEdit()
        form_layout.addRow("Адрес получателя:", self.recipient_addr_edit)

        reg_layout.addLayout(form_layout)

        # Parcel list (batch)
        btn_row = QHBoxLayout()
        add_btn = QPushButton("Добавить в список")
        add_btn.clicked.connect(self._add_parcel_to_batch)
        btn_row.addWidget(add_btn)

        clear_btn = QPushButton("Очистить список")
        clear_btn.clicked.connect(self._clear_batch)
        btn_row.addWidget(clear_btn)

        reg_layout.addLayout(btn_row)

        # Batch table
        self.batch_table = QTableWidget()
        self.batch_table.setColumnCount(6)
        self.batch_table.setHorizontalHeaderLabels([
            "№", "Трек-номер", "Отправитель", "Адрес отпр.", 
            "Получатель", "Адрес пол."
        ])
        self.batch_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.batch_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.batch_table.setMaximumHeight(200)
        reg_layout.addWidget(self.batch_table)

        # Confirm button
        confirm_btn = QPushButton("Подтвердить доставку всех посылок из списка")
        confirm_btn.setMinimumHeight(35)
        confirm_btn.setStyleSheet("background-color: #4CAF50; color: white;")
        confirm_btn.clicked.connect(self._confirm_batch)
        reg_layout.addWidget(confirm_btn)

        reg_group.setLayout(reg_layout)
        layout.addWidget(reg_group)

        # ---- Section 2: View/Print delivery invoices ----
        invoice_group = QGroupBox("2. Просмотр и печать накладных на доставку")
        invoice_layout = QVBoxLayout()

        date_filter_row = QHBoxLayout()
        date_filter_row.addWidget(QLabel("Дата:"))
        self.delivery_date_filter = QDateEdit()
        self.delivery_date_filter.setDate(QDate.currentDate())
        self.delivery_date_filter.setCalendarPopup(True)
        date_filter_row.addWidget(self.delivery_date_filter)

        view_delivery_btn = QPushButton("Показать накладную на доставку")
        view_delivery_btn.clicked.connect(self._view_delivery_invoice)
        date_filter_row.addWidget(view_delivery_btn)

        invoice_layout.addLayout(date_filter_row)
        invoice_group.setLayout(invoice_layout)
        layout.addWidget(invoice_group)

        # ---- Section 3: View/Print return invoices ----
        return_group = QGroupBox("3. Просмотр и печать накладных на возврат")
        return_layout = QVBoxLayout()

        return_date_row = QHBoxLayout()
        return_date_row.addWidget(QLabel("Дата:"))
        self.return_date_filter = QDateEdit()
        self.return_date_filter.setDate(QDate.currentDate())
        self.return_date_filter.setCalendarPopup(True)
        return_date_row.addWidget(self.return_date_filter)

        view_return_btn = QPushButton("Показать накладную на возврат")
        view_return_btn.clicked.connect(self._view_return_invoice)
        return_date_row.addWidget(view_return_btn)

        return_layout.addLayout(return_date_row)
        return_group.setLayout(return_layout)
        layout.addWidget(return_group)

        # ---- Section 4: QR scan for return to sender ----
        qr_return_group = QGroupBox("4. Регистрация посылок для возврата отправителю (QR)")
        qr_return_layout = QVBoxLayout()

        scan_return_btn = QPushButton("Сканировать QR-коды для возврата")
        scan_return_btn.setMinimumHeight(35)
        scan_return_btn.clicked.connect(self._scan_return_qr)
        qr_return_layout.addWidget(scan_return_btn)

        qr_return_group.setLayout(qr_return_layout)
        layout.addWidget(qr_return_group)

        layout.addStretch()
        self.setLayout(layout)

        # Parcel batch storage
        self.batch_parcels = []

    def _load_data(self):
        """Initial data loading"""
        pass

    def _add_parcel_to_batch(self):
        track = self.track_edit.text().strip()
        sender_name = self.sender_name_edit.text().strip()
        sender_addr = self.sender_addr_edit.text().strip()
        recipient_name = self.recipient_name_edit.text().strip()
        recipient_addr = self.recipient_addr_edit.text().strip()

        # Validate required fields
        if not all([track, sender_name, sender_addr, recipient_name, recipient_addr]):
            QMessageBox.warning(self, "Ошибка", "Все поля должны быть заполнены")
            return

        # Validate track number format: RU-**-*********
        if not track.startswith("RU-") or len(track) < 5:
            QMessageBox.warning(self, "Ошибка", 
                "Неверный формат трек-номера. Ожидается: RU-**-*********")
            return

        # Check for duplicates in batch
        for p in self.batch_parcels:
            if p['track_number'] == track:
                QMessageBox.warning(self, "Ошибка", 
                    "Посылка с таким трек-номером уже добавлена в список")
                return

        parcel = {
            'track_number': track,
            'sender_name': sender_name,
            'sender_address': sender_addr,
            'recipient_name': recipient_name,
            'recipient_address': recipient_addr
        }

        self.batch_parcels.append(parcel)

        # Update table
        row = self.batch_table.rowCount()
        self.batch_table.insertRow(row)
        self.batch_table.setItem(row, 0, QTableWidgetItem(str(row + 1)))
        self.batch_table.setItem(row, 1, QTableWidgetItem(track))
        self.batch_table.setItem(row, 2, QTableWidgetItem(sender_name))
        self.batch_table.setItem(row, 3, QTableWidgetItem(sender_addr))
        self.batch_table.setItem(row, 4, QTableWidgetItem(recipient_name))
        self.batch_table.setItem(row, 5, QTableWidgetItem(recipient_addr))

        # Clear input fields
        self.track_edit.clear()
        self.sender_name_edit.clear()
        self.sender_addr_edit.clear()
        self.recipient_name_edit.clear()
        self.recipient_addr_edit.clear()

    def _clear_batch(self):
        self.batch_parcels = []
        self.batch_table.setRowCount(0)
        self.track_edit.clear()
        self.sender_name_edit.clear()
        self.sender_addr_edit.clear()
        self.recipient_name_edit.clear()
        self.recipient_addr_edit.clear()

    def _confirm_batch(self):
        if not self.batch_parcels:
            QMessageBox.warning(self, "Ошибка", "Список посылок пуст")
            return

        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Подтвердить доставку {len(self.batch_parcels)} посылок в локальный офис?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            try:
                added_ids = self.db.add_parcels_batch(self.batch_parcels, self.user['id'])
                QMessageBox.information(
                    self, "Готово",
                    f"Зарегистрировано {len(added_ids)} посылок.\n"
                    f"Статус: доставлена в локальный офис"
                )
                # Create invoice for this batch
                invoice_num = f"ДО-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
                invoice_id = self.db.create_invoice(
                    'delivery', invoice_num, datetime.now().strftime('%Y-%m-%d'), 
                    self.user['id']
                )
                for pid in added_ids:
                    self.db.add_parcel_to_invoice(invoice_id, pid)

                self._clear_batch()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка БД", str(e))

    def _view_delivery_invoice(self):
        date = self.delivery_date_filter.date().toString("yyyy-MM-dd")
        invoices = self.db.get_invoices_by_date('delivery', date)
        
        if not invoices:
            QMessageBox.information(self, "Информация", 
                f"Накладные на доставку за {date} не найдены")
            return

        # Show latest invoice for that date
        invoice = invoices[0]
        items = self.db.get_invoice_items(invoice['id'])
        
        info = {
            'invoice_number': f"Доставка №{invoice['invoice_number']}",
            'date': invoice['created_date']
        }
        
        dialog = InvoicePrintDialog(
            f"Накладная на доставку от {date}",
            items, info
        )
        dialog.exec_()

    def _view_return_invoice(self):
        date = self.return_date_filter.date().toString("yyyy-MM-dd")
        invoices = self.db.get_invoices_by_date('return_to_sender', date)
        
        if not invoices:
            invoices = self.db.get_invoices_by_date('return', date)
        
        if not invoices:
            QMessageBox.information(self, "Информация", 
                f"Накладные на возврат за {date} не найдены")
            return

        invoice = invoices[0]
        items = self.db.get_invoice_items(invoice['id'])
        
        info = {
            'invoice_number': f"Возврат №{invoice['invoice_number']}",
            'date': invoice['created_date']
        }
        
        dialog = InvoicePrintDialog(
            f"Накладная на возврат от {date}",
            items, info
        )
        dialog.exec_()

    def _scan_return_qr(self):
        """Scan QR codes for return to sender"""
        dialog = QRScanDialog("Сканирование QR-кодов для возврата отправителю")
        if dialog.exec_() == QDialog.Accepted:
            scanned_data = dialog.get_scanned_data()
            if not scanned_data:
                return

            # Extract track numbers from QR data
            track_numbers = []
            for data in scanned_data:
                if "TRACK:" in data:
                    parts = data.split('|')
                    for part in parts:
                        if part.startswith("TRACK:"):
                            track = part.replace("TRACK:", "")
                            track_numbers.append(track)
                            break

            if not track_numbers:
                QMessageBox.warning(self, "Ошибка", 
                    "Не удалось извлечь трек-номера из QR-кодов")
                return

            # Find parcels by track numbers
            parcels_found = []
            parcels_not_found = []
            for tn in track_numbers:
                p = self.db.get_parcel_by_track(tn)
                if p:
                    parcels_found.append(p)
                else:
                    parcels_not_found.append(tn)

            # Check against existing return invoice
            existing_return = self.db.get_latest_invoice('return_to_sender')
            
            msg = f"Найдено QR-кодов: {len(track_numbers)}\n"
            msg += f"Найдено в системе: {len(parcels_found)}\n"
            msg += f"Не найдено: {len(parcels_not_found)}\n\n"
            
            if parcels_not_found:
                msg += "Не найдены трек-номера:\n" + "\n".join(parcels_not_found) + "\n\n"
            
            msg += "Создать накладную на возврат и присвоить статус 'возвращена отправителю'?"

            reply = QMessageBox.question(self, "Подтверждение", msg,
                                        QMessageBox.Yes | QMessageBox.No)

            if reply == QMessageBox.Yes:
                # Create return invoice
                invoice_num = f"ВОЗ-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
                invoice_id = self.db.create_invoice(
                    'return_to_sender', invoice_num, 
                    datetime.now().strftime('%Y-%m-%d'), self.user['id']
                )

                # Update parcels status and add to invoice
                for p in parcels_found:
                    self.db.update_parcel_fields(p['id'], status='returned_to_sender')
                    self.db.add_parcel_to_invoice(invoice_id, p['id'])

                QMessageBox.information(
                    self, "Готово",
                    f"Создана накладная на возврат №{invoice_num}\n"
                    f"Посылки возвращены отправителю: {len(parcels_found)}"
                )

                # Show the invoice
                items = self.db.get_invoice_items(invoice_id)
                info = {
                    'invoice_number': f"Возврат отправителю №{invoice_num}",
                    'date': datetime.now().strftime('%Y-%m-%d')
                }
                dialog = InvoicePrintDialog(
                    "Накладная на возврат отправителю",
                    items, info
                )
                dialog.exec_()