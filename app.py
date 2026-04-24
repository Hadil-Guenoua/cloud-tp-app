import os
from datetime import datetime
from flask import Flask, render_template, request, redirect
from dotenv import load_dotenv
import psycopg2
from pymongo import MongoClient

load_dotenv()

app = Flask(__name__)

POSTGRES_URL = os.getenv("POSTGRES_URL")
MONGO_URI = os.getenv("MONGO_URI")


def get_pg_connection():
    return psycopg2.connect(POSTGRES_URL)


def init_postgres():
    conn = get_pg_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id SERIAL PRIMARY KEY,
            title VARCHAR(100) NOT NULL,
            description TEXT,
            category VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    conn.commit()
    cur.close()
    conn.close()


def get_mongo_collection():
    client = MongoClient(MONGO_URI)
    db = client["cloud_tp_db"]
    return db["tasks_logs"]


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        category = request.form["category"]

        # Store data in relational database: PostgreSQL
        conn = get_pg_connection()
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO tasks (title, description, category) VALUES (%s, %s, %s)",
            (title, description, category)
        )

        conn.commit()
        cur.close()
        conn.close()

        # Store log in NoSQL database: MongoDB
        mongo_collection = get_mongo_collection()
        mongo_collection.insert_one({
            "title": title,
            "description": description,
            "category": category,
            "action": "Task created",
            "created_at": datetime.utcnow()
        })

        return redirect("/")

    conn = get_pg_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT id, title, description, category
        FROM tasks
        ORDER BY id DESC
    """)

    tasks = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("index.html", tasks=tasks)


if __name__ == "__main__":
    init_postgres()
    app.run(debug=True)