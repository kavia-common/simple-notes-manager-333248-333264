#!/usr/bin/env python3
"""Initialize SQLite database for the simple notes manager application.

This script creates the database schema for notes, tags, and their
many-to-many relationship, and seeds a few sample records for development.
"""

import sqlite3
import os
from datetime import datetime, timezone

DB_NAME = "myapp.db"
DB_USER = "kaviasqlite"  # Not used for SQLite, but kept for consistency
DB_PASSWORD = "kaviadefaultpassword"  # Not used for SQLite, but kept for consistency
DB_PORT = "5000"  # Not used for SQLite, but kept for consistency

print("Starting SQLite setup...")

# Check if database already exists
db_exists = os.path.exists(DB_NAME)
if db_exists:
    print(f"SQLite database already exists at {DB_NAME}")
    # Verify it's accessible
    try:
        conn = sqlite3.connect(DB_NAME)
        conn.execute("SELECT 1")
        conn.close()
        print("Database is accessible and working.")
    except Exception as e:
        print(f"Warning: Database exists but may be corrupted: {e}")
else:
    print("Creating new SQLite database...")

# Create database with schema
conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

# Enable foreign key enforcement
cursor.execute("PRAGMA foreign_keys = ON")

# ---------------------------------------------------------------------------
# Core metadata table (kept for compatibility with the original template)
# ---------------------------------------------------------------------------
cursor.execute("""
    CREATE TABLE IF NOT EXISTS app_info (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        key TEXT UNIQUE NOT NULL,
        value TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")

# ---------------------------------------------------------------------------
# Notes table
# Stores individual notes with a title, body content, and timestamps.
# ---------------------------------------------------------------------------
cursor.execute("""
    CREATE TABLE IF NOT EXISTS notes (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        title       TEXT NOT NULL DEFAULT '',
        content     TEXT NOT NULL DEFAULT '',
        created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")

# ---------------------------------------------------------------------------
# Tags table
# Stores unique tag names used to categorise notes.
# ---------------------------------------------------------------------------
cursor.execute("""
    CREATE TABLE IF NOT EXISTS tags (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        name       TEXT UNIQUE NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")

# ---------------------------------------------------------------------------
# note_tags join table  (many-to-many: notes <-> tags)
# ---------------------------------------------------------------------------
cursor.execute("""
    CREATE TABLE IF NOT EXISTS note_tags (
        note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
        tag_id  INTEGER NOT NULL REFERENCES tags(id)  ON DELETE CASCADE,
        PRIMARY KEY (note_id, tag_id)
    )
""")

# ---------------------------------------------------------------------------
# Seed app_info metadata
# ---------------------------------------------------------------------------
cursor.execute(
    "INSERT OR REPLACE INTO app_info (key, value) VALUES (?, ?)",
    ("project_name", "simple-notes-manager")
)
cursor.execute(
    "INSERT OR REPLACE INTO app_info (key, value) VALUES (?, ?)",
    ("version", "0.1.0")
)
cursor.execute(
    "INSERT OR REPLACE INTO app_info (key, value) VALUES (?, ?)",
    ("description", "A simple notes manager with tag support")
)

# ---------------------------------------------------------------------------
# Seed sample tags (only if the table is empty)
# ---------------------------------------------------------------------------
cursor.execute("SELECT COUNT(*) FROM tags")
if cursor.fetchone()[0] == 0:
    sample_tags = ["work", "personal", "ideas", "todo", "important"]
    for tag_name in sample_tags:
        cursor.execute(
            "INSERT OR IGNORE INTO tags (name) VALUES (?)",
            (tag_name,)
        )
    print(f"Seeded {len(sample_tags)} sample tags.")
else:
    print("Tags already contain data – skipping tag seed.")

# ---------------------------------------------------------------------------
# Seed sample notes (only if the table is empty)
# ---------------------------------------------------------------------------
cursor.execute("SELECT COUNT(*) FROM notes")
if cursor.fetchone()[0] == 0:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    sample_notes = [
        (
            "Welcome to Simple Notes",
            "This is your first note! You can create, edit, delete, and search notes. "
            "Use tags to organise your notes.",
            now, now
        ),
        (
            "Shopping List",
            "- Milk\n- Eggs\n- Bread\n- Butter\n- Coffee",
            now, now
        ),
        (
            "Project Ideas",
            "1. Build a task manager\n2. Create a recipe app\n3. Write a blog about coding",
            now, now
        ),
        (
            "Meeting Notes",
            "Discussed Q3 roadmap.\nAction items:\n- Update the backlog\n- Schedule design review\n- Send follow-up emails",
            now, now
        ),
    ]

    cursor.executemany(
        "INSERT INTO notes (title, content, created_at, updated_at) VALUES (?, ?, ?, ?)",
        sample_notes
    )

    # Retrieve the IDs that were just inserted
    cursor.execute(
        "SELECT id FROM notes ORDER BY id DESC LIMIT ?",
        (len(sample_notes),)
    )
    note_ids = [row[0] for row in cursor.fetchall()][::-1]  # oldest first

    # Retrieve tag IDs by name for easy mapping
    def get_tag_id(name):
        cursor.execute("SELECT id FROM tags WHERE name = ?", (name,))
        row = cursor.fetchone()
        return row[0] if row else None

    # Associate notes with tags
    note_tag_pairs = [
        # Welcome note -> personal, important
        (note_ids[0], get_tag_id("personal")),
        (note_ids[0], get_tag_id("important")),
        # Shopping list -> personal, todo
        (note_ids[1], get_tag_id("personal")),
        (note_ids[1], get_tag_id("todo")),
        # Project Ideas -> work, ideas
        (note_ids[2], get_tag_id("work")),
        (note_ids[2], get_tag_id("ideas")),
        # Meeting Notes -> work, important
        (note_ids[3], get_tag_id("work")),
        (note_ids[3], get_tag_id("important")),
    ]

    cursor.executemany(
        "INSERT OR IGNORE INTO note_tags (note_id, tag_id) VALUES (?, ?)",
        note_tag_pairs
    )

    print(f"Seeded {len(sample_notes)} sample notes with tag associations.")
else:
    print("Notes already contain data – skipping note seed.")

conn.commit()

# ---------------------------------------------------------------------------
# Print database statistics
# ---------------------------------------------------------------------------
cursor.execute(
    "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
)
table_count = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM notes")
notes_count = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM tags")
tags_count = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM note_tags")
note_tags_count = cursor.fetchone()[0]

conn.close()

# ---------------------------------------------------------------------------
# Save connection information to a file
# ---------------------------------------------------------------------------
current_dir = os.getcwd()
connection_string = f"sqlite:///{current_dir}/{DB_NAME}"

try:
    with open("db_connection.txt", "w") as f:
        f.write("# SQLite connection methods:\n")
        f.write(f"# Python: sqlite3.connect('{DB_NAME}')\n")
        f.write(f"# Connection string: {connection_string}\n")
        f.write(f"# File path: {current_dir}/{DB_NAME}\n")
    print("Connection information saved to db_connection.txt")
except Exception as e:
    print(f"Warning: Could not save connection info: {e}")

# ---------------------------------------------------------------------------
# Create environment variables file for the Node.js visualiser
# ---------------------------------------------------------------------------
db_path = os.path.abspath(DB_NAME)

if not os.path.exists("db_visualizer"):
    os.makedirs("db_visualizer", exist_ok=True)
    print("Created db_visualizer directory")

try:
    with open("db_visualizer/sqlite.env", "w") as f:
        f.write(f'export SQLITE_DB="{db_path}"\n')
    print("Environment variables saved to db_visualizer/sqlite.env")
except Exception as e:
    print(f"Warning: Could not save environment variables: {e}")

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
print("\nSQLite setup complete!")
print(f"Database:  {DB_NAME}")
print(f"Location:  {current_dir}/{DB_NAME}")
print(f"\nDatabase statistics:")
print(f"  Tables:          {table_count}")
print(f"  Notes:           {notes_count}")
print(f"  Tags:            {tags_count}")
print(f"  Note-tag links:  {note_tags_count}")

print("\nTo connect to the database, use one of the following methods:")
print(f"  1. Python: sqlite3.connect('{DB_NAME}')")
print(f"  2. Connection string: {connection_string}")
print(f"  3. Direct file access: {current_dir}/{DB_NAME}")

# Show CLI hint if available
try:
    import subprocess
    result = subprocess.run(["which", "sqlite3"], capture_output=True, text=True)
    if result.returncode == 0:
        print(f"\nSQLite CLI is available:")
        print(f"  sqlite3 {DB_NAME}")
except Exception:
    pass

print("\nScript completed successfully.")
