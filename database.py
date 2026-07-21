"""
Gestione dati locali in SQLite. Nessun dato lascia questo computer:
tutto (token, batch, note) viene salvato in ads_manager.db nella stessa cartella.
"""
import sqlite3
import os
import time

# In locale usa la cartella del progetto. In hosting (Render/Railway) imposta
# la variabile d'ambiente DATA_DIR sul percorso del disco persistente, così
# i dati non si perdono a ogni riavvio/deploy.
DATA_DIR = os.environ.get("DATA_DIR", os.path.dirname(os.path.abspath(__file__)))
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "ads_manager.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            notes TEXT,
            created_at INTEGER
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS batch_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER NOT NULL,
            headline TEXT,
            primary_text TEXT,
            description TEXT,
            cta TEXT,
            media_filename TEXT,
            media_type TEXT,
            published_ad_id TEXT,
            created_at INTEGER,
            FOREIGN KEY (batch_id) REFERENCES batches (id)
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS campaign_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            meta_campaign_id TEXT NOT NULL,
            note TEXT,
            created_at INTEGER
        )
    """)
    conn.commit()
    conn.close()


# ---------- settings ----------

def get_setting(key, default=None):
    conn = get_conn()
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default


def set_setting(key, value):
    conn = get_conn()
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
    conn.commit()
    conn.close()


# ---------- batches ----------

def create_batch(name, notes=""):
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO batches (name, notes, created_at) VALUES (?, ?, ?)",
        (name, notes, int(time.time())),
    )
    conn.commit()
    batch_id = cur.lastrowid
    conn.close()
    return batch_id


def get_batches():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM batches ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_batch(batch_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM batches WHERE id = ?", (batch_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_batch(batch_id):
    conn = get_conn()
    conn.execute("DELETE FROM batch_items WHERE batch_id = ?", (batch_id,))
    conn.execute("DELETE FROM batches WHERE id = ?", (batch_id,))
    conn.commit()
    conn.close()


# ---------- batch items (singole creatività) ----------

def add_batch_item(batch_id, headline, primary_text, description, cta,
                    media_filename=None, media_type=None):
    conn = get_conn()
    cur = conn.execute(
        """INSERT INTO batch_items
           (batch_id, headline, primary_text, description, cta, media_filename, media_type, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (batch_id, headline, primary_text, description, cta, media_filename, media_type, int(time.time())),
    )
    conn.commit()
    item_id = cur.lastrowid
    conn.close()
    return item_id


def get_batch_items(batch_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM batch_items WHERE batch_id = ? ORDER BY created_at ASC", (batch_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_batch_item(item_id):
    conn = get_conn()
    conn.execute("DELETE FROM batch_items WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()


def mark_item_published(item_id, ad_id):
    conn = get_conn()
    conn.execute("UPDATE batch_items SET published_ad_id = ? WHERE id = ?", (ad_id, item_id))
    conn.commit()
    conn.close()


# ---------- note locali sulle campagne ----------

def add_campaign_note(meta_campaign_id, note):
    conn = get_conn()
    conn.execute(
        "INSERT INTO campaign_notes (meta_campaign_id, note, created_at) VALUES (?, ?, ?)",
        (meta_campaign_id, note, int(time.time())),
    )
    conn.commit()
    conn.close()


def get_campaign_notes(meta_campaign_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM campaign_notes WHERE meta_campaign_id = ? ORDER BY created_at DESC",
        (meta_campaign_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
