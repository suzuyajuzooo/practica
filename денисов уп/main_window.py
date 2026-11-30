# main_window.py
import sys
import pandas as pd
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QTableWidget, QTableWidgetItem, QPushButton, QLabel, QLineEdit, 
    QComboBox, QMessageBox, QTabWidget, QFileDialog, QFormLayout, QTextEdit
)
import psycopg2
from psycopg2.extras import RealDictCursor

from config import DB_CONFIG
from db_module import AutoServiceDB
from print_module import ReportGenerator

class AutoServiceApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Запись клиентов автосервиса (Полная модульная версия)")
        self.resize(1150, 700)
        
        self.db = AutoServiceDB()
        self.reporter = ReportGenerator()
        
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        
        self.init_orders_tab()
        self.init_clients_tab()
        self.init_admin_tab()
        
        self.load_orders()
        self.load_clients()

    # ==========================================
    # ВКЛАДКА 1: ЗАКАЗ-НАРЯДЫ + ВСЕ ЭКСПОРТЫ
    # ==========================================
    def init_orders_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        
        top_layout = QHBoxLayout()
        top_layout.addWidget(QLabel("Фильтр по статусу:"))
        self.status_filter = QComboBox()
        self.status_filter.addItems(["Все", "В обработке", "В работе", "Выполнен", "Оплачен"])
        self.status_filter.currentTextChanged.connect(self.load_orders)
        top_layout.addWidget(self.status_filter)
        
        btn_refresh = QPushButton("Обновить")
        btn_refresh.clicked.connect(self.load_orders)
        top_layout.addWidget(btn_refresh)
        top_layout.addStretch()
        layout.addLayout(top_layout)
        
        self.orders_table = QTableWidget()
        self.orders_table.setColumnCount(6)
        self.orders_table.setHorizontalHeaderLabels(["ID", "Клиент", "Автомобиль", "Описание работ", "Сумма (руб)", "Статус"])
        self.orders_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self.orders_table)
        
        doc_layout = QHBoxLayout()
        btn_docx = QPushButton("Печать Заказ-наряда (.docx)")
        btn_docx.clicked.connect(self.export_docx)
        
        btn_xlsx = QPushButton("Журнал работ (.xlsx)")
        btn_xlsx.clicked.connect(self.export_xlsx_journal)
        
        btn_pdf = QPushButton("Скачать Счет (.pdf)")
        btn_pdf.clicked.connect(self.export_pdf)
        
        doc_layout.addWidget(btn_docx)
        doc_layout.addWidget(btn_xlsx)
        doc_layout.addWidget(btn_pdf)
        layout.addLayout(doc_layout)
        
        widget.setLayout(layout)
        self.tabs.addTab(widget, "📋 Заказ-наряды")

    def load_orders(self):
        try:
            self.current_orders_raw = self.db.load_orders_from_db(self.status_filter.currentText())
            self.orders_table.setRowCount(0)
            for i, row in enumerate(self.current_orders_raw):
                self.orders_table.insertRow(i)
                self.orders_table.setItem(i, 0, QTableWidgetItem(str(row['id'])))
                self.orders_table.setItem(i, 1, QTableWidgetItem(row['full_name']))
                self.orders_table.setItem(i, 2, QTableWidgetItem(row['car_info']))
                self.orders_table.setItem(i, 3, QTableWidgetItem(row['description']))
                self.orders_table.setItem(i, 4, QTableWidgetItem(str(row['total_cost'])))
                self.orders_table.setItem(i, 5, QTableWidgetItem(row['status']))
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    # ==========================================
    # ВКЛАДКА 2: РЕГИСТРАЦИЯ + ДОБАВЛЕНИЕ ЗАКАЗОВ
    # ==========================================
    def init_clients_tab(self):
        widget = QWidget()
        main_layout = QHBoxLayout()
        
        left_layout = QVBoxLayout()
        form_widget = QWidget()
        form_layout = QFormLayout()
        form_layout.addRow(QLabel("<h3>Шаг 1: Клиент и автомобиль</h3>"))
        
        self.input_name = QLineEdit()
        self.input_phone = QLineEdit()
        form_layout.addRow("ФИО Клиента:", self.input_name)
        form_layout.addRow("Телефон:", self.input_phone)
        
        self.input_brand = QLineEdit()
        self.input_model = QLineEdit()
        self.input_plate = QLineEdit()
        form_layout.addRow("Марка авто:", self.input_brand)
        form_layout.addRow("Модель авто:", self.input_model)
        form_layout.addRow("Гос. номер:", self.input_plate)
        
        btn_save = QPushButton("Зарегистрировать владельца")
        btn_save.clicked.connect(self.register_client)
        form_layout.addRow(btn_save)
        form_widget.setLayout(form_layout)
        left_layout.addWidget(form_widget)
        
        # ДОБАВЛЕНИЕ ЗАКАЗ-НАРЯДА СНОВА ТУТ
        order_widget = QWidget()
        order_layout = QFormLayout()
        order_layout.addRow(QLabel("<h3>Шаг 2: Создать заказ-наряд</h3>"))
        
        self.input_desc = QTextEdit()
        self.input_desc.setMaximumHeight(60)
        self.input_cost = QLineEdit()
        order_layout.addRow("Описание неисправностей:", self.input_desc)
        order_layout.addRow("Стоимость:", self.input_cost)
        
        btn_order = QPushButton("Создать заказ-наряд")
        btn_order.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold;")
        btn_order.clicked.connect(self.create_order)
        order_layout.addRow(btn_order)
        order_widget.setLayout(order_layout)
        left_layout.addWidget(order_widget)
        
        main_layout.addLayout(left_layout, stretch=1)
        
        self.clients_table = QTableWidget()
        self.clients_table.setColumnCount(5)
        self.clients_table.setHorizontalHeaderLabels(["ID Авто", "Владелец", "Телефон", "Машина", "Гос. номер"])
        self.clients_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        main_layout.addWidget(self.clients_table, stretch=2)
        
        widget.setLayout(main_layout)
        self.tabs.addTab(widget, "👤 Клиенты и Авто")

    def load_clients(self):
        try:
            with psycopg2.connect(**DB_CONFIG) as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("""
                        SELECT c.id as car_id, cl.full_name, cl.phone, 
                               CONCAT(c.brand, ' ', c.model) as car_model, c.license_plate 
                        FROM cars c JOIN clients cl ON c.client_id = cl.id ORDER BY c.id DESC
                    """)
                    rows = cursor.fetchall()
                    self.clients_table.setRowCount(0)
                    for i, row in enumerate(rows):
                        self.clients_table.insertRow(i)
                        self.clients_table.setItem(i, 0, QTableWidgetItem(str(row['car_id'])))
                        self.clients_table.setItem(i, 1, QTableWidgetItem(row['full_name']))
                        self.clients_table.setItem(i, 2, QTableWidgetItem(row['phone']))
                        self.clients_table.setItem(i, 3, QTableWidgetItem(row['car_model']))
                        self.clients_table.setItem(i, 4, QTableWidgetItem(row['license_plate']))
        except Exception as e:
            print(e)

    def register_client(self):
        if not self.input_name.text() or not self.input_plate.text():
            QMessageBox.warning(self, "Ошибка", "Заполните обязательные поля!")
            return
        try:
            self.db.add_client_and_car_db(
                self.input_name.text(), self.input_phone.text(),
                self.input_brand.text(), self.input_model.text(), self.input_plate.text()
            )
            QMessageBox.information(self, "Успех", "Запись добавлена!")
            self.load_clients()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def create_order(self):
        selected = self.clients_table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Внимание", "Выберите автомобиль в таблице справа!")
            return
        car_id = self.clients_table.item(selected, 0).text()
        desc = self.input_desc.toPlainText().strip()
        cost = self.input_cost.text().strip()
        
        if not desc or not cost:
            QMessageBox.warning(self, "Ошибка", "Заполните описание и стоимость!")
            return
        try:
            self.db.create_order_db(car_id, desc, float(cost))
            QMessageBox.information(self, "Успех", "Заказ-наряд создан!")
            self.input_desc.clear()
            self.input_cost.clear()
            self.tabs.setCurrentIndex(0)
            self.load_orders()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    # ==========================================
    # ВКЛАДКА 3: АДМИНИСТРАТИВНЫЙ ИМПОРТ ИЗ EXCEL
    # ==========================================
    def init_admin_tab(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.addWidget(QLabel("<h2>Управление справочниками</h2>"))
        
        btn_import = QPushButton("Импортировать каталог услуг (.xlsx)")
        btn_import.setStyleSheet("background-color: #4CAF50; color: white; padding: 10px; font-weight: bold;")
        btn_import.clicked.connect(self.import_prices)
        layout.addWidget(btn_import)
        
        layout.addStretch()
        widget.setLayout(layout)
        self.tabs.addTab(widget, "⚙️ Администрирование")

    def import_prices(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Открыть прейскурант", "", "Excel (*.xlsx)")
        if not file_path: return
        try:
            df = pd.read_excel(file_path)
            services = []
            for _, row in df.iterrows():
                services.append({
                    'code': str(row['Код услуги']),
                    'name': str(row['Наименование услуги']),
                    'price': float(row['Стоимость'])
                })
            self.db.import_services_batch(services)
            QMessageBox.information(self, "Успех", f"Прейскурант обновлен! Услуг: {len(services)}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка импорта", str(e))

    # ==========================================
    # МЕТОДЫ ЭКСПОРТА ДОКУМЕНТОВ
    # ==========================================
    def export_docx(self):
        selected = self.orders_table.currentRow()
        if selected < 0: return
        file_path, _ = QFileDialog.getSaveFileName(self, "Сохранить", "Заказ.docx", "Word (*.docx)")
        if file_path:
            self.reporter.save_docx_invoice(
                self.orders_table.item(selected, 0).text(), self.orders_table.item(selected, 1).text(),
                self.orders_table.item(selected, 2).text(), self.orders_table.item(selected, 3).text(),
                self.orders_table.item(selected, 4).text(), file_path
            )
            QMessageBox.information(self, "ОК", "Заказ-наряд сохранен!")

    def export_xlsx_journal(self):
        if not hasattr(self, 'current_orders_raw') or not self.current_orders_raw:
            QMessageBox.warning(self, "Внимание", "Нет данных для выгрузки!")
            return
        file_path, _ = QFileDialog.getSaveFileName(self, "Сохранить журнал", "Журнал_работ.xlsx", "Excel (*.xlsx)")
        if file_path:
            try:
                self.reporter.save_xlsx_journal(self.current_orders_raw, file_path)
                QMessageBox.information(self, "ОК", "Журнал выполненных работ выгружен!")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", str(e))

    def export_pdf(self):
        selected = self.orders_table.currentRow()
        if selected < 0: return
        file_path, _ = QFileDialog.getSaveFileName(self, "Сохранить", "Счет.pdf", "PDF (*.pdf)")
        if file_path:
            self.reporter.save_pdf_bill(
                self.orders_table.item(selected, 0).text(), self.orders_table.item(selected, 1).text(),
                self.orders_table.item(selected, 2).text(), self.orders_table.item(selected, 3).text(),
                self.orders_table.item(selected, 4).text(), file_path
            )
            QMessageBox.information(self, "ОК", "PDF-счет сохранен!")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AutoServiceApp()
    window.show()
    sys.exit(app.exec())
