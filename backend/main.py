import os
import time
from typing import List, Optional
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import psycopg2
from psycopg2.extras import RealDictCursor

app = FastAPI(title="coffeetag API", version="1.0.0")

# CORS Yapılandırması (Frontend erişimi için)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_HOST = os.getenv("DB_HOST", "db")
DB_NAME = os.getenv("DB_NAME", "coffeetag_db")
DB_USER = os.getenv("DB_USER", "coffeetag_user")
DB_PASS = os.getenv("DB_PASS", "coffeetag_pass")

def get_db_connection():
    retries = 5
    while retries > 0:
        try:
            conn = psycopg2.connect(
                host=DB_HOST,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASS,
                cursor_factory=RealDictCursor
            )
            return conn
        except psycopg2.OperationalError:
            retries -= 1
            time.sleep(2)
    raise HTTPException(status_code=500, detail="Veri tabanı bağlantısı kurulamadı.")

class OrderItemSchema(BaseModel):
    product_id: int
    quantity: int

class CreateOrderSchema(BaseModel):
    customer_name: str
    items: List[OrderItemSchema]

class UpdateStatusSchema(BaseModel):
    status: str

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "coffeetag-backend"}

@app.get("/api/products")
def get_products():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT p.id, p.name, p.price, c.name as category FROM products p JOIN categories c ON p.category_id = c.id WHERE p.is_available = TRUE;")
    products = cur.fetchall()
    cur.close()
    conn.close()
    return products

@app.post("/api/orders", status_code=status.HTTP_201_CREATED)
def create_order(order: CreateOrderSchema):
    if not order.items:
        raise HTTPException(status_code=400, detail="Sipariş en az bir ürün içermelidir.")
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        cur.execute(
            "INSERT INTO orders (customer_name, status, total_amount) VALUES (%s, 'PENDING', 0.00) RETURNING id;",
            (order.customer_name,)
        )
        order_id = cur.fetchone()['id']
        total_amount = 0.0

        for item in order.items:
            cur.execute("SELECT price FROM products WHERE id = %s;", (item.product_id,))
            product = cur.fetchone()
            if not product:
                raise HTTPException(status_code=404, detail=f"Ürün (ID: {item.product_id}) bulunamadı.")
            
            unit_price = product['price']
            total_amount += float(unit_price) * item.quantity
            
            cur.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (%s, %s, %s, %s);",
                (order_id, item.product_id, item.quantity, unit_price)
            )
        
        cur.execute("UPDATE orders SET total_amount = %s WHERE id = %s;", (total_amount, order_id))
        conn.commit()
        return {"order_id": order_id, "status": "PENDING", "total_amount": total_amount, "message": "Sipariş başarıyla alındı."}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cur.close()
        conn.close()

@app.get("/api/orders")
def list_orders(status_filter: Optional[str] = None):
    conn = get_db_connection()
    cur = conn.cursor()
    
    query = """
        SELECT o.id, o.customer_name, o.status, o.total_amount, o.created_at,
               json_agg(json_build_object('product_name', p.name, 'quantity', oi.quantity, 'unit_price', oi.unit_price)) as items
        FROM orders o
        JOIN order_items oi ON o.id = oi.order_id
        JOIN products p ON oi.product_id = p.id
    """
    params = []
    if status_filter:
        query += " WHERE o.status = %s"
        params.append(status_filter.upper())
    
    query += " GROUP BY o.id ORDER BY o.created_at ASC;"
    
    cur.execute(query, tuple(params))
    orders = cur.fetchall()
    cur.close()
    conn.close()
    return orders

@app.patch("/api/orders/{order_id}/status")
def update_order_status(order_id: int, payload: UpdateStatusSchema):
    valid_statuses = ['PENDING', 'PREPARING', 'READY', 'COMPLETED', 'CANCELLED']
    new_status = payload.status.upper()
    if new_status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Geçersiz sipariş durumu.")
    
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE orders SET status = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s RETURNING id, status;",
        (new_status, order_id)
    )
    updated = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    
    if not updated:
        raise HTTPException(status_code=404, detail="Sipariş bulunamadı.")
    
    return {"order_id": order_id, "status": new_status, "message": "Sipariş durumu güncellendi."}
