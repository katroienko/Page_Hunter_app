"""
Flask web application for document analysis with Beyond Presence avatar.
Provides REST API and serves web interface.
"""

import os
import sys
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
import uuid

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from document_agent import DocumentAgent
from beyond_presence_client import BeyondPresenceClient, DocumentAvatarAgent
from tts_client import TTSClient

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__, static_folder='static')
CORS(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf'}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Initialize agents
openai_key = os.getenv('OPENAI_API_KEY')
bp_key = os.getenv('BEYOND_PRESENCE_API_KEY')

if not openai_key:
    print("ERROR: OPENAI_API_KEY not found in .env file")
    sys.exit(1)

document_agent = DocumentAgent(api_key=openai_key)

# Initialize TTS client if API key available
elevenlabs_key = os.getenv('ELEVENLABS_API_KEY')
tts_client = None
if elevenlabs_key:
    try:
        tts_client = TTSClient(api_key=elevenlabs_key)
        print("[OK] ElevenLabs TTS enabled")
    except Exception as e:
        print(f"[WARNING] TTS initialization failed: {e}")
else:
    print("[INFO] Running without TTS (no ELEVENLABS_API_KEY)")

avatar_agent = None
if bp_key:
    try:
        bp_client = BeyondPresenceClient(api_key=bp_key)
        avatar_agent = DocumentAvatarAgent(
            bp_client=bp_client,
            document_agent=document_agent
        )
        print("[OK] Avatar integration enabled")
    except Exception as e:
        print(f"[WARNING] Avatar initialization failed: {e}")
else:
    print("[INFO] Running without avatar integration")

# Store active sessions
active_sessions = {}


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    """Serve main page"""
    return send_from_directory('static', 'index.html')


@app.route('/app.js')
def serve_js():
    """Serve JavaScript file"""
    return send_from_directory('static', 'app.js')


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'ok',
        'avatar_enabled': avatar_agent is not None,
        'tts_enabled': tts_client is not None
    })


@app.route('/api/tts/test', methods=['POST'])
def test_tts():
    """Test TTS functionality"""
    if not tts_client:
        return jsonify({'error': 'TTS not available'}), 400

    try:
        test_text = "Hello, this is a test of the text to speech system."
        print(f"[TTS TEST] Generating test audio...")
        audio_base64 = tts_client.text_to_speech_base64(test_text)
        print(f"[TTS TEST] Test audio generated, length: {len(audio_base64)}")
        return jsonify({
            'success': True,
            'audio': audio_base64,
            'audio_format': 'mp3',
            'text': test_text
        })
    except Exception as e:
        print(f"[TTS TEST ERROR] {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/upload', methods=['POST'])
def upload_document():
    """Upload and process PDF document"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Only PDF files are allowed'}), 400

    try:
        # Save file
        filename = secure_filename(file.filename)
        doc_id = str(uuid.uuid4())
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], f"{doc_id}_{filename}")
        file.save(filepath)

        # Process document
        result = document_agent.load_document(filepath, doc_id)

        return jsonify({
            'success': True,
            'doc_id': doc_id,
            'filename': filename,
            'pages': result['num_pages'],
            'chunks': result['num_chunks']
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/documents', methods=['GET'])
def list_documents():
    """List all loaded documents"""
    try:
        docs = document_agent.list_documents()
        return jsonify({'documents': docs})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


def split_bilingual_response(text: str, language: str) -> dict:
    """Split bilingual response into sections for separate TTS"""
    sections = {}

    # Try to split by markdown headers
    if "## 📄 Original Quotes" in text or "## 📄 All Original Quotes" in text:
        # Bilingual format with sections
        parts = text.split('---')

        # Extract quotes section
        if len(parts) >= 1:
            quotes_match = parts[0].strip()
            sections['quotes'] = quotes_match

        # Extract English section
        for part in parts:
            if "🇬🇧 English" in part or "## English" in part:
                # Remove header and clean
                section_text = part.split('\n', 1)[1] if '\n' in part else part
                sections['english'] = section_text.strip()

        # Extract second language section
        for part in parts:
            if "🇺🇦" in part or f"## {language.upper()}" in part:
                section_text = part.split('\n', 1)[1] if '\n' in part else part
                sections['second_language'] = section_text.strip()
    else:
        # Simple format - just one section
        sections['full'] = text

    return sections


def get_voice_for_language(language: str) -> str:
    """Get appropriate ElevenLabs voice for language"""
    # Map language codes to voice IDs
    voice_map = {
        'en': '21m00Tcm4TlvDq8ikWAM',  # Rachel - English
        'uk': 'XrExE9yKIg1WjnnlVkGX',  # Matilda - works well for Ukrainian
        'es': 'EXAVITQu4vr4xnSDxMaL',  # Sarah - Spanish
        'fr': 'XB0fDUnXU5powFXDhCwa',  # Charlotte - French
        'de': 'pNInz6obpgDQGcFmaJgB',  # Adam - German
        'pl': 'XrExE9yKIg1WjnnlVkGX',  # Matilda - Polish
    }
    return voice_map.get(language, '21m00Tcm4TlvDq8ikWAM')


@app.route('/api/ask', methods=['POST'])
def ask_question():
    """Ask question about document"""
    data = request.json

    if not data or 'doc_id' not in data or 'question' not in data:
        return jsonify({'error': 'Missing doc_id or question'}), 400

    try:
        result = document_agent.answer_question(
            doc_id=data['doc_id'],
            question=data['question'],
            language=data.get('language', 'en')
        )

        response_data = {
            'success': True,
            'answer': result['answer'],
            'citations': result.get('citations', []),
            'pages_used': result.get('pages_used', []),
            'chunks_used': result.get('chunks_used', 0)
        }

        # Generate audio if TTS enabled and requested
        print(f"[DEBUG] TTS client available: {tts_client is not None}")
        print(f"[DEBUG] TTS requested: {data.get('tts', False)}")
        print(f"[DEBUG] Will generate TTS: {tts_client and data.get('tts', False)}")

        if tts_client and data.get('tts', False):
            try:
                selected_language = data.get('language', 'en')
                print(f"[TTS] Generating audio for language: {selected_language}")

                # Split response into sections
                sections = split_bilingual_response(result['answer'], selected_language)
                print(f"[TTS] Sections found: {list(sections.keys())}")

                audio_sections = {}

                # Generate audio for each section with appropriate voice
                if 'full' in sections:
                    # Simple single-language response
                    voice_id = get_voice_for_language(selected_language)
                    print(f"[TTS] Generating full audio with voice: {voice_id}")
                    text_length = len(sections['full'])
                    print(f"[TTS] Text length: {text_length} characters")
                    audio_sections['full'] = tts_client.text_to_speech_base64(sections['full'], voice_id=voice_id)
                    print(f"[TTS] Full audio generated successfully")
                else:
                    # Bilingual response - generate separate audio with different voices
                    if 'english' in sections:
                        english_voice = get_voice_for_language('en')
                        print(f"[TTS] Generating English audio with voice: {english_voice}")
                        print(f"[TTS] English text length: {len(sections['english'])} characters")
                        audio_sections['english'] = tts_client.text_to_speech_base64(
                            sections['english'],
                            voice_id=english_voice
                        )
                        print(f"[TTS] English audio generated successfully")

                    if 'second_language' in sections:
                        second_voice = get_voice_for_language(selected_language)
                        print(f"[TTS] Generating {selected_language} audio with voice: {second_voice}")
                        print(f"[TTS] {selected_language} text length: {len(sections['second_language'])} characters")
                        audio_sections['second_language'] = tts_client.text_to_speech_base64(
                            sections['second_language'],
                            voice_id=second_voice
                        )
                        print(f"[TTS] {selected_language} audio generated successfully")

                response_data['audio_sections'] = audio_sections
                response_data['audio_format'] = 'mp3'
                print(f"[TTS] All audio sections completed")
                print(f"[TTS] Audio sections in response: {list(audio_sections.keys())}")
                print(f"[TTS] Audio section sizes: {[(k, len(v) if v else 0) for k, v in audio_sections.items()]}")

            except Exception as e:
                print(f"[TTS ERROR] TTS generation failed: {e}")
                import traceback
                traceback.print_exc()
                response_data['tts_error'] = str(e)

        print(f"[DEBUG] Response data keys: {list(response_data.keys())}")
        print(f"[DEBUG] Has audio_sections: {'audio_sections' in response_data}")

        return jsonify(response_data)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/find', methods=['POST'])
def find_topic():
    """Find all mentions of topic in document"""
    data = request.json

    if not data or 'doc_id' not in data or 'topic' not in data:
        return jsonify({'error': 'Missing doc_id or topic'}), 400

    try:
        result = document_agent.extract_all_mentions(
            doc_id=data['doc_id'],
            topic=data['topic'],
            language=data.get('language', 'en')
        )

        response_data = {
            'success': True,
            'topic': result['topic'],
            'summary': result['summary'],
            'total_found': result['total_found'],
            'pages': result['pages_with_mentions']
        }

        # Generate audio if TTS enabled and requested
        if tts_client and data.get('tts', False):
            try:
                selected_language = data.get('language', 'en')

                # Split response into sections
                sections = split_bilingual_response(result['summary'], selected_language)

                audio_sections = {}

                # Generate audio for each section with appropriate voice
                if 'full' in sections:
                    # Simple single-language response
                    voice_id = get_voice_for_language(selected_language)
                    audio_sections['full'] = tts_client.text_to_speech_base64(sections['full'], voice_id=voice_id)
                else:
                    # Bilingual response - generate separate audio with different voices
                    if 'english' in sections:
                        english_voice = get_voice_for_language('en')
                        audio_sections['english'] = tts_client.text_to_speech_base64(
                            sections['english'],
                            voice_id=english_voice
                        )

                    if 'second_language' in sections:
                        second_voice = get_voice_for_language(selected_language)
                        audio_sections['second_language'] = tts_client.text_to_speech_base64(
                            sections['second_language'],
                            voice_id=second_voice
                        )

                response_data['audio_sections'] = audio_sections
                response_data['audio_format'] = 'mp3'

            except Exception as e:
                print(f"TTS generation failed: {e}")
                response_data['tts_error'] = str(e)

        return jsonify(response_data)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/avatar/setup', methods=['POST'])
def setup_avatar():
    """Setup Beyond Presence avatar"""
    if not avatar_agent:
        return jsonify({'error': 'Avatar not available'}), 400

    try:
        # Get available avatars
        print("Getting avatars list...")
        avatars = avatar_agent.bp_client.list_avatars()
        print(f"Found {len(avatars)} avatars")

        if not avatars:
            return jsonify({'error': 'No avatars available'}), 400

        # Get avatar_id from request or use first available
        # Handle both JSON and empty requests
        try:
            data = request.get_json(silent=True) or {}
        except:
            data = {}

        avatar_id = data.get('avatar_id') or avatars[0].get('id')
        print(f"Using avatar_id: {avatar_id}")

        # Setup avatar
        print("Setting up avatar agent...")
        result = avatar_agent.setup_avatar(avatar_id=avatar_id)
        print(f"Avatar agent created: {result.get('id')}")

        return jsonify({
            'success': True,
            'agent_id': result.get('id'),
            'avatar_id': result.get('avatar_id'),
            'available_avatars': avatars
        })

    except Exception as e:
        import traceback
        print(f"ERROR in avatar setup: {str(e)}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/avatar/start', methods=['POST'])
def start_avatar_session():
    """Start video session with avatar"""
    if not avatar_agent:
        return jsonify({'error': 'Avatar not available'}), 400

    if not avatar_agent.agent_id:
        return jsonify({'error': 'Avatar not setup. Call /api/avatar/setup first'}), 400

    try:
        print("Starting avatar session...")
        session = avatar_agent.start_session()
        print(f"Session response: {session}")

        session_id = session.get('id')
        session_url = session.get('url') or session.get('session_url') or session.get('link')

        # If no URL provided, construct it from session_id
        # Beyond Presence typically uses: https://app.bey.chat/s/{session_id}
        if not session_url and session_id:
            session_url = f"https://app.bey.chat/s/{session_id}"

        print(f"Session ID: {session_id}")
        print(f"Session URL: {session_url}")

        # Store session
        active_sessions[session_id] = session

        return jsonify({
            'success': True,
            'session_id': session_id,
            'url': session_url,
            'session': session
        })

    except Exception as e:
        import traceback
        print(f"ERROR starting session: {str(e)}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/avatar/stop', methods=['POST'])
def stop_avatar_session():
    """Stop avatar session"""
    if not avatar_agent:
        return jsonify({'error': 'Avatar not available'}), 400

    try:
        result = avatar_agent.end_session()

        # Clear stored sessions
        active_sessions.clear()

        return jsonify({
            'success': result,
            'message': 'Session ended' if result else 'No active session'
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/avatar/status', methods=['GET'])
def avatar_status():
    """Get avatar status"""
    if not avatar_agent:
        return jsonify({
            'available': False,
            'message': 'Avatar not configured'
        })

    return jsonify({
        'available': True,
        'agent_setup': avatar_agent.agent_id is not None,
        'agent_id': avatar_agent.agent_id,
        'active_sessions': len(active_sessions)
    })


@app.route('/api/avatar/list', methods=['GET'])
def list_avatars():
    """List available avatars"""
    if not avatar_agent:
        return jsonify({'error': 'Avatar not available'}), 400

    try:
        avatars = avatar_agent.bp_client.list_avatars()
        return jsonify({
            'success': True,
            'avatars': avatars
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print("\n" + "="*80)
    print("Document Analysis Web App Starting...")
    print("="*80)
    print(f"\n[OK] Document Agent: Ready")
    print(f"[{'OK' if avatar_agent else 'NO'}] Avatar Agent: {'Ready' if avatar_agent else 'Not Available'}")
    print(f"\nUpload folder: {UPLOAD_FOLDER}")
    print(f"Max file size: {MAX_FILE_SIZE / (1024*1024):.0f}MB")
    print("\n" + "="*80)
    print("Open in browser: http://localhost:5000")
    print("="*80 + "\n")

    app.run(debug=True, host='0.0.0.0', port=5000)
