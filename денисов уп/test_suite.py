# test_suite.py
import unittest
import psycopg2
from psycopg2.extras import RealDictCursor
import requests

from config import DB_CONFIG
from db_module import AutoServiceDB

# URL локального сервера FastAPI (убедитесь, что server_api.py запущен)
BASE_URL = "http://127.0.0.1:8000"

class TestAutoServiceSystem(unittest.TestCase):
    
    def setUp(self):
        """Настройка перед каждым тестом: проверка соединения с БД"""
        self.db = AutoServiceDB()
        try:
            self.conn = self.db.get_connection()
        except Exception as e:
            self.skipTest(f"База данных недоступна: {e}. Проверьте config.py и pgAdmin.")

    def tearDown(self):
        """Очистка после каждого теста"""
        if hasattr(self, 'conn') and self.conn:
            self.conn.close()

    # =====================================================================
    # 1. МОДУЛЬНЫЕ ТЕСТЫ БАЗЫ ДАННЫХ (db_module.py)
    # =====================================================================
    
    def test_01_db_connection(self):
        """Тест: Проверка успешного подключения к PostgreSQL"""
        self.assertIsNotNone(self.conn)
        self.assertFalse(self.conn.closed)

    def test_02_add_client_and_car(self):
        """Тест: Добавление нового клиента и автомобиля в БД"""
        test_phone = "+79998887711"
        
        # Очистим старый тестовый сеанс, если он остался
        with self.conn.cursor() as cursor:
            cursor.execute("DELETE FROM clients WHERE phone = %s", (test_phone,))
            self.conn.commit()
            
        # Вызываем тестируемый метод
        try:
            self.db.add_client_and_car_db(
                name="Тестовый Тест Тестович",
                phone=test_phone,
                brand="TestBrand",
                model="TestModel",
                plate="Т777ТТ77"
            )
        except Exception as e:
            self.fail(f"Метод add_client_and_car_db вызвал исключение: {e}")

        # Проверяем, появились ли данные в БД
        with self.conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("SELECT id, full_name FROM clients WHERE phone = %s", (test_phone,))
            client = cursor.fetchone()
            self.assertIsNotNone(client, "Клиент не был найден в базе данных после добавления.")
            self.assertEqual(client['full_name'], "Тестовый Тест Тестович")

    # =====================================================================
    # 2. ИНТЕГРАЦИОННЫЕ ТЕСТЫ СЕРВЕРНОГО API (server_api.py)
    # =====================================================================
    
    def test_03_api_get_orders(self):
        """Тест: Получение списка заказ-нарядов через REST API GET"""
        try:
            response = requests.get(f"{BASE_URL}/api/orders")
        except requests.exceptions.ConnectionError:
            self.skipTest("Сервер FastAPI (server_api.py) не запущен. Пропустите тест API.")

        self.assertEqual(response.status_code, 200, "API вернуло ошибку вместо списка заказов")
        self.assertIsInstance(response.json(), list, "Ответ API должен быть списком (JSON Array)")

    def test_04_api_update_status_validation(self):
        """Тест: Валидация некорректного статуса при PUT запросе"""
        try:
            # Отправляем заведомо неверный статус
            response = requests.put(f"{BASE_URL}/api/orders/1", json={"status": "Сломано"})
        except requests.exceptions.ConnectionError:
            self.skipTest("Сервер FastAPI не запущен.")

        # Ожидаем ошибку 400 Bad Request, так как статус "Сломано" недопустим
        self.assertEqual(response.status_code, 400, "API не заблокировало невалидный статус!")

if __name__ == '__main__':
    unittest.main()
