import sqlite3
import time_utils

class Table:
    def __init__(self, db_path = "database.db"):
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection


class Users(Table):
    def create_table(self):
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    timezone TEXT NOT NULL DEFAULT 'Europe/Moscow'
                )
            """)
            connection.commit()

    def add(self, user_id: int, timezone: str):
        with self._connect() as connection:
            connection.execute(
                "INSERT OR IGNORE INTO users (user_id, timezone) VALUES (?, ?)",
                (user_id, timezone)
            )
            connection.commit()

    def edit(self, user_id: int, timezone: str):
        with self._connect() as connection:
            connection.execute(
                "UPDATE users SET timezone = ? WHERE user_id = ?",
                (timezone, user_id),
            )
            connection.commit()

    def remove(self, user_id: int):
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM users WHERE user_id = ?",
                (user_id,)
            )
            connection.commit()

    def get_timezone(self, user_id: int):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT timezone FROM users WHERE user_id = ?",
                (user_id,)
            ).fetchone()
            return row["timezone"] if row else "Europe/Moscow"

class Events(Table):
    def create_table(self):
        with self._connect() as connection:
            connection.execute("""
                CREATE table IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    event_at INTEGER NOT NULL,
                    note TEXT DEFAULT '',
                    remind_at INTEGER NOT NULL,
                    is_reminded INTEGER NOT NULL DEFAULT 0,
                    is_complited INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE 
                )
            """)
            connection.commit()

    def add(self, user_id: int, event_at: int, note: str, remind_at: int):
        with self._connect() as connection:
            connection.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
            cursor = connection.execute(
                "INSERT INTO events (user_id, event_at, note, remind_at) VALUES (?, ?, ?, ?)",
                (user_id, event_at, note, remind_at),
            )
            connection.commit()
            return cursor.lastrowid
    
    def edit(
        self,
        id: int,
        user_id: int,
        event_at: int | None = None,
        note: str | None = None,
        remind_at: int | None = None,
        is_reminded: int | None = None,
        is_complited: int | None = None,
    ):

        pairs = [
            ("event_at = ?", event_at),
            ("note = ?", note),
            ("remind_at = ?", remind_at),
            ("is_reminded = ?", is_reminded),
            ("is_complited = ?", is_complited),
        ]

        fields = [name for name, value in pairs if value is not None]
        values = [value for _, value in pairs if value is not None]

        values.extend([id, user_id])
        query = f'UPDATE events SET {", ".join(fields)} WHERE id = ? AND user_id = ?'

        with self._connect() as connection:
            connection.execute(query, values)
            connection.commit()

    def find(
        self,
        id: int | None = None,
        user_id: int | None = None,
        event_at: int | None = None,
        note: str | None = None,
        remind_at: int | None = None,
        is_reminded: int | None = None,
        is_complited: int | None = None,
    ):

        pairs = [
            ("id = ?", id),
            ("user_id = ?", user_id),
            ("event_at = ?", event_at),
            ("note = ?", note),
            ("remind_at = ?", remind_at),
            ("is_reminded = ?", is_reminded),
            ("is_complited = ?", is_complited),
        ]

        fields = [name for name, value in pairs if value is not None]
        values = [value for _, value in pairs if value is not None]


        query = "SELECT id, user_id, event_at, note, remind_at, is_reminded, is_complited FROM events"
        if fields:
            query += f" WHERE {' AND '.join(fields)}"
        query += " ORDER BY event_at ASC"
        
        with self._connect() as connection:
            rows = connection.execute(query, values).fetchall()
            return [dict(row) for row in rows]

    def remove(self, id: int, user_id: int):
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM events WHERE id = ? AND user_id = ?",
                (id, user_id),
            )
            connection.commit()

    def get_by_period(self, user_id: int, start_ts: int, end_ts: int) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT id, event_at, note, remind_at, is_reminded, is_complited
                   FROM events
                   WHERE user_id = ? AND event_at BETWEEN ? AND ?
                   ORDER BY event_at ASC""",
                (user_id, start_ts, end_ts),
            ).fetchall()
            return [dict(row) for row in rows]

    def events_to_notify(self, current_ts: int) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT events.id, events.user_id, events.event_at, events.note, users.timezone
                   FROM events
                   JOIN users ON events.user_id = users.user_id
                   WHERE events.is_reminded = 0
                     AND events.is_complited = 0
                     AND events.remind_at <= ?""",
                (current_ts,),
            ).fetchall()
            return [dict(row) for row in rows]


class Database:
    def __init__(self, db_path: str = "database.db"):
        self.users = Users(db_path)
        self.events = Events(db_path)
        self.users.create_table()
        self.events.create_table()

