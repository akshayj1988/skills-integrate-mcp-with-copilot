import os
import sqlite3
from pathlib import Path


DEFAULT_ACTIVITIES = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"],
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"],
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"],
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"],
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"],
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"],
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"],
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"],
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"],
    },
}


class ActivityDatabase:
    def __init__(self, database_path):
        self.database_path = str(database_path)
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self):
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self):
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS activities (
                    name TEXT PRIMARY KEY,
                    description TEXT NOT NULL,
                    schedule TEXT NOT NULL,
                    max_participants INTEGER NOT NULL CHECK (max_participants >= 0)
                );

                CREATE TABLE IF NOT EXISTS users (
                    email TEXT PRIMARY KEY,
                    role TEXT NOT NULL CHECK (role IN ('student', 'teacher'))
                );

                CREATE TABLE IF NOT EXISTS registrations (
                    activity_name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    PRIMARY KEY (activity_name, email),
                    FOREIGN KEY (activity_name) REFERENCES activities(name)
                        ON DELETE CASCADE,
                    FOREIGN KEY (email) REFERENCES users(email)
                        ON DELETE CASCADE
                );
                """
            )

            existing_count = connection.execute(
                "SELECT COUNT(*) AS count FROM activities"
            ).fetchone()["count"]
            if existing_count == 0:
                for name, details in DEFAULT_ACTIVITIES.items():
                    connection.execute(
                        """
                        INSERT INTO activities
                            (name, description, schedule, max_participants)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            name,
                            details["description"],
                            details["schedule"],
                            details["max_participants"],
                        ),
                    )
                    for email in details["participants"]:
                        connection.execute(
                            "INSERT OR IGNORE INTO users (email, role) VALUES (?, 'student')",
                            (email,),
                        )
                        connection.execute(
                            """
                            INSERT INTO registrations (activity_name, email)
                            VALUES (?, ?)
                            """,
                            (name, email),
                        )

    def get_activities(self):
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT name, description, schedule, max_participants
                FROM activities
                ORDER BY name
                """
            ).fetchall()

            activities = {}
            for row in rows:
                participants = [
                    participant["email"]
                    for participant in connection.execute(
                        """
                        SELECT email
                        FROM registrations
                        WHERE activity_name = ?
                        ORDER BY email
                        """,
                        (row["name"],),
                    ).fetchall()
                ]
                activities[row["name"]] = {
                    "description": row["description"],
                    "schedule": row["schedule"],
                    "max_participants": row["max_participants"],
                    "participants": participants,
                }
            return activities

    def activity_exists(self, activity_name):
        with self.connect() as connection:
            return (
                connection.execute(
                    "SELECT 1 FROM activities WHERE name = ?",
                    (activity_name,),
                ).fetchone()
                is not None
            )

    def signup(self, activity_name, email):
        connection = self.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            activity = connection.execute(
                """
                SELECT max_participants
                FROM activities
                WHERE name = ?
                """,
                (activity_name,),
            ).fetchone()
            if activity is None:
                return "not_found", None

            existing = connection.execute(
                """
                SELECT 1 FROM registrations
                WHERE activity_name = ? AND email = ?
                """,
                (activity_name, email),
            ).fetchone()
            if existing:
                return "already_registered", None

            participant_count = connection.execute(
                """
                SELECT COUNT(*) AS count
                FROM registrations
                WHERE activity_name = ?
                """,
                (activity_name,),
            ).fetchone()["count"]
            if participant_count >= activity["max_participants"]:
                return "full", None

            connection.execute(
                "INSERT OR IGNORE INTO users (email, role) VALUES (?, 'student')",
                (email,),
            )
            connection.execute(
                """
                INSERT INTO registrations (activity_name, email)
                VALUES (?, ?)
                """,
                (activity_name, email),
            )
            connection.commit()
            return "ok", None
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def unregister(self, activity_name, email):
        with self.connect() as connection:
            activity = connection.execute(
                "SELECT 1 FROM activities WHERE name = ?",
                (activity_name,),
            ).fetchone()
            if activity is None:
                return "not_found"

            cursor = connection.execute(
                """
                DELETE FROM registrations
                WHERE activity_name = ? AND email = ?
                """,
                (activity_name, email),
            )
            if cursor.rowcount == 0:
                return "not_registered"
            return "ok"
