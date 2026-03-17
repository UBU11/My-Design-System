import os
import redis
import psycopg2
from fastapi import FastAPI, HTTPException

app = FastAPI()

SERVER_ID = os.getenv("SERVER_ID", "Unknown_Server")
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
DB_HOST = os.getenv("DB_HOST", "localhost")


cache = redis.Redis(host=REDIS_HOST, port=6379, decode_responses=True)

def get_db_connection():
    return psycopg2.connect(
        host=DB_HOST,
        database="lab_db",
        user="postgres",
        password="postgres"
    )

@app.on_event("startup")
def startup_event():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS audit_log (
                id SERIAL PRIMARY KEY,
                server_id VARCHAR(50),
                counter_value INT
            );
        """)
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        print(f"DB init failed (normal if standby starts first): {e}")

@app.get("/increment")
def increment_counter():
    try:
        new_count = cache.incr("global_counter")
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO audit_log (server_id, counter_value) VALUES (%s, %s)",
            (SERVER_ID, new_count)
        )
        conn.commit()
        cur.close()
        conn.close()

        return {
            "message": "Increment successful",
            "served_by": SERVER_ID,
            "current_counter": new_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
