"""Citation formatting utilities."""

from typing import Dict, List, Optional


def format_citation(page: int, section: Optional[str] = None, chunk_id: Optional[str] = None) -> str:
    """
    Format citation string.
    
    Args:
        page: Page number
        section: Section name (optional)
        chunk_id: Chunk ID (optional)
        
    Returns:
        Formatted citation string
    """
    parts = [f"Page {page}"]
    if section:
        parts.append(f"Section {section}")
    if chunk_id:
        parts.append(f"Chunk {chunk_id}")
    
    return ", ".join(parts)


def extract_citations_from_text(text: str) -> List[Dict]:
    """
    Extract citations from text.
    
    Args:
        text: Text containing citations
        
    Returns:
        List of citation dictionaries
    """
    import re
    
    citations = []
    # Pattern: [Page X, Section Y] or [Page X]
    pattern = r'\[Page\s+(\d+)(?:,\s*Section\s+([^\]]+))?\]'
    
    for match in re.finditer(pattern, text, re.IGNORECASE):
        citations.append({
            "page": int(match.group(1)),
            "section": match.group(2) if match.group(2) else None,
            "text": match.group(0)
        })
    
    return citations


def validate_citation(citation: Dict, source_documents: List) -> bool:
    """
    Validate that citation references an actual source document.
    
    Args:
        citation: Citation dictionary
        source_documents: List of source documents
        
    Returns:
        True if citation is valid
    """
    page = citation.get("page")
    section = citation.get("section")
    
    for doc in source_documents:
        if doc.metadata.get("page") == page:
            if section is None or doc.metadata.get("section") == section:
                return True
    
    return False


