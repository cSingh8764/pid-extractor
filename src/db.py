import sqlite3
from contextlib import contextmanager
from pathlib import Path

DATABASE = Path("data/app/pid.db")

TABLES = """
CREATE TABLE IF NOT EXISTS drawings (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  width INTEGER NOT NULL,
  height INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'waiting',  -- waiting, reading, done or failed
  progress INTEGER NOT NULL DEFAULT 0,     -- 0 to 100
  error TEXT,
  created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS tags (
  id INTEGER PRIMARY KEY,
  drawing_id TEXT NOT NULL REFERENCES drawings(id) ON DELETE CASCADE,
  text TEXT NOT NULL,
  left INTEGER NOT NULL,
  top INTEGER NOT NULL,
  right INTEGER NOT NULL,
  bottom INTEGER NOT NULL,
  status TEXT NOT NULL  -- ok, review or fixed (changed by a person)
);
CREATE INDEX IF NOT EXISTS tags_by_drawing ON tags(drawing_id);
"""


@contextmanager
def connect():
  # Opens the database, saves the changes at the end, and always closes it
  connection = sqlite3.connect(DATABASE)
  connection.row_factory = sqlite3.Row  # lets us use names, like row["text"]
  connection.execute("PRAGMA foreign_keys = ON")
  try:
    with connection:
      yield connection
  finally:
    connection.close()


def set_up():
  DATABASE.parent.mkdir(parents=True, exist_ok=True)
  with connect() as db:
    db.executescript(TABLES)
    # Anything still being read when the server stopped will never finish
    db.execute("UPDATE drawings SET status = 'failed', error = 'The server restarted. Upload it again.' "
               "WHERE status IN ('waiting', 'reading')")


def add_drawing(drawing_id, name, width, height):
  with connect() as db:
    db.execute("INSERT INTO drawings (id, name, width, height) VALUES (?, ?, ?, ?)",
               (drawing_id, name, width, height))


def update_drawing(drawing_id, status, progress, error=None):
  with connect() as db:
    db.execute("UPDATE drawings SET status = ?, progress = ?, error = ? WHERE id = ?",
               (status, progress, error, drawing_id))


def get_drawing(drawing_id):
  with connect() as db:
    row = db.execute("SELECT * FROM drawings WHERE id = ?", (drawing_id,)).fetchone()
  return dict(row) if row else None


def list_drawings():
  with connect() as db:
    rows = db.execute("SELECT * FROM drawings ORDER BY created DESC, rowid DESC").fetchall()
  return [dict(row) for row in rows]


def delete_drawing(drawing_id):
  with connect() as db:
    db.execute("DELETE FROM drawings WHERE id = ?", (drawing_id,))


def add_tags(drawing_id, tags):
  # Each tag is (text, box, status). They are saved together or not at all.
  with connect() as db:
    db.executemany("INSERT INTO tags (drawing_id, text, left, top, right, bottom, status) "
                   "VALUES (?, ?, ?, ?, ?, ?, ?)",
                   [(drawing_id, text, *(round(side) for side in box), status)
                    for text, box, status in tags])


def add_tag(drawing_id, text, box, status):
  with connect() as db:
    cursor = db.execute("INSERT INTO tags (drawing_id, text, left, top, right, bottom, status) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)", (drawing_id, text, *box, status))
    tag_id = cursor.lastrowid
  return get_tag(tag_id)


def get_tag(tag_id):
  with connect() as db:
    row = db.execute("SELECT * FROM tags WHERE id = ?", (tag_id,)).fetchone()
  return dict(row) if row else None


def list_tags(drawing_id):
  with connect() as db:
    rows = db.execute("SELECT * FROM tags WHERE drawing_id = ? ORDER BY text, id", (drawing_id,)).fetchall()
  return [dict(row) for row in rows]


def change_tag(tag_id, text):
  with connect() as db:
    db.execute("UPDATE tags SET text = ?, status = 'fixed' WHERE id = ?", (text, tag_id))
  return get_tag(tag_id)


def delete_tag(tag_id):
  with connect() as db:
    db.execute("DELETE FROM tags WHERE id = ?", (tag_id,))
