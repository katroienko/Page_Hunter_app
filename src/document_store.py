"""
Document storage system for persisting and retrieving document chunks.
Supports multiple documents and efficient retrieval.
"""

import json
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
from document_processor import DocumentChunk


class DocumentStore:
    """Persistent storage for processed documents"""

    def __init__(self, storage_path: str = "data/documents"):
        """
        Initialize document store

        Args:
            storage_path: Directory path for storing documents
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.index_file = self.storage_path / "index.json"
        self.documents: Dict[str, Dict[str, Any]] = {}
        self._load_index()

    def _load_index(self):
        """Load document index from disk"""
        if self.index_file.exists():
            with open(self.index_file, 'r', encoding='utf-8') as f:
                self.documents = json.load(f)

    def _save_index(self):
        """Save document index to disk"""
        with open(self.index_file, 'w', encoding='utf-8') as f:
            json.dump(self.documents, f, indent=2, ensure_ascii=False)

    def add_document(self, doc_id: str, chunks: List[DocumentChunk], metadata: Optional[Dict[str, Any]] = None):
        """
        Add a document to the store

        Args:
            doc_id: Unique document identifier
            chunks: List of document chunks
            metadata: Additional document metadata
        """
        doc_file = self.storage_path / f"{doc_id}.json"

        # Serialize chunks
        chunks_data = [
            {
                'text': chunk.text,
                'page_number': chunk.page_number,
                'chunk_id': chunk.chunk_id,
                'metadata': chunk.metadata
            }
            for chunk in chunks
        ]

        # Save chunks to file
        with open(doc_file, 'w', encoding='utf-8') as f:
            json.dump(chunks_data, f, indent=2, ensure_ascii=False)

        # Update index
        self.documents[doc_id] = {
            'doc_id': doc_id,
            'num_chunks': len(chunks),
            'num_pages': max(chunk.page_number for chunk in chunks) if chunks else 0,
            'added_at': datetime.now().isoformat(),
            'metadata': metadata or {},
            'file_path': str(doc_file)
        }

        self._save_index()

    def get_document(self, doc_id: str) -> Optional[List[DocumentChunk]]:
        """
        Retrieve document chunks by ID

        Args:
            doc_id: Document identifier

        Returns:
            List of document chunks or None if not found
        """
        if doc_id not in self.documents:
            return None

        doc_file = Path(self.documents[doc_id]['file_path'])
        if not doc_file.exists():
            return None

        with open(doc_file, 'r', encoding='utf-8') as f:
            chunks_data = json.load(f)

        chunks = [
            DocumentChunk(
                text=chunk['text'],
                page_number=chunk['page_number'],
                chunk_id=chunk['chunk_id'],
                metadata=chunk['metadata']
            )
            for chunk in chunks_data
        ]

        return chunks

    def list_documents(self) -> List[Dict[str, Any]]:
        """
        List all documents in the store

        Returns:
            List of document metadata
        """
        return list(self.documents.values())

    def delete_document(self, doc_id: str) -> bool:
        """
        Delete a document from the store

        Args:
            doc_id: Document identifier

        Returns:
            True if deleted, False if not found
        """
        if doc_id not in self.documents:
            return False

        doc_file = Path(self.documents[doc_id]['file_path'])
        if doc_file.exists():
            doc_file.unlink()

        del self.documents[doc_id]
        self._save_index()
        return True

    def search_all(self, query: str, doc_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Search across all or specific document

        Args:
            query: Search query
            doc_id: Optional specific document to search

        Returns:
            List of matching chunks with document context
        """
        results = []
        query_lower = query.lower()

        docs_to_search = [doc_id] if doc_id else list(self.documents.keys())

        for did in docs_to_search:
            chunks = self.get_document(did)
            if not chunks:
                continue

            for chunk in chunks:
                if query_lower in chunk.text.lower():
                    results.append({
                        'doc_id': did,
                        'chunk': chunk,
                        'text': chunk.text,
                        'page_number': chunk.page_number,
                        'chunk_id': chunk.chunk_id
                    })

        return results
