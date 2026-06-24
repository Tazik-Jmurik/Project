import os
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QFileDialog, QMessageBox, QHeaderView, QTextEdit,
                             QDateEdit, QComboBox, QLineEdit, QGroupBox, QFormLayout,
                             QDialogButtonBox, QCheckBox, QSplitter, QAbstractItemView)
from PyQt5.QtCore import Qt, QDate, QTimer
from PyQt5.QtGui import QFont, QPixmap, QImage
from PyQt5.QtPrintSupport import QPrintDialog, QPrinter, QPrintPreviewDialog
from database.db_manager import DBManager
from services.qr_service import QRService
from datetime import datetime
import tempfile


class InvoicePrintDialog(QDialog):
    """Dialog for viewing and printing invoices"""
    def __init__(self, title, parcels, invoice_info=None):
        super().__init__()
        self.parcels = parcels
        self.invoice_info = invoice_info or {}
        self.setWindowTitle(title)
        self.resize(900, 600)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout()

        # Invoice header
        header_text = f"Накладная: {self.invoice_info.get('invoice_number', '')}"
        if self.invoice_info.get('date'):
            header_text += f" от {self.invoice_info['date']}"
        
        header = QLabel(header_text)
        header_font = QFont()
        header_font.setPointSize(14)
        header_font.setBold(True)
        header.setFont(header_font)
        layout.addWidget(header)

        if self.invoice_info.get('notes'):
            notes = QLabel(self.invoice_info['notes'])
            layout.addWidget(notes)

        layout.addSpacing(10)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "№", "Трек-номер", "Отправитель", "Получатель", 
            "Статус", "Номер доставки", "Примечание"
        ])
        
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)

        self._populate_table()
        layout.addWidget(self.table)

        # Buttons
        btn_layout = QHBoxLayout()

        print_btn = QPushButton("Печать")
        print_btn.setMinimumHeight(35)
        print_btn.clicked.connect(self._print_invoice)
        btn_layout.addWidget(print_btn)

        export_pdf_btn = QPushButton("Экспорт в PDF")
        export_pdf_btn.setMinimumHeight(35)
        export_pdf_btn.clicked.connect(self._export_pdf)
        btn_layout.addWidget(export_pdf_btn)

        close_btn = QPushButton("Закрыть")
        close_btn.setMinimumHeight(35)
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def _populate_table(self):
        self.table.setRowCount(len(self.parcels))
        for i, p in enumerate(self.parcels):
            self.table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self.table.setItem(i, 1, QTableWidgetItem(p['track_number']))
            self.table.setItem(i, 2, QTableWidgetItem(p['sender_name']))
            self.table.setItem(i, 3, QTableWidgetItem(p['recipient_name']))
            
            status_text = {
                'delivered_to_local_office': 'Доставлена в офис',
                'prepared_for_delivery': 'Подготовлено к доставке',
                'in_delivery': 'В доставке',
                'delivered': 'Доставлено',
                'delivery_failed': 'Доставка не удалась',
                'returned_to_sender': 'Возвращено отправителю',
                'error_missing': 'Ошибка. Посылка отсутствует'
            }.get(p['status'], p['status'])
            
            self.table.setItem(i, 4, QTableWidgetItem(status_text))
            self.table.setItem(i, 5, QTableWidgetItem(p.get('delivery_number', '') or ''))
            
            notes = ''
            if 'item_notes' in p and p['item_notes']:
                notes = p['item_notes']
            self.table.setItem(i, 6, QTableWidgetItem(notes))

    def _print_invoice(self):
        printer = QPrinter(QPrinter.HighResolution)
        dialog = QPrintDialog(printer, self)
        if dialog.exec_() == QDialog.Accepted:
            self._render_to_printer(printer)

    def _render_to_printer(self, printer):
        from PyQt5.QtGui import QPainter, QTextDocument
        doc = QTextDocument()
        html = self._generate_html()
        doc.setHtml(html)
        doc.print_(printer)

    def _export_pdf(self):
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Сохранить как PDF", "", "PDF Files (*.pdf)"
        )
        if filepath:
            printer = QPrinter(QPrinter.HighResolution)
            printer.setOutputFormat(QPrinter.PdfFormat)
            printer.setOutputFileName(filepath)
            self._render_to_printer(printer)
            QMessageBox.information(self, "Готово", f"PDF сохранён: {filepath}")

    def _generate_html(self):
        status_map = {
            'delivered_to_local_office': 'Доставлена в офис',
            'prepared_for_delivery': 'Подготовлено к доставке',
            'in_delivery': 'В доставке',
            'delivered': 'Доставлено',
            'delivery_failed': 'Доставка не удалась',
            'returned_to_sender': 'Возвращено отправителю',
            'error_missing': 'Ошибка. Посылка отсутствует'
        }

        rows = ""
        for i, p in enumerate(self.parcels):
            rows += f"""<tr>
                <td>{i+1}</td>
                <td>{p['track_number']}</td>
                <td>{p['sender_name']}</td>
                <td>{p['recipient_name']}</td>
                <td>{status_map.get(p['status'], p['status'])}</td>
                <td>{p.get('delivery_number', '') or ''}</td>
            </tr>"""

        invoice_num = self.invoice_info.get('invoice_number', '')
        invoice_date = self.invoice_info.get('date', '')

        return f"""<html>
        <head><meta charset="utf-8"></head>
        <body>
            <h2>Накладная {invoice_num} от {invoice_date}</h2>
            <table border="1" cellpadding="5" cellspacing="0" width="100%">
                <tr style="background-color: #f0f0f0;">
                    <th>№</th><th>Трек-номер</th><th>Отправитель</th>
                    <th>Получатель</th><th>Статус</th><th>Номер доставки</th>
                </tr>
                {rows}
            </table>
            <p><em>Дата печати: {datetime.now().strftime('%d.%m.%Y %H:%M')}</em></p>
        </body></html>"""


class QRGenerationDialog(QDialog):
    """Dialog for generating QR codes for prepared parcels"""
    def __init__(self, parcels):
        super().__init__()
        self.parcels = parcels
        self.setWindowTitle("Генерация QR-кодов")
        self.resize(500, 400)
        self.qr_service = QRService()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout()

        info = QLabel(f"Сгенерировать QR-коды для {len(self.parcels)} посылок")
        info_font = QFont()
        info_font.setPointSize(12)
        info.setFont(info_font)
        layout.addWidget(info)

        layout.addSpacing(10)

        # Options
        options_group = QGroupBox("Способ выгрузки")
        options_layout = QVBoxLayout()

        self.export_dir_radio = QCheckBox("Выгрузить в директорию")
        self.export_dir_radio.setChecked(True)
        options_layout.addWidget(self.export_dir_radio)

        dir_layout = QHBoxLayout()
        self.dir_path_edit = QLineEdit()
        self.dir_path_edit.setPlaceholderText("Выберите директорию для сохранения...")
        dir_layout.addWidget(self.dir_path_edit)

        browse_btn = QPushButton("Обзор...")
        browse_btn.clicked.connect(self._browse_dir)
        dir_layout.addWidget(browse_btn)

        options_layout.addLayout(dir_layout)

        self.print_radio = QCheckBox("Отправить на печать")
        options_layout.addWidget(self.print_radio)

        options_group.setLayout(options_layout)
        layout.addWidget(options_group)

        layout.addSpacing(10)

        # Preview area
        preview_group = QGroupBox("Предпросмотр (первый QR)")
        preview_layout = QVBoxLayout()
        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumHeight(150)
        preview_layout.addWidget(self.preview_label)
        preview_group.setLayout(preview_layout)
        layout.addWidget(preview_group)

        # Buttons
        btn_layout = QHBoxLayout()
        generate_btn = QPushButton("Сгенерировать")
        generate_btn.setMinimumHeight(35)
        generate_btn.clicked.connect(self._generate)
        btn_layout.addWidget(generate_btn)

        close_btn = QPushButton("Закрыть")
        close_btn.setMinimumHeight(35)
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

        # Show preview of first QR
        if self.parcels:
            self._show_preview(self.parcels[0])

    def _browse_dir(self):
        directory = QFileDialog.getExistingDirectory(self, "Выберите директорию")
        if directory:
            self.dir_path_edit.setText(directory)

    def _show_preview(self, parcel):
        try:
            data = self.qr_service.get_qr_data_from_parcel(parcel)
            img = self.qr_service.generate_qr_bytes(data)
            
            # Convert PIL to QPixmap
            img_temp = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
            img.save(img_temp.name)
            pixmap = QPixmap(img_temp.name)
            self.preview_label.setPixmap(pixmap.scaled(150, 150, Qt.KeepAspectRatio))
            os.unlink(img_temp.name)
        except Exception as e:
            self.preview_label.setText(f"Ошибка предпросмотра: {e}")

    def _generate(self):
        export_dir = self.export_dir_radio.isChecked()
        print_qr = self.print_radio.isChecked()

        if export_dir:
            dir_path = self.dir_path_edit.text().strip()
            if not dir_path:
                QMessageBox.warning(self, "Ошибка", "Укажите директорию для сохранения")
                return

        generated_files = []
        for p in self.parcels:
            data = self.qr_service.get_qr_data_from_parcel(p)
            track = p['track_number']
            
            if export_dir:
                filename = f"{track}.png"
                filepath = self.qr_service.generate_qr(data, dir_path, filename)
                generated_files.append(filepath)
            
            if print_qr:
                img = self.qr_service.generate_qr_bytes(data)
                # Save temp and print
                img_temp = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
                img.save(img_temp.name)
                self._print_single_qr(img_temp.name)
                os.unlink(img_temp.name)

        if export_dir:
            QMessageBox.information(
                self, "Готово", 
                f"Сгенерировано {len(generated_files)} QR-кодов\n"
                f"Директория: {dir_path}"
            )

        self.accept()

    def _print_single_qr(self, image_path):
        printer = QPrinter(QPrinter.HighResolution)
        dialog = QPrintDialog(printer, self)
        if dialog.exec_() == QDialog.Accepted:
            from PyQt5.QtGui import QPainter
            painter = QPainter(printer)
            pixmap = QPixmap(image_path)
            rect = painter.viewport()
            scaled = pixmap.scaled(rect.size(), Qt.KeepAspectRatio)
            painter.drawPixmap(rect, scaled)
            painter.end()


class ParcelEditDialog(QDialog):
    """Dialog for editing parcel details"""
    def __init__(self, parcel, title="Редактирование посылки"):
        super().__init__()
        self.parcel = parcel
        self.setWindowTitle(title)
        self.setFixedSize(500, 400)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout()

        form_group = QGroupBox("Данные посылки")
        form_layout = QFormLayout()

        self.track_edit = QLineEdit(self.parcel['track_number'])
        self.track_edit.setMinimumHeight(28)
        form_layout.addRow("Трек-номер:", self.track_edit)

        self.sender_name_edit = QLineEdit(self.parcel['sender_name'])
        self.sender_name_edit.setMinimumHeight(28)
        form_layout.addRow("Отправитель:", self.sender_name_edit)

        self.sender_addr_edit = QLineEdit(self.parcel['sender_address'])
        self.sender_addr_edit.setMinimumHeight(28)
        form_layout.addRow("Адрес отправителя:", self.sender_addr_edit)

        self.recipient_name_edit = QLineEdit(self.parcel['recipient_name'])
        self.recipient_name_edit.setMinimumHeight(28)
        form_layout.addRow("Получатель:", self.recipient_name_edit)

        self.recipient_addr_edit = QLineEdit(self.parcel['recipient_address'])
        self.recipient_addr_edit.setMinimumHeight(28)
        form_layout.addRow("Адрес получателя:", self.recipient_addr_edit)

        form_group.setLayout(form_layout)
        layout.addWidget(form_group)

        # Status (read-only display)
        status_info = QLabel(f"Текущий статус: {self.parcel['status']}")
        layout.addWidget(status_info)

        # Buttons
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Сохранить")
        save_btn.setMinimumHeight(35)
        save_btn.clicked.connect(self._save)
        btn_layout.addWidget(save_btn)

        cancel_btn = QPushButton("Отмена")
        cancel_btn.setMinimumHeight(35)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def _save(self):
        self.result_data = {
            'track_number': self.track_edit.text().strip(),
            'sender_name': self.sender_name_edit.text().strip(),
            'sender_address': self.sender_addr_edit.text().strip(),
            'recipient_name': self.recipient_name_edit.text().strip(),
            'recipient_address': self.recipient_addr_edit.text().strip(),
        }
        self.accept()

    def get_result(self):
        return getattr(self, 'result_data', None)


class QRScanDialog(QDialog):
    """Dialog for scanning QR codes from a directory"""
    def __init__(self, title="Сканирование QR-кодов"):
        super().__init__()
        self.setWindowTitle(title)
        self.resize(600, 400)
        self.qr_service = QRService()
        self.scanned_data = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout()

        # Source directory selection
        dir_group = QGroupBox("Источник изображений")
        dir_layout = QHBoxLayout()

        self.dir_path_edit = QLineEdit()
        self.dir_path_edit.setPlaceholderText("Выберите директорию с QR-кодами...")
        dir_layout.addWidget(self.dir_path_edit)

        browse_btn = QPushButton("Обзор...")
        browse_btn.clicked.connect(self._browse_dir)
        dir_layout.addWidget(browse_btn)

        scan_btn = QPushButton("Сканировать")
        scan_btn.clicked.connect(self._scan)
        dir_layout.addWidget(scan_btn)

        dir_group.setLayout(dir_layout)
        layout.addWidget(dir_group)

        # Results table
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(3)
        self.results_table.setHorizontalHeaderLabels(["Файл", "Распознанные данные", "Трек-номер"])
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.results_table)

        # Buttons
        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("OK")
        ok_btn.setMinimumHeight(35)
        ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(ok_btn)

        cancel_btn = QPushButton("Отмена")
        cancel_btn.setMinimumHeight(35)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def _browse_dir(self):
        directory = QFileDialog.getExistingDirectory(self, "Выберите директорию с QR-кодами")
        if directory:
            self.dir_path_edit.setText(directory)

    def _scan(self):
        dir_path = self.dir_path_edit.text().strip()
        if not dir_path:
            QMessageBox.warning(self, "Ошибка", "Укажите директорию")
            return

        results = self.qr_service.decode_qr_from_directory(dir_path)
        if not results:
            QMessageBox.information(self, "Результат", "QR-коды не найдены")
            return

        self.scanned_data = []
        self.results_table.setRowCount(0)
        
        for filename, data_list in results.items():
            for data in data_list:
                self.scanned_data.append(data)
                row = self.results_table.rowCount()
                self.results_table.insertRow(row)
                self.results_table.setItem(row, 0, QTableWidgetItem(filename))
                self.results_table.setItem(row, 1, QTableWidgetItem(data))
                
                # Extract track number from QR data
                track = ""
                if "TRACK:" in data:
                    parts = data.split('|')
                    for part in parts:
                        if part.startswith("TRACK:"):
                            track = part.replace("TRACK:", "")
                            break
                self.results_table.setItem(row, 2, QTableWidgetItem(track))

        QMessageBox.information(
            self, "Результат", 
            f"Найдено {len(self.scanned_data)} QR-кодов в {len(results)} файлах"
        )

    def get_scanned_data(self):
        return self.scanned_data