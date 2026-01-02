"""SQLite database configuration and operations."""

import sqlite3
from pathlib import Path
from typing import Optional
from datetime import datetime

# Database path
DB_PATH = Path(__file__).parent.parent.parent / "chat_history.db"


def get_connection():
    """Get a database connection."""
    return sqlite3.connect(DB_PATH)


def init_database():
    """Initialize SQLite database with required tables."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create chats table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chats (
            id TEXT PRIMARY KEY,
            title TEXT,
            method TEXT,
            pdf_name TEXT,
            collection_name TEXT,
            created_at TEXT,
            last_updated TEXT,
            order_index INTEGER
        )
    """)
    
    # Migration: Add collection_name column if it doesn't exist
    try:
        cursor.execute("SELECT collection_name FROM chats LIMIT 1")
    except sqlite3.OperationalError:
        cursor.execute("ALTER TABLE chats ADD COLUMN collection_name TEXT")
    
    # Create messages table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id TEXT,
            question TEXT,
            answer TEXT,
            timestamp TEXT,
            method TEXT,
            citations TEXT,
            sub_questions TEXT,
            sub_question_details TEXT,
            execution_trace TEXT,
            FOREIGN KEY (chat_id) REFERENCES chats (id) ON DELETE CASCADE
        )
    """)
    
    # Migration: Add sub_question_details column if it doesn't exist
    try:
        cursor.execute("SELECT sub_question_details FROM messages LIMIT 1")
    except sqlite3.OperationalError:
        cursor.execute("ALTER TABLE messages ADD COLUMN sub_question_details TEXT")
    
    # Migration: Fix any integer timestamps to proper datetime strings
    try:
        cursor.execute("SELECT id, created_at, last_updated FROM chats")
        chats = cursor.fetchall()
        
        for chat_id, created_at, last_updated in chats:
            needs_update = False
            
            # Check if created_at is an integer
            if isinstance(created_at, int):
                created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                needs_update = True
            
            # Check if last_updated is an integer
            if isinstance(last_updated, int):
                last_updated = created_at if created_at else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                needs_update = True
            
            if needs_update:
                cursor.execute(
                    "UPDATE chats SET created_at = ?, last_updated = ? WHERE id = ?",
                    (created_at, last_updated, chat_id)
                )
                print(f"Migrated timestamps for chat {chat_id}")
    except Exception as e:
        print(f"Note: Could not run timestamp migration: {e}")
    
    conn.commit()
    conn.close()
