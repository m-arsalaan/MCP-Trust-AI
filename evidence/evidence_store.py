
import sqlite3
import json
from datetime import datetime
from pathlib import Path


class EvidenceStore:
    def __init__(self, database_path="evidence/evidence.db"):
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(database_path)

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS evidence_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                tool_name TEXT,
                arguments TEXT,
                status TEXT,
                details TEXT
            )
        """)

        self.connection.commit()

    def record_event(self, event_type, tool_name=None,
                     arguments=None, status=None, details=None):

        self.connection.execute("""
            INSERT INTO evidence_events
            (timestamp, event_type, tool_name, arguments, status, details)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            datetime.now().isoformat(),
            event_type,
            tool_name,
            json.dumps(arguments or {}),
            status,
            json.dumps(details or {})
        ))

        self.connection.commit()

    def get_all_events(self):
        cursor = self.connection.execute(
            "SELECT * FROM evidence_events ORDER BY id"
        )
        return cursor.fetchall()

    def close(self):
        self.connection.close()
