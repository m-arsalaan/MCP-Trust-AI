import sqlite3
import json
import threading
from datetime import datetime
from pathlib import Path


class EvidenceStore:

    def __init__(self, database_path="evidence/evidence.db"):

        Path(database_path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.lock = threading.RLock()

        self.connection = sqlite3.connect(
            database_path,
            check_same_thread=False
        )

        with self.lock:
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS evidence_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    tool_name TEXT,
                    arguments TEXT,
                    status TEXT,
                    details TEXT,
                    action_id TEXT
                )
            """)

            columns = [
                column[1]
                for column in self.connection.execute(
                    "PRAGMA table_info(evidence_events)"
                ).fetchall()
            ]

            if "action_id" not in columns:
                self.connection.execute(
                    "ALTER TABLE evidence_events ADD COLUMN action_id TEXT"
                )

            self.connection.commit()

    def record_event(
        self,
        event_type,
        tool_name=None,
        arguments=None,
        status=None,
        details=None,
        action_id=None
    ):

        with self.lock:
            self.connection.execute("""
                INSERT INTO evidence_events
                (timestamp, event_type, tool_name, arguments,
                 status, details, action_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                datetime.now().isoformat(),
                event_type,
                tool_name,
                json.dumps(arguments or {}),
                status,
                json.dumps(details or {}),
                action_id
            ))

            self.connection.commit()

    def get_all_events(self):

        with self.lock:
            cursor = self.connection.execute(
                "SELECT * FROM evidence_events ORDER BY id"
            )

            return cursor.fetchall()

    def get_events_by_type(self, event_types):

        if not event_types:
            return []

        placeholders = ",".join("?" for _ in event_types)

        query = f"""
            SELECT * FROM evidence_events
            WHERE event_type IN ({placeholders})
            ORDER BY id
        """

        with self.lock:
            cursor = self.connection.execute(
                query,
                tuple(event_types)
            )

            return cursor.fetchall()

    def get_events_by_action_id(self, action_id):

        if not action_id:
            return []

        with self.lock:
            cursor = self.connection.execute(
                """
                SELECT * FROM evidence_events
                WHERE action_id = ?
                ORDER BY id
                """,
                (action_id,)
            )

            return cursor.fetchall()

    def close(self):

        with self.lock:
            self.connection.close()
