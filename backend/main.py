import os
import time
from typing import List, Optional

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import psycopg2
from psycopg2.extras import RealDictCursor

app = FastAPI(title="coffeetag API", version="1.1.0")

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
            return psycopg2.connect(
                host=DB_HOST,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASS,
                cursor_factory=RealDictCursor,
            )
        except psycopg2.OperationalError:
            retries -= 1
            if retries == 0:
                break
            time.sleep(2)
    raise HTTPException(status_code=503, detail="Veri tabanı bağlantısı kurulamadı.")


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


@app.get("/api/health")
def api_health_check():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1;")
        return {"status": "online", "service": "coffeetag-api", "database": "connected"}
    finally:
        conn.close()


@app.get("/api/products")
def get_products():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT p.id, p.name, p.price, c.name AS category,
                       CASE c.name
                           WHEN 'Sıcak Kahveler' THEN 1
                           WHEN 'Soğuk Kahveler' THEN 2
                           WHEN 'Sıcak İçecekler' THEN 3
                           WHEN 'Soğuk İçecekler' THEN 4
                           ELSE 99
                       END AS category_order
                FROM products p
                JOIN categories c ON p.category_id = c.id
                WHERE p.is_available = TRUE
                ORDER BY category_order, p.name;
            """)
            return cur.fetchall()
    finally:
        conn.close()


@app.get("/api/stats")
def get_stats():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    COALESCE(SUM(total_amount) FILTER (WHERE status = 'COMPLETED'), 0) AS total_revenue,
                    COALESCE(SUM(total_amount) FILTER (WHERE status IN ('PENDING', 'PREPARING', 'READY')), 0) AS pending_revenue,
                    COUNT(*) AS total_orders,
                    COUNT(*) FILTER (WHERE status = 'COMPLETED') AS completed_orders
                FROM orders;
            """)
            stats = cur.fetchone()

            cur.execute("""
                SELECT p.name, SUM(oi.quantity)::int AS quantity
                FROM order_items oi
                JOIN products p ON p.id = oi.product_id
                GROUP BY p.id, p.name
                ORDER BY SUM(oi.quantity) DESC, p.name ASC
                LIMIT 1;
            """)
            top_product = cur.fetchone()

            cur.execute("""
                SELECT o.id, o.customer_name, o.total_amount, o.created_at,
                       COALESCE(json_agg(json_build_object(
                           'product_name', p.name,
                           'quantity', oi.quantity,
                           'unit_price', oi.unit_price
                       )) FILTER (WHERE oi.id IS NOT NULL), '[]'::json) AS items
                FROM orders o
                LEFT JOIN order_items oi ON oi.order_id = o.id
                LEFT JOIN products p ON p.id = oi.product_id
                WHERE o.status = 'COMPLETED'
                GROUP BY o.id
                ORDER BY o.updated_at DESC, o.id DESC
                LIMIT 10;
            """)
            recent_completed = cur.fetchall()

        result = {key: value for key, value in stats.items()}
        result["total_revenue"] = float(result["total_revenue"])
        result["pending_revenue"] = float(result["pending_revenue"])
        result["total_orders"] = int(result["total_orders"])
        result["completed_orders"] = int(result["completed_orders"])
        result["top_product"] = dict(top_product) if top_product else None
        result["recent_completed"] = recent_completed
        return result
    finally:
        conn.close()


@app.get("/api/customers/{customer_name}")
def get_customer_profile(customer_name: str):
    search_pattern = f"%{customer_name}%"
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) AS total_orders,
                       COALESCE(SUM(total_amount) FILTER (WHERE status = 'COMPLETED'), 0) AS total_spent
                FROM orders
                WHERE customer_name ILIKE %s;
            """, (search_pattern,))
            summary = cur.fetchone()

            cur.execute("""
                SELECT p.name, SUM(oi.quantity)::int AS quantity
                FROM orders o
                JOIN order_items oi ON oi.order_id = o.id
                JOIN products p ON p.id = oi.product_id
                WHERE o.customer_name ILIKE %s
                GROUP BY p.id, p.name
                ORDER BY SUM(oi.quantity) DESC, p.name ASC
                LIMIT 1;
            """, (search_pattern,))
            top_product = cur.fetchone()

            cur.execute("""
                SELECT o.id, o.customer_name, o.status, o.total_amount, o.created_at,
                       COALESCE(json_agg(json_build_object(
                           'product_name', p.name,
                           'quantity', oi.quantity,
                           'unit_price', oi.unit_price
                       )) FILTER (WHERE oi.id IS NOT NULL), '[]'::json) AS items
                FROM orders o
                LEFT JOIN order_items oi ON oi.order_id = o.id
                LEFT JOIN products p ON p.id = oi.product_id
                WHERE o.customer_name ILIKE %s
                GROUP BY o.id
                ORDER BY o.created_at DESC, o.id DESC
                LIMIT 20;
            """, (search_pattern,))
            orders = cur.fetchall()

        return {
            "customer_name": customer_name,
            "total_orders": int(summary["total_orders"]),
            "total_spent": float(summary["total_spent"]),
            "top_product": dict(top_product) if top_product else None,
            "orders": orders,
        }
    finally:
        conn.close()


@app.post("/api/orders", status_code=status.HTTP_201_CREATED)
def create_order(order: CreateOrderSchema):
    if not order.items:
        raise HTTPException(status_code=400, detail="Sipariş en az bir ürün içermelidir.")

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO orders (customer_name, status, total_amount) VALUES (%s, 'PENDING', 0.00) RETURNING id;",
                (order.customer_name,),
            )
            order_id = cur.fetchone()["id"]
            total_amount = 0.0

            for item in order.items:
                cur.execute("SELECT price FROM products WHERE id = %s AND is_available = TRUE;", (item.product_id,))
                product = cur.fetchone()
                if not product:
                    raise HTTPException(status_code=404, detail=f"Ürün (ID: {item.product_id}) bulunamadı veya satışta değil.")

                unit_price = product["price"]
                total_amount += float(unit_price) * item.quantity
                cur.execute(
                    "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (%s, %s, %s, %s);",
                    (order_id, item.product_id, item.quantity, unit_price),
                )

            cur.execute("UPDATE orders SET total_amount = %s WHERE id = %s;", (total_amount, order_id))
        conn.commit()
        return {
            "order_id": order_id,
            "status": "PENDING",
            "total_amount": total_amount,
            "message": "Sipariş başarıyla alındı.",
        }
    except HTTPException:
        conn.rollback()
        raise
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=500, detail="Sipariş kaydedilirken bir hata oluştu.")
    finally:
        conn.close()


@app.get("/api/orders")
def list_orders(status_filter: Optional[str] = None):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            query = """
                SELECT o.id, o.customer_name, o.status, o.total_amount, o.created_at,
                       COALESCE(json_agg(json_build_object(
                           'product_name', p.name,
                           'quantity', oi.quantity,
                           'unit_price', oi.unit_price
                       )) FILTER (WHERE oi.id IS NOT NULL), '[]'::json) AS items
                FROM orders o
                LEFT JOIN order_items oi ON oi.order_id = o.id
                LEFT JOIN products p ON p.id = oi.product_id
            """
            params = []
            if status_filter:
                query += " WHERE o.status = %s"
                params.append(status_filter.upper())
            query += " GROUP BY o.id ORDER BY o.created_at ASC;"
            cur.execute(query, tuple(params))
            return cur.fetchall()
    finally:
        conn.close()


@app.patch("/api/orders/{order_id}/status")
def update_order_status(order_id: int, payload: UpdateStatusSchema):
    valid_statuses = ["PENDING", "PREPARING", "READY", "COMPLETED", "CANCELLED"]
    new_status = payload.status.upper()
    if new_status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Geçersiz sipariş durumu.")

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE orders SET status = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s RETURNING id, status;",
                (new_status, order_id),
            )
            updated = cur.fetchone()
        conn.commit()
        if not updated:
            raise HTTPException(status_code=404, detail="Sipariş bulunamadı.")
        return {"order_id": order_id, "status": new_status, "message": "Sipariş durumu güncellendi."}
    except HTTPException:
        raise
    finally:
        conn.close()
