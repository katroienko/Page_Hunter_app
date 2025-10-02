"""
Main application for document analysis agent.
Command-line interface for loading documents and asking questions.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from document_agent import DocumentAgent
from beyond_presence_client import BeyondPresenceClient, DocumentAvatarAgent


def print_separator():
    """Print a visual separator"""
    print("\n" + "=" * 80 + "\n")


def print_result(result: dict):
    """Pretty print agent results"""
    if 'answer' in result:
        print(f"\n📝 Answer:\n{result['answer']}")

        if result.get('citations'):
            print(f"\n📖 Sources: {', '.join(result['citations'])}")

        if result.get('chunks_used'):
            print(f"\n🔍 Chunks used: {result['chunks_used']}")

    elif 'summary' in result:
        print(f"\n📝 Search results for topic '{result['topic']}':")
        print(f"\n{result['summary']}")
        print(f"\n📊 Mentions found: {result['total_found']}")
        print(f"📖 Pages: {', '.join(map(str, result['pages_with_mentions']))}")


def main():
    """Main application loop"""
    # Load environment variables
    load_dotenv()

    openai_key = os.getenv('OPENAI_API_KEY')
    bp_key = os.getenv('BEYOND_PRESENCE_API_KEY')

    if not openai_key:
        print("❌ Error: OPENAI_API_KEY not found in .env file")
        print("Create .env file with your OpenAI API key:")
        print("OPENAI_API_KEY=your_api_key_here")
        return

    # Initialize document agent
    print("🚀 Initializing Document Agent...")
    agent = DocumentAgent(api_key=openai_key)

    # Initialize avatar integration if API key provided
    avatar_agent = None
    if bp_key:
        print("🎭 Initializing Beyond Presence Avatar...")
        try:
            bp_client = BeyondPresenceClient(api_key=bp_key)
            avatar_agent = DocumentAvatarAgent(
                bp_client=bp_client,
                document_agent=agent
            )
            print("✅ Avatar integration ready!")
        except Exception as e:
            print(f"⚠️  Avatar initialization failed: {e}")
            print("Continuing with text-only mode...")
    else:
        print("ℹ️  No BEYOND_PRESENCE_API_KEY found - running in text-only mode")

    print("✅ Document Agent ready!")
    print_separator()

    # Current document ID and avatar session
    current_doc_id = None
    avatar_session = None

    avatar_commands = ""
    if avatar_agent:
        avatar_commands = """
  avatar setup          - Setup Beyond Presence avatar
  avatar start          - Start video session with avatar
  avatar stop           - Stop video session
  avatar status         - Show avatar session status
"""

    print(f"""
Available commands:
  load <path> <doc_id>  - Load PDF document
  ask <question>        - Ask question about document
  find <topic>          - Find all mentions of topic (e.g., salary, vacation)
  list                  - Show all loaded documents
  switch <doc_id>       - Switch to another document
  delete <doc_id>       - Delete document{avatar_commands}
  help                  - Show help
  exit                  - Exit
    """)

    while True:
        try:
            print_separator()
            if current_doc_id:
                prompt = f"[{current_doc_id}] > "
            else:
                prompt = "> "

            command = input(prompt).strip()

            if not command:
                continue

            parts = command.split(maxsplit=1)
            cmd = parts[0].lower()

            if cmd == 'exit' or cmd == 'quit':
                print("👋 Goodbye!")
                break

            elif cmd == 'help':
                avatar_help = ""
                if avatar_agent:
                    avatar_help = """
  avatar setup          - Setup Beyond Presence avatar
                          Lists available avatars and creates agent

  avatar start          - Start video session with avatar
                          Opens video session for interactive conversation

  avatar stop           - Stop current video session

  avatar status         - Show current avatar session status
"""
                print(f"""
Available commands:
  load <path> <doc_id>  - Load PDF document
                          Example: load contract.pdf my_contract

  ask <question>        - Ask question about current document
                          Example: ask What is the salary mentioned in the contract?

  find <topic>          - Find all mentions of specific topic
                          Example: find salary
                          Example: find vacation

  list                  - Show all loaded documents
  switch <doc_id>       - Switch to another document
  delete <doc_id>       - Delete document from storage{avatar_help}
  exit                  - Exit program
                """)

            elif cmd == 'load':
                if len(parts) < 2:
                    print("❌ Usage: load <path> <doc_id>")
                    continue

                load_parts = parts[1].split(maxsplit=1)
                if len(load_parts) < 2:
                    print("❌ Usage: load <path> <doc_id>")
                    continue

                file_path, doc_id = load_parts[0], load_parts[1]

                if not os.path.exists(file_path):
                    print(f"❌ File not found: {file_path}")
                    continue

                print(f"📄 Loading document: {file_path}")
                result = agent.load_document(file_path, doc_id)

                print(f"\n✅ Document loaded:")
                print(f"   ID: {result['doc_id']}")
                print(f"   Pages: {result['num_pages']}")
                print(f"   Chunks: {result['num_chunks']}")

                current_doc_id = doc_id

            elif cmd == 'ask':
                if not current_doc_id:
                    print("❌ Please load a document first using 'load' command")
                    continue

                if len(parts) < 2:
                    print("❌ Usage: ask <question>")
                    continue

                question = parts[1]
                print(f"🤔 Searching for answer: {question}")

                result = agent.answer_question(current_doc_id, question)
                print_result(result)

            elif cmd == 'find':
                if not current_doc_id:
                    print("❌ Please load a document first using 'load' command")
                    continue

                if len(parts) < 2:
                    print("❌ Usage: find <topic>")
                    continue

                topic = parts[1]
                print(f"🔍 Searching for all mentions of: {topic}")

                result = agent.extract_all_mentions(current_doc_id, topic)

                if result['total_found'] == 0:
                    print(f"\n❌ No mentions of topic '{topic}' found in document")
                else:
                    print_result(result)

            elif cmd == 'list':
                docs = agent.list_documents()
                if not docs:
                    print("📭 No documents loaded")
                else:
                    print(f"\n📚 Loaded documents ({len(docs)}):\n")
                    for doc in docs:
                        marker = "→" if doc['doc_id'] == current_doc_id else " "
                        print(f"{marker} {doc['doc_id']}")
                        print(f"   Pages: {doc['num_pages']}, Chunks: {doc['num_chunks']}")
                        print(f"   Added: {doc['added_at'][:19]}")
                        print()

            elif cmd == 'switch':
                if len(parts) < 2:
                    print("❌ Usage: switch <doc_id>")
                    continue

                doc_id = parts[1]
                docs = agent.list_documents()

                if any(d['doc_id'] == doc_id for d in docs):
                    current_doc_id = doc_id
                    print(f"✅ Switched to document: {doc_id}")
                else:
                    print(f"❌ Document '{doc_id}' not found")

            elif cmd == 'delete':
                if len(parts) < 2:
                    print("❌ Usage: delete <doc_id>")
                    continue

                doc_id = parts[1]
                if agent.delete_document(doc_id):
                    print(f"✅ Document '{doc_id}' deleted")
                    if current_doc_id == doc_id:
                        current_doc_id = None
                else:
                    print(f"❌ Document '{doc_id}' not found")

            elif cmd == 'avatar':
                if not avatar_agent:
                    print("❌ Avatar not available. Add BEYOND_PRESENCE_API_KEY to .env")
                    continue

                if len(parts) < 2:
                    print("❌ Usage: avatar <setup|start|stop|status>")
                    continue

                avatar_cmd = parts[1].lower()

                if avatar_cmd == 'setup':
                    try:
                        print("🎭 Fetching available avatars...")
                        avatars = avatar_agent.bp_client.list_avatars()

                        if not avatars:
                            print("❌ No avatars available")
                            continue

                        print("\n📋 Available avatars:")
                        for i, avatar in enumerate(avatars, 1):
                            print(f"  {i}. {avatar.get('name', avatar.get('id'))}")

                        choice = input("\nSelect avatar (number or press Enter for first): ").strip()
                        avatar_id = None
                        if choice and choice.isdigit():
                            idx = int(choice) - 1
                            if 0 <= idx < len(avatars):
                                avatar_id = avatars[idx].get('id')

                        print("\n🔧 Setting up avatar agent...")
                        result = avatar_agent.setup_avatar(avatar_id=avatar_id)
                        print(f"✅ Avatar agent created!")
                        print(f"   Agent ID: {result.get('id')}")
                        print(f"   Avatar: {result.get('avatar_id')}")

                    except Exception as e:
                        print(f"❌ Failed to setup avatar: {e}")

                elif avatar_cmd == 'start':
                    if not avatar_agent.agent_id:
                        print("❌ Please run 'avatar setup' first")
                        continue

                    try:
                        print("🚀 Starting video session...")
                        session = avatar_agent.start_session()
                        avatar_session = session

                        print(f"\n✅ Video session started!")
                        print(f"   Session ID: {session.get('id')}")
                        if session.get('url'):
                            print(f"   URL: {session.get('url')}")
                        print("\nYou can now use 'ask' and 'find' commands.")
                        print("Avatar will present the results visually.")

                    except Exception as e:
                        print(f"❌ Failed to start session: {e}")

                elif avatar_cmd == 'stop':
                    if not avatar_session:
                        print("ℹ️  No active session")
                        continue

                    try:
                        print("🛑 Stopping video session...")
                        avatar_agent.end_session()
                        avatar_session = None
                        print("✅ Session ended")

                    except Exception as e:
                        print(f"❌ Failed to stop session: {e}")

                elif avatar_cmd == 'status':
                    if avatar_agent.agent_id:
                        print(f"✅ Avatar agent configured (ID: {avatar_agent.agent_id})")
                    else:
                        print("⚠️  Avatar not setup yet")

                    if avatar_session:
                        print(f"✅ Active session (ID: {avatar_session.get('id')})")
                    else:
                        print("ℹ️  No active session")

                else:
                    print(f"❌ Unknown avatar command: {avatar_cmd}")
                    print("Available: setup, start, stop, status")

            else:
                print(f"❌ Unknown command: {cmd}")
                print("Type 'help' for list of commands")

        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            if avatar_agent and avatar_session:
                print("Stopping avatar session...")
                try:
                    avatar_agent.end_session()
                except:
                    pass
            break
        except Exception as e:
            print(f"\n❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()
