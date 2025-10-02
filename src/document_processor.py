"""
Document processor for parsing and chunking PDF files.
Handles long documents by splitting them into manageable chunks with metadata.
"""

import pymupdf
from typing import List, Dict, Any
from dataclasses import dataclass
import re


@dataclass
class DocumentChunk:
    """Represents a chunk of document with metadata"""
    text: str
    page_number: int
    chunk_id: str
    metadata: Dict[str, Any]


class DocumentProcessor:
    """Processes PDF documents and extracts text with metadata"""

    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        """
        Initialize document processor

        Args:
            chunk_size: Maximum characters per chunk
            overlap: Number of characters to overlap between chunks
        """
        self.chunk_size = chunk_size
        self.overlap = overlap

    def load_pdf(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Load PDF and extract text page by page

        Args:
            file_path: Path to PDF file

        Returns:
            List of pages with text and metadata
        """
        doc = pymupdf.open(file_path)
        pages = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text()

            pages.append({
                'page_number': page_num + 1,
                'text': text,
                'char_count': len(text)
            })

        doc.close()
        return pages

    def chunk_text(self, text: str, page_number: int, start_chunk_id: int) -> List[DocumentChunk]:
        """
        Split text into overlapping chunks

        Args:
            text: Text to chunk
            page_number: Page number for metadata
            start_chunk_id: Starting ID for chunks

        Returns:
            List of DocumentChunk objects
        """
        chunks = []
        start = 0
        chunk_id = start_chunk_id

        while start < len(text):
            end = start + self.chunk_size

            # Try to break at sentence or paragraph boundary
            if end < len(text):
                # Look for sentence end
                sentence_end = text.rfind('. ', start, end)
                if sentence_end != -1 and sentence_end > start + self.chunk_size // 2:
                    end = sentence_end + 1
                else:
                    # Look for paragraph break
                    para_break = text.rfind('\n\n', start, end)
                    if para_break != -1 and para_break > start + self.chunk_size // 2:
                        end = para_break + 2

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append(DocumentChunk(
                    text=chunk_text,
                    page_number=page_number,
                    chunk_id=f"chunk_{chunk_id}",
                    metadata={
                        'start_pos': start,
                        'end_pos': end,
                        'length': len(chunk_text)
                    }
                ))
                chunk_id += 1

            start = end - self.overlap if end < len(text) else end

        return chunks

    def process_document(self, file_path: str) -> List[DocumentChunk]:
        """
        Process entire document into chunks

        Args:
            file_path: Path to PDF file

        Returns:
            List of all document chunks
        """
        pages = self.load_pdf(file_path)
        all_chunks = []
        chunk_id = 0

        for page in pages:
            page_chunks = self.chunk_text(
                text=page['text'],
                page_number=page['page_number'],
                start_chunk_id=chunk_id
            )
            all_chunks.extend(page_chunks)
            chunk_id += len(page_chunks)

        return all_chunks

    def search_chunks(self, chunks: List[DocumentChunk], query: str, top_k: int = 10) -> List[DocumentChunk]:
        """
        Simple keyword-based search in chunks

        Args:
            chunks: List of document chunks
            query: Search query
            top_k: Number of top results to return

        Returns:
            Most relevant chunks
        """
        query_lower = query.lower()
        query_terms = re.findall(r'\w+', query_lower)

        scored_chunks = []
        for chunk in chunks:
            chunk_lower = chunk.text.lower()
            score = sum(chunk_lower.count(term) for term in query_terms)

            if score > 0:
                scored_chunks.append((score, chunk))

        # Sort by score descending
        scored_chunks.sort(key=lambda x: x[0], reverse=True)

        return [chunk for _, chunk in scored_chunks[:top_k]]
