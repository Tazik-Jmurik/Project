from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QGroupBox, QHeaderView, QDateEdit, QMessageBox,
                             QLineEdit, QFormLayout, QAbstractItemView, QSplitter,
                             QDialog, QComboBox)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont
from database.db_manager import DBManager
from ui.dialogs import (InvoicePrintDialog, QRGenerationDialog, 
                         ParcelEditDialog, QRScanDialog)
from services.qr_service import QRService
from datetime import datetime


class ManagerScreen(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.db = DBManager()
        self.qr_service = QRService()
        self._setup_ui()
        self._load_data()

    def _setup_ui(self):
        layout = QVBoxLayout()

        # ---- Section 1: View/Print delivery invoices ----
        inv_group = QGroupBox("1. Просмотр и печать накладных")
        inv_layout = QVBoxLayout()

        date_row1 = QHBoxLayout()
        date_row1.addWidget(QLabel("Дата:"))
        self.delivery_date_filter = QDateEdit()
        self.delivery_date_filter.setDate(QDate.currentDate())
        self.delivery_date_filter.setCalendarPopup(True)
        date_row1.addWidget(self.delivery_date_filter)

        view_del_btn = QPushButton("Накладная на доставку")
        view_del_btn.clicked.connect(self._view_delivery_invoice)
        date_row1.addWidget(view_del_btn)

        view_ret_btn = QPushButton("Накладная на возврат")
        view_ret_btn.clicked.connect(self._view_return_invoice)
        date_row1.addWidget(view_ret_btn)

        inv_layout.addLayout(date_row1)
        inv_group.setLayout(inv_layout)
        layout.addWidget(inv_group)

        # ---- Section 2: Accept parcels for delivery ----
        accept_group = QGroupBox("2. Прием посылок в доставку")
        accept_layout = QVBoxLayout()

        # Parcels awaiting verification
        accept_layout.addWidget(QLabel("Посылки со статусом 'доставлена в локальный офис':"))

        self.pending_table = QTableWidget()
        self.pending_table.setColumnCount(8)
        self.pending_table.setHorizontalHeaderLabels([
            "ID", "Трек-номер", "Отправитель", "Адрес отпр.",
            "Получатель", "Адрес пол.", "Дата доставки", "Статус"
        ])
        self.pending_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.pending_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.pending_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        accept_layout.addWidget(self.pending_table)

        # Action buttons
        accept_actions = QHBoxLayout()

        edit_btn = QPushButton("Редактировать выбранную")
        edit_btn.clicked.connect(self._edit_selected_pending)
        accept_actions.addWidget(edit_btn)

        mark_missing_btn = QPushButton("Отметить как 'посылка отсутствует'")
        mark_missing_btn.clicked.connect(self._mark_as_missing)
        accept_actions.addWidget(mark_missing_btn)

        accept_layout.addLayout(accept_actions)

        confirm_accept_btn = QPushButton("Подтвердить и подготовить к доставке")
        confirm_accept_btn.setMinimumHeight(35)
        confirm_accept_btn.setStyleSheet("background-color: #2196F3; color: white;")
        confirm_accept_btn.clicked.connect(self._confirm_accept_parcels)
        accept_layout.addWidget(confirm_accept_btn)

        accept_group.setLayout(accept_layout)
        layout.addWidget(accept_group)

        # ---- Section 3: Generate delivery list ----
        delivery_group = QGroupBox("3. Формирование перечня посылок для доставки курьером")
        delivery_layout = QVBoxLayout()

        info_row = QHBoxLayout()
        self.status_label = QLabel("Проверка условий...")
        info_row.addWidget(self.status_label)
        delivery_layout.addLayout(info_row)

        gen_delivery_btn = QPushButton("Сформировать список на завтра (30 посылок, FIFO)")
        gen_delivery_btn.setMinimumHeight(35)
        gen_delivery_btn.setStyleSheet("background-color: #FF9800; color: white;")
        gen_delivery_btn.clicked.connect(self._generate_delivery_list)
        delivery_layout.addWidget(gen_delivery_btn)

        show_delivery_btn = QPushButton("Показать последнюю накладную на доставку")
        show_delivery_btn.clicked.connect(self._show_latest_delivery_invoice)
        delivery_layout.addWidget(show_delivery_btn)

        delivery_group.setLayout(delivery_layout)
        layout.addWidget(delivery_group)

        # ---- Section 4: QR Generation ----
        qr_gen_group = QGroupBox("4. Генерация QR-кодов")
        qr_gen_layout = QVBoxLayout()

        gen_qr_btn = QPushButton("Сгенерировать QR-коды для принятых посылок")
        gen_qr_btn.setMinimumHeight(35)
        gen_qr_btn.clicked.connect(self._generate_qr_codes)
        qr_gen_layout.addWidget(gen_qr_btn)

        qr_gen_group.setLayout(qr_gen_layout)
        layout.addWidget(qr_gen_group)

        # ---- Section 5: QR registration for return to sender ----
        qr_return_group = QGroupBox("5. Регистрация посылок для возврата на центральный склад (QR)")
        qr_return_layout = QVBoxLayout()

        scan_return_btn = QPushButton("Сканировать QR и сформировать накладную на возврат")
        scan_return_btn.setMinimumHeight(35)
        scan_return_btn.clicked.connect(self._scan_return_qr)
        qr_return_layout.addWidget(scan_return_btn)

        qr_return_group.setLayout(qr_return_layout)
        layout.addWidget(qr_return_group)

        # Status bar
        layout.addStretch()
        self.setLayout(layout)

    def _load_data(self):
        self._refresh_pending_table()

    def _refresh_pending_table(self):
        """Refresh the table of parcels awaiting acceptance"""
        parcels = self.db.get_parcels_by_status('delivered_to_local_office')
        self.pending_table.setRowCount(0)
        
        for p in parcels:
            row = self.pending_table.rowCount()
            self.pending_table.insertRow(row)
            self.pending_table.setItem(row, 0, QTableWidgetItem(str(p['id'])))
            self.pending_table.setItem(row, 1, QTableWidgetItem(p['track_number']))
            self.pending_table.setItem(row, 2, QTableWidgetItem(p['sender_name']))
            self.pending_table.setItem(row, 3, QTableWidgetItem(p['sender_address']))
            self.pending_table.setItem(row, 4, QTableWidgetItem(p['recipient_name']))
            self.pending_table.setItem(row, 5, QTableWidgetItem(p['recipient_address']))
            self.pending_table.setItem(row, 6, QTableWidgetItem(p['local_office_delivery_date']))
            self.pending_table.setItem(row, 7, QTableWidgetItem("Ожидает проверки"))

    def _view_delivery_invoice(self):
        date = self.delivery_date_filter.date().toString("yyyy-MM-dd")
        invoices = self.db.get_invoices_by_date('delivery', date)
        
        if not invoices:
            QMessageBox.information(self, "Информация", 
                f"Накладные на доставку за {date} не найдены")
            return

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
        date = self.delivery_date_filter.date().toString("yyyy-MM-dd")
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

    def _edit_selected_pending(self):
        selected = self.pending_table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Ошибка", "Выберите посылку для редактирования")
            return
        
        row = selected[0].row()
        parcel_id = int(self.pending_table.item(row, 0).text())
        parcel = self.db.get_parcel_by_id(parcel_id)
        
        if not parcel:
            return

        dialog = ParcelEditDialog(parcel, "Редактирование посылки (Проверка менеджером)")
        if dialog.exec_() == QDialog.Accepted:
            result = dialog.get_result()
            if result:
                self.db.update_parcel_fields(parcel_id, **result)
                self._refresh_pending_table()
                QMessageBox.information(self, "Готово", "Данные посылки обновлены")

    def _mark_as_missing(self):
        selected = self.pending_table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Ошибка", "Выберите посылку")
            return
        
        row = selected[0].row()
        parcel_id = int(self.pending_table.item(row, 0).text())
        
        reply = QMessageBox.question(
            self, "Подтверждение",
            "Подтвердить, что посылка отсутствует?\n"
            "Статус будет изменён на 'ошибка. посылка отсутствует'",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.db.update_parcel_fields(parcel_id, status='error_missing')
            self._refresh_pending_table()
            QMessageBox.information(self, "Готово", 
                "Статус изменён на 'ошибка. посылка отсутствует'")

    def _confirm_accept_parcels(self):
        """Confirm all pending parcels and assign delivery numbers"""
        pending = self.db.get_parcels_by_status('delivered_to_local_office')
        
        if not pending:
            QMessageBox.warning(self, "Ошибка", "Нет посылок для подтверждения")
            return

        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Подтвердить и подготовить к доставке {len(pending)} посылок?\n"
            f"Каждой посылке будет присвоен уникальный номер доставки.",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply != QMessageBox.Yes:
            return

        today = datetime.now().strftime('%Y-%m-%d')
        
        for p in pending:
            delivery_number = self.db.get_next_delivery_number()
            self.db.update_parcel_status(
                p['id'], 'prepared_for_delivery',
                delivery_number=delivery_number,
                prepared_date=today
            )

        self._refresh_pending_table()
        
        # Show QR generation dialog
        prepared = self.db.get_parcels_by_status('prepared_for_delivery')
        qr_dialog = QRGenerationDialog(prepared)
        qr_dialog.exec_()
        
        QMessageBox.information(
            self, "Готово",
            f"{len(pending)} посылок подготовлено к доставке\n"
            f"Присвоены номера доставки"
        )

    def _generate_delivery_list(self):
        """Generate delivery list for tomorrow (FIFO, max 30 parcels)"""
        now = datetime.now()
        
        # Check time constraint: only after 17:00
        if now.hour < 17:
            QMessageBox.warning(self, "Ошибка",
                "Формирование списка возможно только после 17:00")
            return

        # Check no parcels with 'delivered_to_local_office' status
        if self.db.has_undelivered_to_local():
            QMessageBox.warning(self, "Ошибка",
                "Имеются необработанные посылки со статусом 'доставлена в локальный офис'.\n"
                "Сначала завершите приёмку посылок.")
            return

        # Get parcels for delivery (FIFO)
        delivery_parcels = self.db.get_parcels_for_delivery()
        
        if not delivery_parcels:
            QMessageBox.information(self, "Информация", 
                "Нет посылок для формирования списка доставки")
            return

        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Будет сформирован список из {len(delivery_parcels)} посылок для доставки.\n"
            f"Продолжить?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply != QMessageBox.Yes:
            return

        tomorrow = now.strftime('%Y-%m-%d')
        invoice_num = f"ДК-{now.strftime('%Y%m%d-%H%M%S')}"
        
        invoice_id = self.db.create_invoice(
            'delivery', invoice_num, tomorrow, self.user['id']
        )

        # Update status to 'in_delivery' and add to invoice
        for p in delivery_parcels:
            self.db.update_parcel_status(p['id'], 'in_delivery')
            self.db.add_parcel_to_invoice(invoice_id, p['id'])

        # Show the invoice
        items = self.db.get_invoice_items(invoice_id)
        info = {
            'invoice_number': f"Курьерская доставка №{invoice_num}",
            'date': tomorrow,
            'notes': f"Сформировано: {now.strftime('%d.%m.%Y %H:%M')}"
        }
        
        dialog = InvoicePrintDialog(
            f"Список доставки на {tomorrow}",
            items, info
        )
        dialog.exec_()

        QMessageBox.information(
            self, "Готово",
            f"Сформирован список доставки из {len(delivery_parcels)} посылок"
        )

    def _show_latest_delivery_invoice(self):
        invoice = self.db.get_latest_invoice('delivery')
        if not invoice:
            QMessageBox.information(self, "Информация", 
                "Нет созданных накладных на доставку")
            return

        items = self.db.get_invoice_items(invoice['id'])
        info = {
            'invoice_number': f"Доставка №{invoice['invoice_number']}",
            'date': invoice['created_date']
        }
        
        dialog = InvoicePrintDialog(
            f"Последняя накладная на доставку",
            items, info
        )
        dialog.exec_()

    def _generate_qr_codes(self):
        prepared = self.db.get_parcels_by_status('prepared_for_delivery')
        
        if not prepared:
            QMessageBox.warning(self, "Ошибка", 
                "Нет посылок со статусом 'подготовлено к доставке'")
            return

        dialog = QRGenerationDialog(prepared)
        dialog.exec_()

    def _scan_return_qr(self):
        """Scan QR codes and create return invoice"""
        dialog = QRScanDialog("Сканирование QR-кодов для возврата на центральный склад")
        if dialog.exec_() == QDialog.Accepted:
            scanned_data = dialog.get_scanned_data()
            if not scanned_data:
                return

            # Extract track numbers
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

            # Find parcels
            parcels_found = []
            parcels_not_found = []
            for tn in track_numbers:
                p = self.db.get_parcel_by_track(tn)
                if p:
                    parcels_found.append(p)
                else:
                    parcels_not_found.append(tn)

            # Check for existing return invoice
            existing = self.db.get_latest_invoice('return_to_sender')
            
            msg = f"Распознано QR-кодов: {len(track_numbers)}\n"
            msg += f"Посылок найдено в системе: {len(parcels_found)}\n"
            msg += f"Не найдено: {len(parcels_not_found)}\n\n"
            
            if parcels_not_found:
                msg += "Не найдены:\n" + "\n".join(parcels_not_found) + "\n\n"
            
            if existing:
                msg += f"Последняя накладная на возврат: {existing['invoice_number']} "
                msg += f"от {existing['created_date']}\n\n"
            
            msg += "Создать накладную на возврат?"

            reply = QMessageBox.question(self, "Подтверждение", msg,
                                        QMessageBox.Yes | QMessageBox.No)

            if reply == QMessageBox.Yes:
                invoice_num = f"ВОЗ-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
                invoice_id = self.db.create_invoice(
                    'return_to_sender', invoice_num,
                    datetime.now().strftime('%Y-%m-%d'), self.user['id']
                )

                for p in parcels_found:
                    self.db.add_parcel_to_invoice(invoice_id, p['id'])

                QMessageBox.information(
                    self, "Готово",
                    f"Создана накладная на возврат №{invoice_num}"
                )

                items = self.db.get_invoice_items(invoice_id)
                info = {
                    'invoice_number': f"Возврат №{invoice_num}",
                    'date': datetime.now().strftime('%Y-%m-%d')
                }
                dialog = InvoicePrintDialog(
                    "Накладная на возврат на центральный склад",
                    items, info
                )
                dialog.exec_()