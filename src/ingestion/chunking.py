"""Tokenizer-backed chunking with metadata tracking."""

import tiktoken
from typing import List, Dict, Optional
from dataclasses import dataclass, field


@dataclass
class Chunk:
    """Represents a text chunk with metadata."""
    chunk_id: str
    text: str
    paper_id: str
    page: int
    section: Optional[str] = None
    token_count: int = 0
    metadata: Dict = field(default_factory=dict)
    
    def __post_init__(self):
        if self.token_count == 0 and self.text:
            # Will be set by chunker
            pass


class TokenizerChunker:
    """Chunk text using tokenizer (tiktoken for OpenAI embeddings)."""
    
    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 100,
        encoding_name: str = "cl100k_base"  # For OpenAI embeddings
    ):
        """
        Initialize chunker.
        
        Args:
            chunk_size: Target chunk size in tokens
            chunk_overlap: Overlap between chunks in tokens
            encoding_name: Tokenizer encoding (cl100k_base for OpenAI)
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.encoding = tiktoken.get_encoding(encoding_name)
        self.encoding_name = encoding_name
    
    def chunk_text(
        self,
        text: str,
        paper_id: str,
        page: int,
        section: Optional[str] = None,
        chunk_id_prefix: str = "chunk"
    ) -> List[Chunk]:
        """
        Chunk text into token-sized chunks with overlap.
        
        Args:
            text: Text to chunk
            paper_id: Paper identifier
            page: Page number
            section: Section name (optional)
            chunk_id_prefix: Prefix for chunk IDs
            
        Returns:
            List of Chunk objects
        """
        if not text.strip():
            return []
        
        # Tokenize the text
        tokens = self.encoding.encode(text)
        
        if len(tokens) <= self.chunk_size:
            # Single chunk
            chunk_text = text
            chunk = Chunk(
                chunk_id=f"{chunk_id_prefix}_0",
                text=chunk_text,
                paper_id=paper_id,
                page=page,
                section=section,
                token_count=len(tokens),
                metadata={
                    "encoding": self.encoding_name,
                    "chunk_size": self.chunk_size,
                    "chunk_overlap": self.chunk_overlap
                }
            )
            return [chunk]
        
        # Split into chunks with overlap
        chunks = []
        start_idx = 0
        chunk_num = 0
        
        while start_idx < len(tokens):
            # Calculate end position
            end_idx = min(start_idx + self.chunk_size, len(tokens))
            
            # Extract tokens for this chunk
            chunk_tokens = tokens[start_idx:end_idx]
            
            # Decode back to text
            try:
                chunk_text = self.encoding.decode(chunk_tokens)
            except Exception:
                # Fallback: use original text slice if decoding fails
                char_start = int(start_idx * 4)  # Rough estimate: ~4 chars per token
                char_end = int(end_idx * 4)
                chunk_text = text[char_start:char_end] if char_end <= len(text) else text[char_start:]
            
            # Try to respect sentence boundaries (simple heuristic, but limit search)
            if end_idx < len(tokens) and chunk_num > 0:
                # Look for sentence endings near the end
                if not any(chunk_text.rstrip().endswith(p) for p in ['.', '!', '?', '\n']):
                    # Try to extend to next sentence boundary (limit search to avoid hanging)
                    search_limit = min(50, len(tokens) - end_idx)
                    if search_limit > 0:
                        remaining_tokens = tokens[end_idx:end_idx + search_limit]
                        try:
                            remaining_text = self.encoding.decode(remaining_tokens)
                            sentence_end = remaining_text.find('.')
                            if sentence_end > 0 and sentence_end < search_limit:
                                end_idx = min(end_idx + sentence_end + 1, len(tokens))
                                chunk_tokens = tokens[start_idx:end_idx]
                                chunk_text = self.encoding.decode(chunk_tokens)
                        except Exception:
                            # If decoding fails, just use the original chunk
                            pass
            
            chunk = Chunk(
                chunk_id=f"{chunk_id_prefix}_{chunk_num}",
                text=chunk_text,
                paper_id=paper_id,
                page=page,
                section=section,
                token_count=len(chunk_tokens),
                metadata={
                    "encoding": self.encoding_name,
                    "chunk_size": self.chunk_size,
                    "chunk_overlap": self.chunk_overlap,
                    "token_start": start_idx,
                    "token_end": end_idx
                }
            )
            chunks.append(chunk)
            
            # Move start position with overlap - ensure we make progress
            if end_idx >= len(tokens):
                break
            
            # Calculate next start position
            next_start = end_idx - self.chunk_overlap
            
            # Ensure we always make forward progress (at least 1 token)
            if next_start <= start_idx:
                next_start = start_idx + 1
            
            # Safety check: if we can't make progress, break
            if next_start >= len(tokens):
                break
                
            start_idx = next_start
            chunk_num += 1
            
            # Safety limit to prevent infinite loops (very generous)
            if chunk_num > 1000:
                print(f"  Warning: Stopped chunking page {page} after {chunk_num} chunks (safety limit)")
                break
        
        return chunks
    
    def chunk_pages(
        self,
        pages: List,
        paper_id: str
    ) -> List[Chunk]:
        """
        Chunk multiple pages into chunks.
        
        Args:
            pages: List of ExtractedPage objects
            paper_id: Paper identifier
            
        Returns:
            List of Chunk objects
        """
        all_chunks = []
        total_pages = len(pages)
        valid_pages = sum(1 for p in pages if p.is_valid and p.text.strip())
        
        print(f"  Processing {valid_pages} valid pages...", flush=True)
        
        for idx, page in enumerate(pages, 1):
            if not page.is_valid or not page.text.strip():
                continue
            
            if total_pages > 5:  # Only show progress for larger documents
                print(f"  Chunking page {idx}/{total_pages}...", end='\r', flush=True)
            
            try:
                chunks = self.chunk_text(
                    text=page.text,
                    paper_id=paper_id,
                    page=page.page_number,
                    section=page.section,
                    chunk_id_prefix=f"{paper_id}_p{page.page_number}"
                )
                all_chunks.extend(chunks)
            except Exception as e:
                print(f"\n  Warning: Error chunking page {page.page_number}: {e}")
                continue
        
        if total_pages > 5:
            print()  # New line after progress
        
        return all_chunks
    
    def get_token_count(self, text: str) -> int:
        """Get token count for text."""
        return len(self.encoding.encode(text))

