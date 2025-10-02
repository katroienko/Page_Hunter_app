"""
Document analysis agent using OpenAI Agents SDK.
Handles document Q&A with citations and context-aware responses.
"""

from openai import OpenAI
from typing import List, Dict, Any, Optional
import json
from document_store import DocumentStore
from document_processor import DocumentProcessor, DocumentChunk


class DocumentAgent:
    """Agent for answering questions about documents with citations"""

    def __init__(self, api_key: str, model: str = "gpt-4o"):
        """
        Initialize document agent

        Args:
            api_key: OpenAI API key
            model: Model to use for responses
        """
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.store = DocumentStore()
        self.processor = DocumentProcessor()

    def load_document(self, file_path: str, doc_id: str) -> Dict[str, Any]:
        """
        Load and process a document

        Args:
            file_path: Path to PDF file
            doc_id: Unique identifier for the document

        Returns:
            Document processing summary
        """
        print(f"Processing document: {file_path}")
        chunks = self.processor.process_document(file_path)

        print(f"Created {len(chunks)} chunks")
        self.store.add_document(
            doc_id=doc_id,
            chunks=chunks,
            metadata={'source_file': file_path}
        )

        pages = max(chunk.page_number for chunk in chunks) if chunks else 0
        return {
            'doc_id': doc_id,
            'num_chunks': len(chunks),
            'num_pages': pages,
            'status': 'loaded'
        }

    def _search_relevant_chunks(self, doc_id: str, query: str, top_k: int = 5) -> List[DocumentChunk]:
        """
        Search for relevant chunks in document

        Args:
            doc_id: Document identifier
            query: Search query
            top_k: Number of chunks to return

        Returns:
            Most relevant chunks
        """
        chunks = self.store.get_document(doc_id)
        if not chunks:
            return []

        return self.processor.search_chunks(chunks, query, top_k)

    def _format_context(self, chunks: List[DocumentChunk]) -> str:
        """
        Format chunks into context for LLM

        Args:
            chunks: Document chunks

        Returns:
            Formatted context string
        """
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            context_parts.append(
                f"[Chunk {i} - Page {chunk.page_number}]\n{chunk.text}\n"
            )
        return "\n".join(context_parts)

    def answer_question(self, doc_id: str, question: str, include_citations: bool = True, language: str = "en") -> Dict[str, Any]:
        """
        Answer a question about a document

        Args:
            doc_id: Document identifier
            question: User's question
            include_citations: Whether to include page citations
            language: Response language (en=English only, uk=English+Ukrainian, etc.)

        Returns:
            Answer with citations and relevant chunks
        """
        # Search for relevant chunks
        relevant_chunks = self._search_relevant_chunks(doc_id, question, top_k=10)

        if not relevant_chunks:
            return {
                'answer': 'No relevant information found in the document.',
                'citations': [],
                'chunks_used': 0
            }

        # Format context for LLM
        context = self._format_context(relevant_chunks)

        # Language configuration
        language_names = {
            "en": "English",
            "uk": "Ukrainian",
            "es": "Spanish",
            "fr": "French",
            "de": "German",
            "pl": "Polish"
        }

        # Prepare system message with bilingual support
        if language == "en":
            system_message = """You are an expert document analysis assistant.
Your task is to answer user questions based on the provided document context.

IMPORTANT:
- Answer ONLY based on the provided information
- Always cite page numbers for each fact
- If information is insufficient, honestly state that
- Quote EXACT phrases from the document in quotation marks
- If the question is about a specific topic (e.g., salary), find ALL mentions of that topic

Response format:
- Start with a brief summary
- Then provide detailed information with EXACT QUOTES from the document
- Format quotes as: "exact text from document" [Page X]
- Always show original text from document before explaining"""
        else:
            lang_name = language_names.get(language, "target language")
            system_message = f"""You are an expert document analysis assistant.
Your task is to answer user questions based on the provided document context.

CRITICAL REQUIREMENTS:
1. Show original quotes from document ONCE at the beginning
2. Then provide bilingual analysis (English and {lang_name})
3. NEVER translate the document quotes - keep them in original language

Response format:

## 📄 Original Quotes from Document:
- "exact quote 1 in original language" [Page X]
- "exact quote 2 in original language" [Page Y]

---

## 🇬🇧 English Analysis:
[Complete explanation and summary in English]

---

## 🇺🇦 {lang_name} Analysis:
[Complete explanation and summary in {lang_name}]

CRITICAL RULES:
- Show quotes ONLY ONCE at the top (not in English or {lang_name} sections)
- Quotes stay in their original document language
- Only analysis/explanation is bilingual
- Do not repeat quotes in analysis sections"""

        # Create user message
        user_message = f"""Document context:
{context}

User question: {question}

Provide a detailed answer with page references."""

        # Call OpenAI API
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ],
            temperature=0.3
        )

        answer = response.choices[0].message.content

        # Extract citations (pages used)
        pages_used = sorted(list(set(chunk.page_number for chunk in relevant_chunks)))

        return {
            'answer': answer,
            'citations': [f"Page {page}" for page in pages_used],
            'pages_used': pages_used,
            'chunks_used': len(relevant_chunks),
            'relevant_chunks': [
                {
                    'text': chunk.text[:200] + '...' if len(chunk.text) > 200 else chunk.text,
                    'page': chunk.page_number
                }
                for chunk in relevant_chunks[:5]
            ]
        }

    def extract_all_mentions(self, doc_id: str, topic: str, language: str = "en") -> Dict[str, Any]:
        """
        Extract all mentions of a specific topic from document

        Args:
            doc_id: Document identifier
            topic: Topic to search for (e.g., "зарплата", "оплата праці")
            language: Response language (en=English only, uk=English+Ukrainian, etc.)

        Returns:
            All mentions with citations
        """
        # Get all chunks
        all_chunks = self.store.get_document(doc_id)
        if not all_chunks:
            return {
                'topic': topic,
                'mentions': [],
                'total_found': 0
            }

        # Find all chunks mentioning the topic
        topic_lower = topic.lower()
        matching_chunks = [
            chunk for chunk in all_chunks
            if topic_lower in chunk.text.lower()
        ]

        if not matching_chunks:
            return {
                'topic': topic,
                'mentions': [],
                'total_found': 0
            }

        # Prepare context for summarization
        context = self._format_context(matching_chunks)

        # Language configuration
        language_names = {
            "en": "English",
            "uk": "Ukrainian",
            "es": "Spanish",
            "fr": "French",
            "de": "German",
            "pl": "Polish"
        }

        if language == "en":
            system_message = f"""You are a document analysis expert.
The user is looking for ALL information about the topic: "{topic}"

Your task:
1. Find ALL mentions of this topic in the provided context
2. Show EXACT quotes from the original document
3. Systematize the information
4. Indicate page number for each quote

Response format:
**All Mentions Found:**

1. "exact quote from document" [Page X]
2. "exact quote from document" [Page Y]
...

**Summary:**
[General summary of all findings]

IMPORTANT: Always preserve original text from document in quotation marks"""
        else:
            lang_name = language_names.get(language, "target language")
            system_message = f"""You are a document analysis expert.
The user is looking for ALL information about the topic: "{topic}"

CRITICAL REQUIREMENTS:
1. Show ALL original quotes from document ONCE at the beginning
2. Keep quotes in their ORIGINAL language - never translate
3. Provide bilingual summary (English and {lang_name})

Response format:

## 📄 All Original Quotes from Document:
1. "exact quote in original language" [Page X]
2. "exact quote in original language" [Page Y]
...

---

## 🇬🇧 English Summary:
[Complete analysis of all findings in English]

---

## 🇺🇦 {lang_name} Summary:
[Complete analysis of all findings in {lang_name}]

CRITICAL RULES:
- Show document quotes ONLY ONCE at the top
- Quotes stay in original document language
- Do not repeat quotes in summary sections
- Only summaries are bilingual
- Show ALL mentions found"""

        user_message = f"""Document context (all mentions of topic "{topic}"):
{context}

Analyze and provide structured information about: {topic}"""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ],
            temperature=0.2
        )

        summary = response.choices[0].message.content

        return {
            'topic': topic,
            'summary': summary,
            'total_found': len(matching_chunks),
            'pages_with_mentions': sorted(list(set(chunk.page_number for chunk in matching_chunks))),
            'mentions': [
                {
                    'page': chunk.page_number,
                    'text': chunk.text,
                    'chunk_id': chunk.chunk_id
                }
                for chunk in matching_chunks
            ]
        }

    def list_documents(self) -> List[Dict[str, Any]]:
        """List all loaded documents"""
        return self.store.list_documents()

    def delete_document(self, doc_id: str) -> bool:
        """Delete a document from storage"""
        return self.store.delete_document(doc_id)
