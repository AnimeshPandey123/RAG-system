# Chat Interface Guide

## 🎉 New ChatGPT-Style Interface

The frontend has been completely redesigned with a ChatGPT-style chat interface featuring persistent history and easy chat management.

---

## ✨ Key Features

### 1. **Persistent History** 💾
- Chats are saved to `chat_history.json`
- History survives browser refresh and app restart
- Never lose your Q&A conversations

### 2. **Left Sidebar Chat List** 💬
- All chats displayed in left panel
- Quick access to any previous chat
- Click to switch between chats instantly

### 3. **Automatic New Chat on Method Change** 🔄
- Switching RAG methods creates a new chat automatically
- Each chat maintains its method consistently
- Prevents mixing different methodologies in one conversation

### 4. **Individual Chat Management** 🗂️
- Create new chats anytime
- Delete individual chats
- Clear all chats with one click

---

## 🎨 UI Layout

```
┌─────────────────────────────────────────────────────────┐
│  Left Panel (Chat List) │ Main Content Area             │
├─────────────────────────┼───────────────────────────────┤
│ ➕ New Chat             │ 📄 RAG + Query Decomposition  │
│ ─────────────────────   │                               │
│ 📍 Current Chat Title   │ [Configuration Sidebar →]     │
│ 💬 Method: B0           │                               │
│ 📝 3 messages           │ Upload PDF                    │
│ ─────────────────────   │ ─────────────────────────    │
│                         │                               │
│ 💬 Previous Chat 1      │ 💬 Conversation              │
│ 💬 Method: B1           │ ┌─────────────────────────┐  │
│ 📝 2 messages           │ │ User: Question 1        │  │
│ ─────────────────────   │ │ Assistant: Answer 1     │  │
│                         │ ├─────────────────────────┤  │
│ 💬 Previous Chat 2      │ │ User: Question 2        │  │
│ 💬 Method: B2           │ │ Assistant: Answer 2     │  │
│ 📝 5 messages           │ └─────────────────────────┘  │
│ ─────────────────────   │                               │
│                         │ Ask a Question                │
│ 🗑️ Clear All Chats     │ [Text Area]                  │
│                         │ [Generate Answer Button]      │
└─────────────────────────┴───────────────────────────────┘
```

---

## 🚀 How to Use

### Starting Fresh

1. **Launch the app:**
   ```bash
   streamlit run demo.py
   ```

2. **You'll see:**
   - Left panel: "No chats yet. Click 'New Chat' to start!"
   - Main area: Title and configuration

3. **Click "➕ New Chat"**
   - Creates a new chat
   - Default method: B0 - Standard RAG
   - Chat appears in left panel

### Uploading PDF

1. **Upload your PDF** in the main area
2. **PDF info** shows in current chat info (right sidebar)
3. **Ready to ask questions!**

### Asking Questions

1. **Type your question** in the text area
2. **Click "Generate Answer"**
3. **See the conversation:**
   - Your question appears in a user message bubble
   - Answer appears in an assistant message bubble
   - Expandable sections for citations, sub-questions, etc.
4. **Message saved automatically** to current chat

### Switching Between Chats

1. **Click any chat** in the left panel
2. **Chat loads instantly:**
   - All previous messages shown
   - Method automatically set to that chat's method
   - PDF info displayed (if set)
3. **Continue conversation** from where you left off

### Creating New Chats

**Method 1: Manual**
- Click "➕ New Chat" button anytime
- Creates fresh chat with default method

**Method 2: Automatic (Method Change)**
- Change RAG method in configuration
- App detects method change
- Automatically creates new chat with new method
- Shows notification: "🔄 Method changed! Created new chat with [Method]"

### Deleting Chats

**Individual Chat:**
1. Find the chat in left panel
2. Click 🗑️ button next to it
3. Chat deleted immediately

**All Chats:**
1. Scroll to bottom of left panel
2. Click "🗑️ Clear All Chats"
3. All chats deleted
4. Start fresh!

---

## 🎯 Workflows

### Workflow 1: Single Paper Analysis

```
1. Click "➕ New Chat"
2. Upload paper PDF
3. Ask Question 1 → Get Answer 1
4. Ask Question 2 → Get Answer 2
5. Ask Question 3 → Get Answer 3
6. All Q&A saved in this chat
7. Switch to different chat or create new one
8. Come back anytime by clicking the chat
```

### Workflow 2: Comparing Methods

```
1. Click "➕ New Chat" (uses B0 by default)
2. Upload PDF
3. Ask question → Get B0 answer
4. Change method to B1 in config
   → New chat created automatically!
5. Upload same PDF
6. Ask same question → Get B1 answer
7. Click first chat to see B0 answer
8. Click second chat to see B1 answer
9. Compare answers easily!
```

### Workflow 3: Multiple Papers

```
1. Click "➕ New Chat"
2. Upload Paper 1
3. Ask questions about Paper 1
4. Click "➕ New Chat"
5. Upload Paper 2
6. Ask questions about Paper 2
7. Click first chat to review Paper 1
8. Click second chat to review Paper 2
9. Each paper has its own chat history!
```

### Workflow 4: Using "All Methods"

```
1. Click "➕ New Chat"
2. Select "All Methods (Compare)"
3. Upload PDF
4. Ask important question
5. Wait for all 4 methods to complete
6. Review comparison in tabs
7. Chat saves comparison results
8. Click chat later to review comparison
```

---

## 📊 Chat Management

### Chat Titles

**Automatic Titles:**
- New chats: "New Chat - [Method]"
- After first question: First 50 characters of question
- Example: "What are the main contributions of thi..."

**What's Displayed:**
```
💬 Chat Title (truncated)
Method: B0 - Stand...
3 message(s)
```

### Chat Ordering

- **Newest first** (top of list)
- Recently updated chats don't reorder
- New chats always appear at top

### Current Chat Indicator

- **📍 icon** for currently selected chat
- **Blue button** (primary) for current chat
- **Gray button** (secondary) for other chats

---

## 💾 Persistent Storage

### Storage Location
```
AI-Researcher/
└── chat_history.json
```

### Data Structure
```json
{
  "chats": {
    "chat-uuid-1": {
      "id": "uuid",
      "title": "What are the contributions...",
      "method": "B0 - Standard RAG",
      "pdf_name": "paper.pdf",
      "created_at": "2026-01-01 12:00:00",
      "last_updated": "2026-01-01 12:30:00",
      "messages": [
        {
          "question": "...",
          "answer": "...",
          "timestamp": "...",
          "citations": [...],
          ...
        }
      ]
    }
  },
  "chat_order": ["chat-uuid-1", "chat-uuid-2", ...]
}
```

### What's Saved
- ✅ All questions and answers
- ✅ Method used
- ✅ PDF name
- ✅ Timestamps
- ✅ Citations, sub-questions, execution traces
- ✅ Metadata for each message

### What's NOT Saved
- ❌ The vector store (PDFs must be re-uploaded)
- ❌ LLM provider settings
- ❌ Advanced options (hybrid, reranking)

---

## 🔧 Configuration

### Right Sidebar (Configuration)

**Sections:**
1. **RAG Method**
   - Radio buttons for method selection
   - Current chat's method pre-selected
   - Changing method creates new chat

2. **LLM Configuration**
   - Provider: OpenAI or Ollama
   - Ollama URL (if selected)
   - Connection status

3. **Advanced Options**
   - Hybrid retrieval
   - Reranking

4. **Current Chat Info**
   - Number of messages
   - Method (truncated)
   - PDF name (if uploaded)

---

## 🎨 Chat Message Format

### User Messages
```
┌─────────────────────────────┐
│ 👤 User                     │
│ What are the contributions? │
│ 2026-01-01 12:00:00        │
└─────────────────────────────┘
```

### Assistant Messages
```
┌─────────────────────────────┐
│ 🤖 Assistant                │
│ The main contributions...   │
│                             │
│ ▼ 📚 Citations (expandable) │
│ ▼ 🔎 Sub-Questions         │
└─────────────────────────────┘
```

---

## ⚡ Automatic Behaviors

### Auto New Chat on Method Change

**Trigger:** Change RAG method while in a chat

**Behavior:**
1. Detects method is different from current chat
2. Creates new chat automatically
3. Sets new chat's method to selected method
4. Shows info message
5. Current chat becomes the new chat

**Why?**
- Prevents mixing different methods in one chat
- Keeps conversations organized
- Makes comparison easier

### Auto Chat Title Update

**Trigger:** First question in a new chat

**Behavior:**
1. Chat starts with generic title
2. After first question answered
3. Title updates to first 50 chars of question
4. Saved automatically

---

## 💡 Tips & Best Practices

### Organization Tips

1. **One Paper Per Chat**
   - Create new chat for each paper
   - Easier to track questions per paper
   - Can compare papers by switching chats

2. **One Method Per Chat**
   - Let app create new chats when changing methods
   - Compare method results by switching chats
   - Cleaner conversation history

3. **Descriptive First Questions**
   - First question becomes chat title
   - Use descriptive questions
   - Example: "Analysis of Smith2023 paper" vs "What is this?"

4. **Regular Cleanup**
   - Delete old/test chats
   - Keep only important conversations
   - Use "Clear All" for fresh start

### Performance Tips

1. **Chat Loading**
   - Large chats (50+ messages) may load slowly
   - Consider creating new chat after 20-30 questions

2. **Storage**
   - `chat_history.json` grows over time
   - Backup important chats
   - Delete old chats to reduce file size

3. **PDF Re-upload**
   - PDFs not saved in history
   - Must re-upload when switching chats
   - Consider keeping PDFs open in file explorer

---

## ❓ FAQ

### General

**Q: Where is chat history saved?**
A: In `chat_history.json` in the project root directory.

**Q: Does history persist after closing the browser?**
A: Yes! History is saved to disk and loads on app restart.

**Q: Can I export my chat history?**
A: The `chat_history.json` file is plain JSON. Copy it to back up or share.

**Q: What happens if I delete `chat_history.json`?**
A: All chats are lost. The file will be recreated empty on next use.

### Chat Management

**Q: How many chats can I have?**
A: No limit, but performance may degrade with 100+ chats.

**Q: Can I rename a chat?**
A: Not through UI yet. Edit `chat_history.json` manually (advanced).

**Q: Can I merge chats?**
A: Not currently supported. Feature for future enhancement.

**Q: Can I reorder chats?**
A: Not directly. Newest chats always appear at top.

### Method Changes

**Q: Why does changing method create a new chat?**
A: To keep methods separate and make comparison easier.

**Q: Can I use multiple methods in one chat?**
A: Not recommended. Create separate chats for each method.

**Q: Can I disable auto-new-chat on method change?**
A: Not currently. This behavior ensures clean organization.

### Messages

**Q: Can I edit a message after sending?**
A: Not currently supported. Feature for future enhancement.

**Q: Can I delete individual messages?**
A: Not currently. You can delete the entire chat.

**Q: Are images supported in messages?**
A: Not yet. Text-only for now.

---

## 🐛 Troubleshooting

### Chats Not Loading

**Problem:** Left panel shows no chats but you had chats before

**Solutions:**
1. Check if `chat_history.json` exists in project root
2. Open `chat_history.json` and verify it's valid JSON
3. Look for error messages in terminal
4. Restart the app

### Chat Not Switching

**Problem:** Clicking a chat doesn't switch to it

**Solutions:**
1. Check if chat still exists (not deleted)
2. Refresh browser page
3. Check terminal for errors
4. Restart app

### New Chat Not Creating

**Problem:** "New Chat" button doesn't work

**Solutions:**
1. Check terminal for errors
2. Verify write permissions on project folder
3. Restart app

### Messages Not Appearing

**Problem:** Asked question but message doesn't show in chat

**Solutions:**
1. Check if answer generation completed successfully
2. Look for error messages
3. Refresh page (chat should reload from saved file)
4. Check `chat_history.json` to see if message was saved

### Method Change Not Creating New Chat

**Problem:** Changed method but no new chat created

**Solutions:**
1. Ensure you're in an existing chat first
2. Try creating a new chat manually
3. Check terminal for errors

---

## 🎨 Customization

### Changing Chat Panel Width

In `demo.py`, find this line:
```python
col_chat, col_main = st.columns([1, 3])
```

Adjust the ratio:
- `[1, 4]` - Narrower chat panel
- `[1, 2]` - Wider chat panel
- `[1, 3]` - Default (balanced)

### Changing Chat Title Length

In `demo.py`, find the `get_chat_title` function:
```python
title = first_q[:50] + "..." if len(first_q) > 50 else first_q
```

Change `50` to your preferred length.

---

## 📚 Related Documentation

- **Chat Interface Guide** (this file)
- `NEW_FEATURES.md` - Previous feature documentation
- `FRONTEND_USAGE.md` - General frontend usage
- `QUICK_REFERENCE.md` - Quick reference card

---

## ✅ Summary

**New Chat Interface Features:**
- ✅ Persistent chat history (survives reloads)
- ✅ ChatGPT-style left sidebar
- ✅ Click to switch between chats
- ✅ Auto new chat on method change
- ✅ Individual chat management
- ✅ Clean, organized conversations

**Benefits:**
- Never lose your Q&A history
- Easy comparison between methods
- Better organization for multiple papers
- Professional chat interface
- Intuitive navigation

**Ready to use!** 🚀

```bash
streamlit run demo.py
```

---

**Last Updated:** January 2, 2026  
**Version:** 3.0 (Chat Interface)  
**Status:** ✅ Complete and Functional

