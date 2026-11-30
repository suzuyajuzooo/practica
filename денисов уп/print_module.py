# print_module.py
from datetime import datetime
import pandas as pd
from docx import Document
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

class ReportGenerator:
    @staticmethod
    def save_docx_invoice(order_id, client, car, desc, cost, file_path):
        doc = Document()
        doc.add_heading(f"ЗАКАЗ-НАРЯД № {order_id}", level=1)
        doc.add_paragraph(f"Дата формирования: {datetime.now().strftime('%d.%m.%Y')}")
        doc.add_paragraph(f"Заказчик: {client}")
        doc.add_paragraph(f"Транспортное средство: {car}")
        doc.add_heading("Перечень заявленных неисправностей и работ:", level=2)
        doc.add_paragraph(desc)
        doc.add_heading(f"Итоговая стоимость: {cost} руб.", level=2)
        doc.save(file_path)

    @staticmethod
    def save_xlsx_journal(orders_data, file_path):
        # Экспорт переданного списка словарей в файл Excel
        df = pd.DataFrame(orders_data)
        df.to_excel(file_path, index=False)

    @staticmethod
    def save_pdf_bill(order_id, client, car, desc, cost, file_path):
        c = canvas.Canvas(file_path, pagesize=letter)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, 750, f"INVOICE / SCHET No. {order_id}")
        c.setFont("Helvetica", 12)
        c.drawString(50, 710, f"Date: {datetime.now().strftime('%d.%m.%Y')}")
        c.drawString(50, 690, f"Customer: {client}")
        c.drawString(50, 670, f"Vehicle: {car}")
        c.line(50, 650, 550, 650)
        c.drawString(50, 620, f"Work info: {desc}")
        c.line(50, 550, 550, 550)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(50, 520, f"TOTAL: {cost} RUB.")
        c.save()
