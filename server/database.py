import sqlite3

def get_db():
    return sqlite3.connect("training.db", check_same_thread=False)

def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS watch_log (
        system_id TEXT,
        video_id TEXT,
        video_title TEXT,
        watch_time INTEGER,
        playback_mode TEXT,
        last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()
