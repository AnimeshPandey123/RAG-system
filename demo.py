"""Streamlit demo for RAG + Query Decomposition Academic QA."""

import streamlit as st
import os
import sys
from pathlib import Path
import yaml
from dotenv import load_dotenv
from datetime import datetime
import json
import uuid
import sqlite3

# Load environment variables from .env file
load_dotenv()

# Fix tokenizers parallelism warning
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.ingestion.pdf_extractor import PDFExtractor
from src.ingestion.chunking import TokenizerChunker
from src.retrieval.vector_store import VectorStore
from src.retrieval.retriever import BaseRetriever, PerSubQuestionRetriever
from src.generation.synthesizer import BaselineGenerator, ProvenanceAwareGenerator
from src.decomposition.planner import QueryPlanner
import requests

# Persistent storage path
HISTORY_DB = Path(__file__).parent / "chat_history.db"


def init_database():
    """Initialize SQLite database with required tables."""
    conn = sqlite3.connect(HISTORY_DB)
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
    
    # Migration: Add collection_name column if it doesn't exist (for existing databases)
    try:
        cursor.execute("SELECT collection_name FROM chats LIMIT 1")
    except sqlite3.OperationalError:
        # Column doesn't exist, add it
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
            execution_trace TEXT,
            FOREIGN KEY (chat_id) REFERENCES chats (id) ON DELETE CASCADE
        )
    """)
    
    conn.commit()
    conn.close()


def load_chat_history():
    """Load chat history from SQLite database."""
    init_database()
    
    try:
        conn = sqlite3.connect(HISTORY_DB)
        cursor = conn.cursor()
        
        # Load chats
        cursor.execute("SELECT * FROM chats ORDER BY order_index")
        chat_rows = cursor.fetchall()
        
        chats = {}
        chat_order = []
        
        for row in chat_rows:
            chat_id, title, method, pdf_name, collection_name, created_at, last_updated, order_index = row
            
            # Load messages for this chat
            cursor.execute("SELECT * FROM messages WHERE chat_id = ? ORDER BY id", (chat_id,))
            message_rows = cursor.fetchall()
            
            messages = []
            for msg_row in message_rows:
                msg_id, _, question, answer, timestamp, msg_method, citations, sub_questions, execution_trace = msg_row
                message = {
                    'question': question,
                    'answer': answer,
                    'timestamp': timestamp,
                    'method': msg_method
                }
                
                # Parse JSON fields
                if citations:
                    message['citations'] = json.loads(citations)
                if sub_questions:
                    message['sub_questions'] = json.loads(sub_questions)
                if execution_trace:
                    message['execution_trace'] = json.loads(execution_trace)
                
                messages.append(message)
            
            chats[chat_id] = {
                'id': chat_id,
                'title': title,
                'method': method,
                'pdf_name': pdf_name,
                'collection_name': collection_name,
                'created_at': created_at,
                'last_updated': last_updated,
                'messages': messages
            }
            chat_order.append(chat_id)
        
        conn.close()
        return {"chats": chats, "chat_order": chat_order}
    
    except Exception as e:
        print(f"Error loading chat history: {e}")
        return {"chats": {}, "chat_order": []}


def save_chat_history(history_data):
    """Save chat history to SQLite database."""
    try:
        conn = sqlite3.connect(HISTORY_DB)
        cursor = conn.cursor()
        
        # Clear existing data
        cursor.execute("DELETE FROM messages")
        cursor.execute("DELETE FROM chats")
        
        # Save chats
        for order_index, chat_id in enumerate(history_data["chat_order"]):
            if chat_id in history_data["chats"]:
                chat = history_data["chats"][chat_id]
                cursor.execute("""
                    INSERT INTO chats (id, title, method, pdf_name, collection_name, created_at, last_updated, order_index)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    chat['id'],
                    chat['title'],
                    chat['method'],
                    chat.get('pdf_name'),
                    chat.get('collection_name'),
                    chat['created_at'],
                    chat['last_updated'],
                    order_index
                ))
                
                # Save messages for this chat
                for message in chat['messages']:
                    citations = json.dumps(message.get('citations', [])) if message.get('citations') else None
                    sub_questions = json.dumps(message.get('sub_questions', [])) if message.get('sub_questions') else None
                    execution_trace = json.dumps(message.get('execution_trace', [])) if message.get('execution_trace') else None
                    
                    cursor.execute("""
                        INSERT INTO messages (chat_id, question, answer, timestamp, method, citations, sub_questions, execution_trace)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        chat_id,
                        message['question'],
                        message['answer'],
                        message['timestamp'],
                        message['method'],
                        citations,
                        sub_questions,
                        execution_trace
                    ))
        
        conn.commit()
        conn.close()
    
    except Exception as e:
        print(f"Error saving chat history: {e}")


def create_new_chat(method, pdf_name, collection_name):
    """Create a new chat session with vector store collection."""
    chat_id = str(uuid.uuid4())
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return {
        "id": chat_id,
        "title": f"New Chat - {method}",
        "method": method,
        "pdf_name": pdf_name,
        "collection_name": collection_name,
        "created_at": timestamp,
        "messages": [],
        "last_updated": timestamp
    }


def get_chat_title(chat):
    """Generate a title for the chat based on first question."""
    if chat["messages"]:
        first_q = chat["messages"][0]["question"]
        title = first_q[:50] + "..." if len(first_q) > 50 else first_q
        return title
    return chat["title"]


def load_config():
    """Load configuration."""
    config_path = Path("config.yaml")
    if config_path.exists():
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    return {}


def load_vector_store(collection_name, config):
    """Load existing vector store from ChromaDB collection."""
    embedding_provider = config.get('embeddings', {}).get('provider', 'openai')
    ollama_base_url = config.get('ollama', {}).get('base_url') if embedding_provider == 'ollama' else None
    
    vector_store = VectorStore(
        persist_directory="./chroma_db",
        collection_name=collection_name,
        embedding_model=config.get('embeddings', {}).get('model', 'text-embedding-3-small'),
        embedding_provider=embedding_provider,
        ollama_base_url=ollama_base_url,
        auto_clear=False
    )
    
    # Load existing collection (don't create new)
    from langchain_chroma import Chroma
    vector_store.vectorstore = Chroma(
        client=vector_store.client,
        collection_name=collection_name,
        embedding_function=vector_store.embeddings,
        persist_directory=vector_store.persist_directory
    )
    
    return vector_store


def process_pdf(pdf_file, config, chat_id):
    """Process PDF and create vector store with unique collection per chat."""
    # Save uploaded file temporarily
    temp_path = f"/tmp/{pdf_file.name}"
    with open(temp_path, "wb") as f:
        f.write(pdf_file.getbuffer())
    
    # Extract PDF
    extractor = PDFExtractor(
        min_text_length=config.get('pdf_extraction', {}).get('min_text_length', 100),
        min_text_density=config.get('pdf_extraction', {}).get('min_text_density', 0.5),
        extract_sections=config.get('pdf_extraction', {}).get('extract_sections', True)
    )
    
    pdf_data = extractor.extract_with_metadata(temp_path)
    
    # Chunk text
    chunker = TokenizerChunker(
        chunk_size=config.get('chunking', {}).get('chunk_size', 512),
        chunk_overlap=config.get('chunking', {}).get('chunk_overlap', 100),
        encoding_name=config.get('chunking', {}).get('encoding_name', 'cl100k_base')
    )
    
    chunks = chunker.chunk_pages(pdf_data['pages'], pdf_data['paper_id'])
    
    # Create unique collection per chat
    collection_name = f"chat_{chat_id}"
    
    # Create vector store
    embedding_provider = config.get('embeddings', {}).get('provider', 'openai')
    ollama_base_url = config.get('ollama', {}).get('base_url') if embedding_provider == 'ollama' else None
    
    vector_store = VectorStore(
        persist_directory="./chroma_db",
        collection_name=collection_name,  # Unique per chat
        embedding_model=config.get('embeddings', {}).get('model', 'text-embedding-3-small'),
        embedding_provider=embedding_provider,
        ollama_base_url=ollama_base_url,
        auto_clear=False  # Don't auto-clear (persistent)
    )
    
    vector_store.create_collection()
    vector_store.add_chunks(chunks)
    
    return vector_store, pdf_data['paper_id'], collection_name


def main():
    """Main Streamlit app."""
    st.set_page_config(
        page_title="Academic Paper QA",
        page_icon="📄",
        layout="wide"
    )
    
    st.title("📄 RAG + Query Decomposition for Academic Paper QA")
    
    config = load_config()
    
    # Initialize session state
    if 'history_data' not in st.session_state:
        st.session_state.history_data = load_chat_history()
    
    if 'current_chat_id' not in st.session_state:
        st.session_state.current_chat_id = None
    
    if 'last_method' not in st.session_state:
        st.session_state.last_method = None
    
    if 'pdf_name' not in st.session_state:
        st.session_state.pdf_name = None
    
    # Auto-load vector store for current chat on app start
    if 'vector_store' not in st.session_state:
        current_chat_id = st.session_state.current_chat_id
        if current_chat_id and current_chat_id in st.session_state.history_data.get("chats", {}):
            current_chat = st.session_state.history_data["chats"][current_chat_id]
            if current_chat.get("collection_name"):
                try:
                    st.session_state.vector_store = load_vector_store(
                        current_chat["collection_name"], config
                    )
                    st.session_state.pdf_name = current_chat.get("pdf_name")
                except Exception:
                    st.session_state.vector_store = None
            else:
                st.session_state.vector_store = None
        else:
            st.session_state.vector_store = None
    
    # Create two columns: left sidebar for chats, main area for content
    col_chat, col_main = st.columns([1, 3])
    
    # Left panel for chat history
    with col_chat:
        st.markdown("### 💬 Chat History")
        
        # Debug: Show loaded data count
        total_chats = len(st.session_state.history_data.get("chat_order", []))
        if total_chats > 0:
            st.caption(f"📂 {total_chats} chat(s) loaded")
        
        # Initialize show_new_chat_dialog if not exists
        if 'show_new_chat_dialog' not in st.session_state:
            st.session_state.show_new_chat_dialog = False
        
        # Buttons row
        col_new, col_refresh = st.columns([2, 1])
        with col_new:
            if st.button("➕ New Chat", use_container_width=True, type="primary"):
                st.session_state.show_new_chat_dialog = True
                st.rerun()
        
        with col_refresh:
            if st.button("🔄", use_container_width=True, help="Refresh history from database"):
                # Reload from database
                st.session_state.history_data = load_chat_history()
                st.rerun()
        
        # New chat dialog with PDF upload
        if st.session_state.show_new_chat_dialog:
            st.divider()
            st.markdown("#### 📤 Create New Chat")
            
            # Method selection in dialog
            method_options = [
                "B0 - Standard RAG",
                "B1 - Parallel Decomposition",
                "B2 - Executable Decomposition (with state)",
                "B2-NoState - Sequential (no state)"
            ]
            selected_method = st.selectbox("Choose RAG Method:", method_options, key="new_chat_method")
            
            new_chat_pdf = st.file_uploader("Choose a PDF file", type="pdf", key="new_chat_pdf")
            
            col_create, col_cancel = st.columns(2)
            with col_cancel:
                if st.button("Cancel", use_container_width=True):
                    st.session_state.show_new_chat_dialog = False
                    st.rerun()
            
            if new_chat_pdf:
                with col_create:
                    if st.button("Create Chat", use_container_width=True, type="primary"):
                        with st.spinner("Processing PDF..."):
                            try:
                                # Generate chat ID first
                                temp_chat_id = str(uuid.uuid4())
                                
                                # Process PDF and create vector store
                                vector_store, paper_id, collection_name = process_pdf(new_chat_pdf, config, temp_chat_id)
                                
                                # Create chat with selected method and collection_name
                                new_chat = create_new_chat(selected_method, new_chat_pdf.name, collection_name)
                                new_chat["id"] = temp_chat_id  # Use the same ID
                                
                                # Save to history
                                st.session_state.history_data["chats"][new_chat["id"]] = new_chat
                                st.session_state.history_data["chat_order"].insert(0, new_chat["id"])
                                st.session_state.current_chat_id = new_chat["id"]
                                st.session_state.last_method = new_chat["method"]
                                st.session_state.vector_store = vector_store
                                st.session_state.pdf_name = new_chat_pdf.name
                                save_chat_history(st.session_state.history_data)
                                
                                # Close dialog
                                st.session_state.show_new_chat_dialog = False
                                st.success(f"✅ Chat created with {new_chat_pdf.name}!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"❌ Error: {e}")
        
        st.divider()
        
        # Display chat list
        if st.session_state.history_data["chat_order"]:
            for chat_id in st.session_state.history_data["chat_order"]:
                if chat_id in st.session_state.history_data["chats"]:
                    chat = st.session_state.history_data["chats"][chat_id]
                    title = get_chat_title(chat)
                    
                    # Highlight current chat
                    is_current = (chat_id == st.session_state.current_chat_id)
                    
                    col1, col2 = st.columns([5, 1])
                    with col1:
                        if st.button(
                            f"{'📍' if is_current else '💬'} {title}",
                            key=f"chat_{chat_id}",
                            use_container_width=True,
                            type="primary" if is_current else "secondary"
                        ):
                            st.session_state.current_chat_id = chat_id
                            st.session_state.last_method = chat["method"]
                            
                            # Auto-load vector store for this chat
                            if chat.get("collection_name"):
                                try:
                                    st.session_state.vector_store = load_vector_store(chat["collection_name"], config)
                                    st.session_state.pdf_name = chat.get("pdf_name")
                                except Exception as e:
                                    st.error(f"Error loading vector store: {e}")
                                    st.session_state.vector_store = None
                            else:
                                st.session_state.vector_store = None
                            
                            st.rerun()
                    
                    with col2:
                        if st.button("🗑️", key=f"del_{chat_id}", help="Delete chat"):
                            # Delete chat
                            del st.session_state.history_data["chats"][chat_id]
                            st.session_state.history_data["chat_order"].remove(chat_id)
                            if st.session_state.current_chat_id == chat_id:
                                st.session_state.current_chat_id = None
                            save_chat_history(st.session_state.history_data)
                            st.rerun()
                    
                    # Show chat info
                    st.caption(f"Method: {chat['method'][:15]}...")
                    st.caption(f"{len(chat['messages'])} message(s)")
                    st.divider()
        else:
            st.info("No chats yet. Click 'New Chat' to start!")
        
        # Clear all chats button
        if st.session_state.history_data["chat_order"]:
            st.divider()
            if st.button("🗑️ Clear All Chats", use_container_width=True):
                st.session_state.history_data = {"chats": {}, "chat_order": []}
                st.session_state.current_chat_id = None
                save_chat_history(st.session_state.history_data)
                st.rerun()
    
    # Main content area
    with col_main:
        # Get current chat
        current_chat = None
        if st.session_state.current_chat_id and st.session_state.current_chat_id in st.session_state.history_data["chats"]:
            current_chat = st.session_state.history_data["chats"][st.session_state.current_chat_id]
        
        # Sidebar for configuration
        with st.sidebar:
            st.header("Configuration")
            
            # Get initial method from current chat or default
            if current_chat:
                # Method is fixed for existing chats
                mode = current_chat["method"]
                st.info(f"🔒 Method: **{mode}**")
                st.caption("Method is set at chat creation. Create a new chat to use a different method.")
                st.session_state.last_method = mode
            else:
                # Allow selection only when no chat is active
                method_options = [
                    "B0 - Standard RAG",
                    "B1 - Parallel Decomposition",
                    "B2 - Executable Decomposition (with state)",
                    "B2-NoState - Sequential (no state)"
                ]
                mode = st.selectbox(
                    "RAG Method (for new chats)",
                    method_options,
                    index=0
                )
        
        # LLM Provider selection
        provider = st.selectbox(
            "LLM Provider",
            ["openai", "ollama"],
            index=0 if config.get('llm', {}).get('provider', 'openai') == 'openai' else 1
        )
        
        if provider == "ollama":
            ollama_url = st.text_input(
                "Ollama Base URL",
                value=config.get('ollama', {}).get('base_url', 'http://localhost:11434')
            )
            # Check Ollama connection
            try:
                response = requests.get(f"{ollama_url}/api/tags", timeout=2)
                if response.status_code == 200:
                    st.success("✓ Ollama connected")
                else:
                    st.warning("⚠ Ollama may not be running")
            except:
                st.error("✗ Cannot connect to Ollama")
        
        use_hybrid = st.checkbox("Use Hybrid Retrieval", value=False)
        use_reranking = st.checkbox("Use Reranking", value=False)
    
        # Update config with selected provider (available for all methods below)
        updated_config = {**config, 'llm': {**config.get('llm', {}), 'provider': provider}}
        
        # Display current chat info and messages
        if current_chat:
            # Show chat info banner
            chat_info_col1, chat_info_col2 = st.columns([3, 1])
            with chat_info_col1:
                st.markdown(f"### 💬 {get_chat_title(current_chat)}")
                st.caption(f"Method: **{current_chat['method']}** | Messages: **{len(current_chat['messages'])}**")
            with chat_info_col2:
                if current_chat.get("pdf_name"):
                    st.caption(f"📄 {current_chat['pdf_name']}")
            
            st.divider()
            
            # Display messages
            if current_chat["messages"]:
                for msg in current_chat["messages"]:
                    # Question
                    with st.chat_message("user"):
                        st.write(msg["question"])
                        st.caption(f"*{msg['timestamp']}*")
                    
                    # Answer
                    with st.chat_message("assistant"):
                        st.write(msg["answer"])
                        if msg.get("citations"):
                            with st.expander("📚 Citations"):
                                for citation in msg["citations"]:
                                    st.write(f"- {citation.get('text', 'N/A')}")
                        if msg.get("sub_questions"):
                            with st.expander("🔎 Sub-Questions"):
                                for i, sq in enumerate(msg["sub_questions"], 1):
                                    st.write(f"{i}. {sq}")
                st.divider()
        
        # Show PDF info and status
        if current_chat:
            if current_chat.get("collection_name"):
                # Chat has persistent vector store - no upload needed
                st.success(f"✅ PDF ready: **{current_chat.get('pdf_name', 'Unknown')}**")
                st.caption("Vector store loaded from disk - ready to answer questions!")
                vector_store = st.session_state.vector_store
            else:
                # Legacy chat without collection_name - needs migration
                st.warning("⚠️ Legacy Chat")
                st.info("This chat was created before persistence was enabled. Please create a new chat to use the improved experience!")
                vector_store = None
        else:
            # No chat selected
            st.info("👈 Select a chat or create a new one to get started!")
            vector_store = None
        
        # Question input (always show if we have a vector store)
        if vector_store is not None:
            if current_chat and current_chat["messages"]:
                st.header("➕ Continue Conversation")
                st.info("💡 Your new question will be added to this chat's history.")
            else:
                st.header("Ask a Question")
            
            question = st.text_area(
                "Enter your question about the paper:",
                height=100,
                placeholder="e.g., What are the main contributions of this paper and what are its limitations?",
                key="question_input"
            )
            
            # Generate button
            button_text = "➕ Add to Conversation" if (current_chat and current_chat["messages"]) else "🚀 Generate Answer"
            if st.button(button_text, type="primary", use_container_width=True, disabled=not question):
                # Must have a chat to ask questions
                if not current_chat:
                    st.error("❌ No chat selected! Please create a new chat first.")
                    return
                
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                mode = current_chat["method"]  # Use chat's method
                
                # B0 - Standard RAG
                if "B0" in mode:
                    with st.spinner("🔍 Generating answer with Standard RAG..."):
                        try:
                            retriever = BaseRetriever(vector_store, k=5)
                            generator = BaselineGenerator(
                                retriever.retriever,
                                llm_model=updated_config.get('llm', {}).get('generation_model', 'gpt-4'),
                                provider=provider,
                                config=updated_config
                            )
                            result = generator.generate(question)
                            
                            # Add message to chat
                            current_chat["messages"].append({
                                'question': question,
                                'answer': result['answer'],
                                'timestamp': timestamp,
                                'method': mode,
                                'citations': result.get('citations', [])
                            })
                            current_chat["last_updated"] = timestamp
                            current_chat["title"] = get_chat_title(current_chat)
                            save_chat_history(st.session_state.history_data)
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error: {e}")
                
                # B1 - Parallel Decomposition
                elif "B1" in mode:
                    with st.spinner("🔍 Generating answer with Parallel Decomposition..."):
                        try:
                            # Decompose query
                            planner = QueryPlanner(
                                llm_model=updated_config.get('llm', {}).get('decomposition_model', 'gpt-4'),
                                provider=provider,
                                config=updated_config
                            )
                            sub_questions = planner.decompose(question)
                            
                            # Generate answer
                            base_retriever = BaseRetriever(vector_store, k=5)
                            per_subq_retriever = PerSubQuestionRetriever(base_retriever)
                            generator = ProvenanceAwareGenerator(
                                per_subq_retriever,
                                llm_model=updated_config.get('llm', {}).get('generation_model', 'gpt-4'),
                                provider=provider,
                                config=updated_config
                            )
                            
                            sub_q_dicts = [
                                {
                                    "dimension": sq.dimension,
                                    "sub_question": sq.sub_question,
                                    "expected_evidence_type": sq.expected_evidence_type,
                                    "stop_condition": sq.stop_condition,
                                    "order": sq.order
                                }
                                for sq in sub_questions
                            ]
                            
                            result = generator.generate_structured(question, sub_q_dicts)
                            
                            # Add message to chat
                            current_chat["messages"].append({
                                'question': question,
                                'answer': result['answer'],
                                'timestamp': timestamp,
                                'method': mode,
                                'citations': result.get('citations', []),
                                'sub_questions': [sq.sub_question for sq in sub_questions]
                            })
                            current_chat["last_updated"] = timestamp
                            current_chat["title"] = get_chat_title(current_chat)
                            save_chat_history(st.session_state.history_data)
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error: {e}")
                
                # B2 - Executable Decomposition (with state)
                elif "B2 -" in mode and "NoState" not in mode:
                    with st.spinner("🔍 Generating answer with Executable Decomposition (with state)..."):
                        try:
                            from src.generation.executor import ExecutableDecompositionGenerator
                            
                            # Decompose query
                            planner = QueryPlanner(
                                llm_model=updated_config.get('llm', {}).get('decomposition_model', 'gpt-4'),
                                provider=provider,
                                config=updated_config
                            )
                            sub_questions = planner.decompose(question)
                            
                            # Execute with state - wrap BaseRetriever in PerSubQuestionRetriever
                            base_retriever = BaseRetriever(vector_store, k=5)
                            per_subq_retriever = PerSubQuestionRetriever(base_retriever)
                            generator = ExecutableDecompositionGenerator(
                                retriever=per_subq_retriever,
                                use_state_passing=True,  # B2 uses state passing
                                provider=provider,
                                config=updated_config
                            )
                            
                            sub_q_dicts = [
                                {
                                    "dimension": sq.dimension,
                                    "sub_question": sq.sub_question,
                                    "expected_evidence_type": sq.expected_evidence_type,
                                    "stop_condition": sq.stop_condition,
                                    "order": sq.order
                                }
                                for sq in sub_questions
                            ]
                            
                            result = generator.generate(question, sub_q_dicts)
                            
                            # Add message to chat
                            current_chat["messages"].append({
                                'question': question,
                                'answer': result['answer'],
                                'timestamp': timestamp,
                                'method': mode,
                                'citations': result.get('citations', []),
                                'sub_questions': [sq.sub_question for sq in sub_questions],
                                'execution_trace': result.get('execution_trace', [])
                            })
                            current_chat["last_updated"] = timestamp
                            current_chat["title"] = get_chat_title(current_chat)
                            save_chat_history(st.session_state.history_data)
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error: {e}")
                
                # B2-NoState - Sequential (no state)
                elif "B2-NoState" in mode:
                    with st.spinner("🔍 Generating answer with Sequential Decomposition (no state)..."):
                        try:
                            from src.generation.executor import ExecutableDecompositionGenerator
                            
                            # Decompose query
                            planner = QueryPlanner(
                                llm_model=updated_config.get('llm', {}).get('decomposition_model', 'gpt-4'),
                                provider=provider,
                                config=updated_config
                            )
                            sub_questions = planner.decompose(question)
                            
                            # Execute without state - wrap BaseRetriever in PerSubQuestionRetriever
                            base_retriever = BaseRetriever(vector_store, k=5)
                            per_subq_retriever = PerSubQuestionRetriever(base_retriever)
                            generator = ExecutableDecompositionGenerator(
                                retriever=per_subq_retriever,
                                use_state_passing=False,  # B2-NoState does NOT use state passing
                                provider=provider,
                                config=updated_config
                            )
                            
                            sub_q_dicts = [
                                {
                                    "dimension": sq.dimension,
                                    "sub_question": sq.sub_question,
                                    "expected_evidence_type": sq.expected_evidence_type,
                                    "stop_condition": sq.stop_condition,
                                    "order": sq.order
                                }
                                for sq in sub_questions
                            ]
                            
                            result = generator.generate(question, sub_q_dicts)
                            
                            # Add message to chat
                            current_chat["messages"].append({
                                'question': question,
                                'answer': result['answer'],
                                'timestamp': timestamp,
                                'method': mode,
                                'citations': result.get('citations', []),
                                'sub_questions': [sq.sub_question for sq in sub_questions]
                            })
                            current_chat["last_updated"] = timestamp
                            current_chat["title"] = get_chat_title(current_chat)
                            save_chat_history(st.session_state.history_data)
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error: {e}")
        else:
            # No vector store available - show reminder
            st.divider()
            if current_chat and current_chat.get("pdf_name"):
                st.caption(f"💡 Upload **{current_chat['pdf_name']}** above to continue this conversation")
            elif current_chat:
                st.caption("💡 Upload a PDF above to start asking questions")
            else:
                st.caption("👈 Click '➕ New Chat' in the sidebar and upload a PDF to get started")


if __name__ == "__main__":
    main()

