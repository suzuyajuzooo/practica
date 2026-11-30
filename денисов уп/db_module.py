# db_module.py
import psycopg2
from psycopg2.extras import RealDictCursor
from config import DB_CONFIG

class AutoServiceDB:
    @staticmethod
    def get_connection():
        return psycopg2.connect(**DB_CONFIG)

    def load_orders_from_db(self, status_filter="Все"):
        query = """
            SELECT o.id, cl.full_name, CONCAT(c.brand, ' ', c.model, ' (', c.license_plate, ')') as car_info, 
                   o.description, o.total_cost, o.status
            FROM orders o
            JOIN cars c ON o.car_id = c.id
            JOIN clients cl ON c.client_id = cl.id
        """
        if status_filter != "Все":
            query += f" WHERE o.status = '{status_filter}'"
        query += " ORDER BY o.id DESC"
        
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(query)
                return cursor.fetchall()

    def add_client_and_car_db(self, name, phone, brand, model, plate):
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO clients (full_name, phone) VALUES (%s, %s) RETURNING id",
                    (name, phone)
                )
                client_id = cursor.fetchone()[0]
                cursor.execute(
                    "INSERT INTO cars (client_id, brand, model, license_plate) VALUES (%s, %s, %s, %s)",
                    (client_id, brand, model, plate)
                )
                conn.commit()

    def create_order_db(self, car_id, description, cost):
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO orders (car_id, description, total_cost, status) VALUES (%s, %s, %s, 'В обработке')",
                    (car_id, description, cost)
                )
                conn.commit()

    def import_services_batch(self, services_list):
        # Оптовая вставка прейскуранта с обновлением цены при совпадении кода
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                for s in services_list:
                    cursor.execute("""
                        INSERT INTO services (service_code, service_name, price)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (service_code) 
                        DO UPDATE SET service_name = EXCLUDED.service_name, price = EXCLUDED.price
                    """, (s['code'], s['name'], s['price']))
                conn.commit()
