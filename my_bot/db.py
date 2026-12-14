import sqlite3

DB_NAME = "quiz_results.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            score INTEGER,
            total INTEGER,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def save_result(username, score, total):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO results (username, score, total) VALUES (?, ?, ?)",
        (username or "Анонім", score, total)
    )
    conn.commit()
    conn.close()

def get_top_results():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT username, score, total, date FROM results ORDER BY score DESC LIMIT 10")
    rows = cursor.fetchall()
    conn.close()
    return rows
