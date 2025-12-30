"""Vector store setup using ChromaDB with LangChain integration."""

import chromadb
from chromadb.config import Settings
from typing import List, Optional
import os

# Fix tokenizers parallelism warning
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

# LangChain imports - latest version structure
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings


class VectorStore:
    """Manages vector store for document embeddings."""
    
    def __init__(
        self,
        persist_directory: str = "./chroma_db",
        collection_name: str = "academic_papers",
        embedding_model: str = "text-embedding-3-small",
        embedding_provider: str = "openai",
        ollama_base_url: Optional[str] = None,
        auto_clear: bool = True
    ):
        """
        Initialize vector store.
        
        Args:
            persist_directory: Directory to persist ChromaDB
            collection_name: Name of the collection
            embedding_model: Embedding model name
            embedding_provider: "openai", "ollama", or "sentence-transformers"
            ollama_base_url: Base URL for Ollama (if using Ollama embeddings)
            auto_clear: Automatically clear collection before adding new paper
        """
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self.embedding_provider = embedding_provider
        self.auto_clear = auto_clear
        
        # Initialize embeddings based on provider
        if embedding_provider == "openai":
            self.embeddings = OpenAIEmbeddings(model=embedding_model)
        elif embedding_provider == "ollama":
            from langchain_community.embeddings import OllamaEmbeddings
            base_url = ollama_base_url or "http://localhost:11434"
            # Ollama embedding models: "nomic-embed-text", "all-minilm", etc.
            self.embeddings = OllamaEmbeddings(
                model=embedding_model,
                base_url=base_url
            )
        elif embedding_provider == "sentence-transformers":
            # Try to use langchain-huggingface first (newer), fallback to langchain_community
            try:
                from langchain_huggingface import HuggingFaceEmbeddings
            except ImportError:
                from langchain_community.embeddings import HuggingFaceEmbeddings
            # Popular models: "all-MiniLM-L6-v2", "all-mpnet-base-v2", "sentence-transformers/all-MiniLM-L6-v2"
            self.embeddings = HuggingFaceEmbeddings(
                model_name=embedding_model
            )
        else:
            raise ValueError(f"Unknown embedding provider: {embedding_provider}")
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Initialize LangChain vector store
        self.vectorstore = None
    
    def create_collection(self):
        """Create or get existing collection."""
        if self.vectorstore is None:
            # Auto-clear existing collection if enabled (single-paper mode)
            if self.auto_clear:
                try:
                    self.client.delete_collection(name=self.collection_name)
                    print(f"  Cleared existing collection: {self.collection_name}")
                except Exception:
                    # Collection doesn't exist, that's fine
                    pass
            
            self.vectorstore = Chroma(
                client=self.client,
                collection_name=self.collection_name,
                embedding_function=self.embeddings,
                persist_directory=self.persist_directory
            )
        return self.vectorstore
    
    def add_chunks(self, chunks: List, metadatas: Optional[List[dict]] = None):
        """
        Add chunks to vector store.
        
        Args:
            chunks: List of Chunk objects
            metadatas: Optional list of metadata dicts
        """
        if self.vectorstore is None:
            self.create_collection()
        
        # Convert chunks to LangChain Documents
        documents = []
        if metadatas is None:
            metadatas = []
        
        for i, chunk in enumerate(chunks):
            metadata = {
                "paper_id": chunk.paper_id,
                "page": chunk.page,
                "chunk_id": chunk.chunk_id,
                "token_count": chunk.token_count
            }
            if chunk.section:
                metadata["section"] = chunk.section
            
            # Merge with provided metadata if any
            if i < len(metadatas):
                metadata.update(metadatas[i])
            
            doc = Document(
                page_content=chunk.text,
                metadata=metadata
            )
            documents.append(doc)
            metadatas.append(metadata)
        
        # Add to vector store (with progress for large batches)
        batch_size = 100
        total = len(documents)
        
        if total > batch_size:
            print(f"  Adding documents in batches of {batch_size}...")
            for i in range(0, total, batch_size):
                batch = documents[i:i+batch_size]
                self.vectorstore.add_documents(batch)
                print(f"  Added {min(i+batch_size, total)}/{total} documents...", end='\r')
            print()  # New line after progress
        else:
            self.vectorstore.add_documents(documents)
        
        # ChromaDB persists automatically when persist_directory is set
        # No need to call persist() explicitly in newer versions
        print(f"  ✓ Added {total} documents to vector store")
    
    def get_retriever(self, k: int = 5, search_type: str = "similarity"):
        """
        Get a retriever from the vector store.
        
        Args:
            k: Number of documents to retrieve
            search_type: "similarity" or "mmr"
            
        Returns:
            LangChain retriever
        """
        if self.vectorstore is None:
            self.create_collection()
        
        if search_type == "similarity":
            return self.vectorstore.as_retriever(
                search_type="similarity",
                search_kwargs={"k": k}
            )
        elif search_type == "mmr":
            return self.vectorstore.as_retriever(
                search_type="mmr",
                search_kwargs={"k": k, "fetch_k": k * 2}
            )
        else:
            raise ValueError(f"Unknown search_type: {search_type}")
    
    def similarity_search(
        self,
        query: str,
        k: int = 5,
        filter: Optional[dict] = None
    ) -> List[Document]:
        """
        Perform similarity search.
        
        Args:
            query: Query text
            k: Number of results
            filter: Optional metadata filter
            
        Returns:
            List of Document objects
        """
        if self.vectorstore is None:
            self.create_collection()
        
        if filter:
            return self.vectorstore.similarity_search(
                query,
                k=k,
                filter=filter
            )
        else:
            return self.vectorstore.similarity_search(query, k=k)
    
    def similarity_search_with_score(
        self,
        query: str,
        k: int = 5,
        filter: Optional[dict] = None
    ) -> List[tuple]:
        """
        Perform similarity search with scores.
        
        Returns:
            List of (Document, score) tuples
        """
        if self.vectorstore is None:
            self.create_collection()
        
        if filter:
            return self.vectorstore.similarity_search_with_score(
                query,
                k=k,
                filter=filter
            )
        else:
            return self.vectorstore.similarity_search_with_score(query, k=k)

