# server_api.py
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
from config import DB_CONFIG

# Инициализируем серверное приложение FastAPI
app = FastAPI(
    title="Серверная часть ИС «Запись клиентов автосервиса»",
    description="REST API для интеграции мобильного и десктопного клиентов с СУБД PostgreSQL",
    version="1.0.0"
)

# Схемы валидации данных (Pydantic-модели)
class OrderResponse(BaseModel):
    id: int
    full_name: str
    car_info: str
    description: str
    total_cost: float
    status: str

class StatusUpdate(BaseModel):
    status: str

def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)

# =====================================================================
# РЕАЛИЗАЦИЯ API-ФУНКЦИЙ ДОСТУПА К ДАННЫМ (Пункт 44 ТЗ)
# =====================================================================

# 1. GET: Получение списка записей, поиск и фильтрация
@app.get("/api/orders", response_model=List[OrderResponse])
def get_orders(status: Optional[str] = Query(None, description="Фильтрация по статусу заказа")):
    query = """
        SELECT o.id, cl.full_name, CONCAT(c.brand, ' ', c.model, ' (', c.license_plate, ')') as car_info, 
               o.description, o.total_cost, o.status
        FROM orders o
        JOIN cars c ON o.car_id = c.id
        JOIN clients cl ON c.client_id = cl.id
    """
    if status and status != "Все":
        query += f" WHERE o.status = '{status}'"
    query += " ORDER BY o.id DESC"
    
    try:
        with get_db_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(query)
                return cursor.fetchall()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка базы данных: {e}")

# 2. PUT: Изменение записи (Отметка о выполнении работ / Смена статуса)
@app.put("/api/orders/{order_id}")
def update_order_status(order_id: int, data: StatusUpdate):
    valid_statuses = ["В обработке", "В работе", "Выполнен", "Оплачен"]
    if data.status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Недопустимый статус. Выберите из: {valid_statuses}")
        
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "UPDATE orders SET status = %s WHERE id = %s",
                    (data.status, order_id)
                )
                conn.commit()
                if cursor.rowcount == 0:
                    raise HTTPException(status_code=404, detail="Заказ-наряд с таким ID не найден")
                return {"message": f"Статус заказа №{order_id} успешно изменен на '{data.status}'"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении данных: {e}")

# 3. DELETE: Удаление записи
@app.delete("/api/orders/{order_id}")
def delete_order(order_id: int):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("DELETE FROM orders WHERE id = %s", (order_id,))
                conn.commit()
                if cursor.rowcount == 0:
                    raise HTTPException(status_code=404, detail="Заказ для удаления не найден")
                return {"message": f"Заказ-наряд №{order_id} успешно удален из базы данных"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка удаления: {e}")
