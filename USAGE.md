# Document Analysis Agent with Beyond Presence Avatar

AI-powered document analysis system with interactive video avatar powered by Beyond Presence.

## Features

- 📄 **PDF Processing**: Handle documents up to 300+ pages
- 🔍 **Smart Search**: Find all mentions of specific topics (salary, benefits, etc.)
- 💬 **Q&A with Citations**: Ask questions and get answers with page references
- 🎭 **Video Avatar**: Interactive AI avatar that presents results visually
- 💾 **Persistent Storage**: Documents stored for quick reuse

## Installation

1. **Create virtual environment:**
```bash
python -m venv .venv
```

2. **Activate environment:**

Windows:
```bash
.venv\Scripts\activate
```

Linux/Mac:
```bash
source .venv/bin/activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Configure API keys:**

Create `.env` file:
```bash
OPENAI_API_KEY=sk-your-openai-key
BEYOND_PRESENCE_API_KEY=sk-vd9Sj8AcE_6nbpt2eDt0oJv_xWZ7NZ156tnA3Q2FpyU
```

## Usage

### Start the application:
```bash
python main.py
```

## Commands

### Document Management

**Load PDF document:**
```
load contract.pdf my_contract
```

**List loaded documents:**
```
list
```

**Switch between documents:**
```
switch my_contract
```

**Delete document:**
```
delete my_contract
```

### Document Analysis

**Ask questions:**
```
ask What is the salary mentioned in the contract?
ask What are the vacation policies?
ask Who are the parties in this agreement?
```

**Find all mentions of topic:**
```
find salary
find оплата праці
find відпустка
```

This command finds ALL occurrences of the topic and provides:
- Complete summary of all mentions
- Exact quotes from document
- Page numbers for each mention

### Avatar Integration

**Setup Beyond Presence avatar:**
```
avatar setup
```
- Lists available avatars
- Creates AI agent with document analysis capabilities

**Start video session:**
```
avatar start
```
- Starts interactive video session
- Avatar will present document analysis results
- Returns session URL for video interaction

**Check avatar status:**
```
avatar status
```

**Stop video session:**
```
avatar stop
```

## Example Workflow

```bash
# 1. Load a contract
load employment_contract.pdf contract_2024

# 2. Setup avatar (if using video mode)
avatar setup
avatar start

# 3. Analyze document
find salary
# Returns: All salary mentions with page citations

ask What are the termination conditions?
# Returns: Answer with specific page references

ask Summarize the benefits package
# Returns: Summary of benefits with citations

# 4. Switch to another document
load policy_manual.pdf policies
switch policies

find vacation policy
```

## How It Works

### Document Processing
1. **PDF Parsing**: Extracts text from each page
2. **Chunking**: Splits document into overlapping chunks (1000 chars, 200 overlap)
3. **Storage**: Saves chunks to `data/documents/` for reuse
4. **Search**: Keyword-based search finds relevant chunks

### AI Analysis
1. **Retrieval**: Finds top 10 most relevant chunks for query
2. **Context Building**: Formats chunks with page numbers
3. **LLM Processing**: GPT-4o analyzes context and answers question
4. **Citation**: Returns answer with page references

### Avatar Integration
1. **Agent Creation**: Sets up Beyond Presence avatar with document analysis prompt
2. **Session Management**: Creates video session for interaction
3. **Response Presentation**: Avatar speaks the analysis results
4. **Natural Interaction**: Avatar presents information conversationally

## Architecture

```
main.py
├── DocumentAgent (OpenAI-powered analysis)
│   ├── DocumentProcessor (PDF parsing & chunking)
│   └── DocumentStore (Persistent storage)
└── DocumentAvatarAgent (Beyond Presence integration)
    ├── BeyondPresenceClient (API wrapper)
    └── Avatar management & sessions
```

## File Structure

```
Hackathon---agent_for_summary/
├── src/
│   ├── document_processor.py     # PDF parsing and chunking
│   ├── document_store.py         # Document storage system
│   ├── document_agent.py         # AI analysis agent
│   └── beyond_presence_client.py # Avatar integration
├── data/
│   └── documents/                # Stored document chunks
├── main.py                       # CLI application
├── requirements.txt              # Dependencies
├── .env                          # API keys (create this)
└── .env.example                  # Template
```

## API Keys

### OpenAI API Key
- Get from: https://platform.openai.com/api-keys
- Required for document analysis

### Beyond Presence API Key
- Get from: https://app.bey.chat/settings
- Optional - system works without it in text-only mode
- Required for video avatar features

## Modes

### Text-Only Mode
- Works with only `OPENAI_API_KEY`
- Full document analysis capabilities
- Text-based responses in CLI

### Avatar Mode
- Requires both API keys
- Video avatar presents results
- Interactive video sessions
- Natural speech presentation

## Troubleshooting

**"No avatars available"**
- Check your Beyond Presence API key is valid
- Verify you have avatars in your Beyond Presence account

**"File not found"**
- Use absolute paths or ensure PDF is in current directory
- Check file permissions

**"API request failed"**
- Verify API keys are correct in `.env`
- Check internet connection
- Ensure API keys have necessary permissions

## Performance

- **Processing**: ~1-2 seconds per page
- **Chunking**: ~0.1 seconds per 1000 characters
- **Query**: 2-5 seconds depending on document size
- **Storage**: ~1KB per chunk on disk

## Limitations

- PDF must be text-based (not scanned images without OCR)
- Works best with well-formatted documents
- Context window limited by chunk size
- Avatar availability depends on Beyond Presence account

## Next Steps

1. Add OCR support for scanned PDFs
2. Implement vector search for better retrieval
3. Support multiple file formats (DOCX, TXT, etc.)
4. Add conversation memory for follow-up questions
5. Implement document comparison features
