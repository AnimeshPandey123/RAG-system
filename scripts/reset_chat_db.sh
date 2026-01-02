#!/bin/bash
# Reset chat database - removes all old chats

echo "⚠️  This will delete ALL chats and messages from the database."
echo "   This is useful for starting fresh after fixing data issues."
echo ""
read -p "Are you sure? Type 'yes' to continue: " confirm

if [ "$confirm" != "yes" ]; then
    echo "❌ Cancelled."
    exit 1
fi

DB_PATH="$(dirname "$0")/../chat_history.db"

if [ -f "$DB_PATH" ]; then
    echo "🗑️  Deleting all chats and messages..."
    sqlite3 "$DB_PATH" <<EOF
DELETE FROM messages;
DELETE FROM chats;
VACUUM;
EOF
    echo "✅ Database reset complete!"
    echo "   You can now create new chats and they will work correctly."
else
    echo "❌ Database file not found at: $DB_PATH"
    exit 1
fi

