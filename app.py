import os
import socket
import time

import psycopg2
from flask import Flask, redirect, render_template_string, request

app = Flask(__name__)

# كل الإعدادات من environment variables (مفيش passwords في الكود)
DB = dict(
    host=os.getenv("DB_HOST", "localhost"),
    port=os.getenv("DB_PORT", "5432"),
    dbname=os.getenv("DB_NAME", "notices"),
    user=os.getenv("DB_USER", "postgres"),
    password=os.getenv("DB_PASSWORD", ""),
)


def get_conn():
    return psycopg2.connect(**DB)


def init_db():
    # بيحاول كذا مرة لأن الداتابيز ممكن تتأخر في الإقلاع
    for _ in range(15):
        try:
            with get_conn() as conn, conn.cursor() as cur:
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS notices (
                           id SERIAL PRIMARY KEY,
                           title TEXT NOT NULL,
                           body TEXT NOT NULL,
                           created_at TIMESTAMP DEFAULT NOW())"""
                )
            return
        except psycopg2.OperationalError:
            time.sleep(2)
    raise RuntimeError("Cannot connect to the database")


PAGE = """
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>CampusNotice</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 700px; margin: 30px auto; padding: 0 15px; }
    .notice { border: 1px solid #ccc; border-radius: 6px; padding: 10px; margin-bottom: 10px; }
    .notice small { color: #777; }
    input, textarea { width: 100%; margin-bottom: 8px; padding: 6px; box-sizing: border-box; }
    footer { margin-top: 30px; color: #999; font-size: 12px; }
  </style>
</head>
<body>
  <h1>CampusNotice</h1>

  <h3>Post a notice</h3>
  <form method="post" action="/add">
    <input name="title" placeholder="Title" required>
    <textarea name="body" placeholder="Message" rows="3" required></textarea>
    <button type="submit">Post</button>
  </form>

  <h3>Notices</h3>
  {% for n in notices %}
    <div class="notice">
      <b>{{ n[0] }}</b><br>{{ n[1] }}<br><small>{{ n[2] }}</small>
    </div>
  {% else %}
    <p>No notices yet.</p>
  {% endfor %}

  <footer>Served by: {{ host }}</footer>
</body>
</html>
"""


@app.route("/")
def index():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT title, body, created_at FROM notices ORDER BY id DESC")
        notices = cur.fetchall()
    return render_template_string(PAGE, notices=notices, host=socket.gethostname())


@app.route("/add", methods=["POST"])
def add():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO notices (title, body) VALUES (%s, %s)",
            (request.form["title"], request.form["body"]),
        )
    return redirect("/")


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
