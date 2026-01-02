#!/usr/bin/env python3
"""Clean up old chats that don't have proper collection_name."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "chat_history.db"

def cleanup_old_chats():
    """Delete chats without valid collection_name."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Find chats with invalid or missing collection_name
    cursor.execute("""
        SELECT id, title, collection_name 
        FROM chats 
        WHERE collection_name IS NULL 
           OR collection_name = '' 
           OR collection_name NOT LIKE 'chat_%'
    """)
    
    invalid_chats = cursor.fetchall()
    
    if not invalid_chats:
        print("✅ No invalid chats found. All chats have valid collection_name.")
        conn.close()
        return
    
    print(f"Found {len(invalid_chats)} chats with invalid collection_name:")
    for chat_id, title, collection_name in invalid_chats:
        print(f"  - {chat_id}: '{title}' (collection_name: '{collection_name}')")
    
    response = input("\nDelete these chats? (yes/no): ").strip().lower()
    
    if response == 'yes':
        for chat_id, _, _ in invalid_chats:
            # Delete messages first (CASCADE should handle this, but being explicit)
            cursor.execute("DELETE FROM messages WHERE chat_id = ?", (chat_id,))
            # Delete chat
            cursor.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
            print(f"  ✓ Deleted chat {chat_id}")
        
        conn.commit()
        print(f"\n✅ Deleted {len(invalid_chats)} invalid chats.")
    else:
        print("❌ Cancelled. No chats were deleted.")
    
    conn.close()

if __name__ == "__main__":
    cleanup_old_chats()

