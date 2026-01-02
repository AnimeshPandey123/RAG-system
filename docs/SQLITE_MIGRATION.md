# SQLite Migration for Chat History

## ✅ Migration Complete

The chat history storage has been successfully migrated from JSON to SQLite for better reliability, performance, and data integrity.

## 🔄 What Changed

### Before (JSON):
- Data stored in `chat_history.json`
- Simple file read/write operations
- Manual JSON serialization

### After (SQLite):
- Data stored in `chat_history.db`
- Structured database with proper schema
- ACID-compliant transactions
- Better concurrent access handling

## 📊 Database Schema

### Table: `chats`
```sql
CREATE TABLE chats (
    id TEXT PRIMARY KEY,           -- UUID for chat
    title TEXT,                    -- Chat title (from first question)
    method TEXT,                   -- RAG method used
    pdf_name TEXT,                 -- Associated PDF file
    created_at TEXT,               -- Creation timestamp
    last_updated TEXT,             -- Last update timestamp
    order_index INTEGER            -- Display order in sidebar
)
```

### Table: `messages`
```sql
CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id TEXT,                  -- Foreign key to chats
    question TEXT,                 -- User question
    answer TEXT,                   -- Generated answer
    timestamp TEXT,                -- Message timestamp
    method TEXT,                   -- Method used
    citations TEXT,                -- JSON array of citations
    sub_questions TEXT,            -- JSON array of sub-questions
    execution_trace TEXT,          -- JSON array of execution trace
    FOREIGN KEY (chat_id) REFERENCES chats (id) ON DELETE CASCADE
)
```

## 🔧 Implementation Details

### Database Initialization
```python
def init_database():
    """Initialize SQLite database with required tables."""
    # Creates tables if they don't exist
    # Called automatically on first load
```

### Loading History
```python
def load_chat_history():
    """Load chat history from SQLite database."""
    # Returns same structure as before: {"chats": {}, "chat_order": []}
    # Maintains backward compatibility
```

### Saving History
```python
def save_chat_history(history_data):
    """Save chat history to SQLite database."""
    # Accepts same structure as before
    # Clears and rewrites all data (simple approach)
```

## ✨ Benefits

### 1. **Data Integrity**
- Foreign key constraints ensure messages belong to valid chats
- ACID transactions prevent data corruption
- Automatic cascade deletion when chat is removed

### 2. **Performance**
- Indexed queries for fast retrieval
- Efficient storage of structured data
- Better handling of large datasets

### 3. **Reliability**
- Less prone to file corruption
- Better concurrent access handling
- Atomic operations

### 4. **Scalability**
- Can add indexes for faster queries
- Easy to add new fields
- Better support for complex queries in future

### 5. **Type Safety**
- Structured schema enforces data types
- JSON fields for complex data (citations, sub-questions)
- Clear separation between chat and message data

## 🧪 Testing

All SQLite functions have been tested:
- ✅ Database initialization
- ✅ Empty history loading
- ✅ Single chat save/load
- ✅ Multiple chats handling
- ✅ Chat deletion
- ✅ Message persistence
- ✅ JSON field serialization (citations, sub-questions, execution_trace)

## 📝 Files Modified

### 1. `demo.py`
- Added `import sqlite3`
- Changed `HISTORY_FILE` to `HISTORY_DB`
- Added `init_database()` function
- Rewrote `load_chat_history()` with SQL queries
- Rewrote `save_chat_history()` with SQL operations

### 2. `.gitignore`
- Added `chat_history.db` to ignore list
- Kept `chat_history.json` for backward compatibility

## 🔄 Migration Path

### If You Have Existing JSON History:

```python
import json
import sqlite3
from pathlib import Path
from demo import save_chat_history

# Load old JSON history
with open("chat_history.json", "r") as f:
    old_history = json.load(f)

# Save to new SQLite database
save_chat_history(old_history)

print("✅ Migration complete!")
```

## 💡 Future Enhancements

With SQLite, we can now easily add:
1. **Search functionality** - Full-text search across messages
2. **Statistics** - Query performance metrics, usage stats
3. **Filters** - Filter chats by method, date, PDF
4. **Pagination** - Load chats on demand instead of all at once
5. **Export** - Export specific chats or date ranges
6. **Backup** - Easy database backup/restore

## 🎯 Backward Compatibility

The in-memory data structure remains identical:
```python
{
    "chats": {
        "chat-id-1": {
            "id": "...",
            "title": "...",
            "method": "...",
            "messages": [...]
        }
    },
    "chat_order": ["chat-id-1", "chat-id-2"]
}
```

All existing UI code works without modification!

## 🚀 How to Use

No changes needed! Just run the app:
```bash
streamlit run demo.py
```

The database will be created automatically on first use.

## 📊 Database Location

`chat_history.db` is stored in the project root directory (same location as `config.yaml`).

## 🔒 Data Safety

- Database is excluded from git via `.gitignore`
- FOREIGN KEY constraints prevent orphaned messages
- All operations use transactions for atomicity
- Error handling prevents data loss

## 🎉 Result

Chat history is now:
- ✅ More reliable (ACID compliance)
- ✅ More efficient (indexed queries)
- ✅ More scalable (structured schema)
- ✅ More maintainable (clear data model)
- ✅ Same API (backward compatible)

