"""
Beyond Presence API client for integrating AI avatars.
Handles agent creation, avatar management, and video sessions.
"""

import requests
from typing import Dict, Any, Optional, List
import json


class BeyondPresenceClient:
    """Client for Beyond Presence API"""

    def __init__(self, api_key: str, base_url: str = "https://api.bey.dev/v1"):
        """
        Initialize Beyond Presence client

        Args:
            api_key: Beyond Presence API key
            base_url: API base URL
        """
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {
            'x-api-key': api_key,
            'Content-Type': 'application/json'
        }

    def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Make HTTP request to Beyond Presence API

        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint path
            data: Request body data
            params: URL parameters

        Returns:
            Response data

        Raises:
            Exception: If request fails
        """
        url = f"{self.base_url}/{endpoint}"

        try:
            response = requests.request(
                method=method,
                url=url,
                headers=self.headers,
                json=data,
                params=params,
                timeout=30
            )
            response.raise_for_status()
            return response.json() if response.content else {}

        except requests.exceptions.RequestException as e:
            print(f"API request failed: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"Response status: {e.response.status_code}")
                print(f"Response body: {e.response.text}")
                try:
                    error_detail = e.response.json()
                    print(f"Error details: {error_detail}")
                except:
                    pass
            raise

    def list_avatars(self) -> List[Dict[str, Any]]:
        """
        List all available avatars

        Returns:
            List of avatar objects
        """
        response = self._make_request('GET', 'avatars')
        # API returns {"data": [...], "has_more": bool}
        if isinstance(response, dict) and 'data' in response:
            return response['data']
        return response

    def get_avatar(self, avatar_id: str) -> Dict[str, Any]:
        """
        Get specific avatar details

        Args:
            avatar_id: Avatar identifier

        Returns:
            Avatar object
        """
        return self._make_request('GET', f'avatars/{avatar_id}')

    def create_agent(
        self,
        avatar_id: str,
        system_prompt: str,
        name: Optional[str] = None,
        voice_id: Optional[str] = None,
        knowledge_base: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Create a new video agent

        Args:
            avatar_id: ID of avatar to use
            system_prompt: Agent's system prompt/instructions
            name: Optional agent name
            voice_id: Optional voice ID
            knowledge_base: Optional knowledge base configuration
            **kwargs: Additional agent configuration

        Returns:
            Created agent object
        """
        data = {
            'avatar_id': avatar_id,
            'system_prompt': system_prompt,
        }

        if name:
            data['name'] = name
        if voice_id:
            data['voice_id'] = voice_id
        if knowledge_base:
            data['knowledge_base'] = knowledge_base

        data.update(kwargs)

        return self._make_request('POST', 'agents', data=data)

    def update_agent(
        self,
        agent_id: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Update existing agent

        Args:
            agent_id: Agent identifier
            system_prompt: Updated system prompt
            **kwargs: Additional fields to update

        Returns:
            Updated agent object
        """
        data = {}
        if system_prompt:
            data['system_prompt'] = system_prompt
        data.update(kwargs)

        return self._make_request('PUT', f'agents/{agent_id}', data=data)

    def list_agents(self) -> List[Dict[str, Any]]:
        """
        List all agents

        Returns:
            List of agent objects
        """
        response = self._make_request('GET', 'agents')
        # API returns {"data": [...], "has_more": bool}
        if isinstance(response, dict) and 'data' in response:
            return response['data']
        return response

    def get_agent(self, agent_id: str) -> Dict[str, Any]:
        """
        Get specific agent details

        Args:
            agent_id: Agent identifier

        Returns:
            Agent object
        """
        return self._make_request('GET', f'agents/{agent_id}')

    def delete_agent(self, agent_id: str) -> bool:
        """
        Delete an agent

        Args:
            agent_id: Agent identifier

        Returns:
            True if deleted successfully
        """
        try:
            self._make_request('DELETE', f'agents/{agent_id}')
            return True
        except Exception:
            return False

    def create_session(
        self,
        agent_id: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Create a new session with an agent

        Args:
            agent_id: Agent identifier
            **kwargs: Additional session configuration

        Returns:
            Session object with connection details
        """
        # Try both 'calls' and 'sessions' endpoints
        # API might use 'calls' instead of 'sessions'
        data = {
            'agent_id': agent_id,
        }
        data.update(kwargs)

        print(f"Creating session with data: {data}")

        # Try sessions endpoint first
        try:
            result = self._make_request('POST', 'sessions', data=data)
            print(f"Session created via /sessions: {result}")
            return result
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 422:
                print("422 error with /sessions, trying /calls endpoint...")
                # Try calls endpoint as fallback
                try:
                    result = self._make_request('POST', 'calls', data=data)
                    print(f"Session created via /calls: {result}")
                    return result
                except Exception as e2:
                    print(f"Failed with /calls too: {e2}")
                    raise e  # Raise original error
            raise

    def get_session(self, session_id: str) -> Dict[str, Any]:
        """
        Get session details

        Args:
            session_id: Session identifier

        Returns:
            Session object
        """
        return self._make_request('GET', f'sessions/{session_id}')

    def end_session(self, session_id: str) -> bool:
        """
        End an active session

        Args:
            session_id: Session identifier

        Returns:
            True if ended successfully
        """
        try:
            self._make_request('DELETE', f'sessions/{session_id}')
            return True
        except Exception:
            return False


class DocumentAvatarAgent:
    """
    Integration between document agent and Beyond Presence avatar.
    Manages avatar that speaks document analysis responses.
    """

    def __init__(
        self,
        bp_client: BeyondPresenceClient,
        document_agent,
        avatar_id: Optional[str] = None
    ):
        """
        Initialize document avatar agent

        Args:
            bp_client: Beyond Presence client
            document_agent: Document analysis agent
            avatar_id: Optional specific avatar to use
        """
        self.bp_client = bp_client
        self.document_agent = document_agent
        self.avatar_id = avatar_id
        self.agent_id = None
        self.current_session = None

    def setup_avatar(
        self,
        avatar_id: Optional[str] = None,
        agent_name: str = "Document Analysis Assistant"
    ) -> Dict[str, Any]:
        """
        Setup avatar agent for document analysis

        Args:
            avatar_id: Avatar to use (if not set in constructor)
            agent_name: Name for the agent

        Returns:
            Agent configuration
        """
        if avatar_id:
            self.avatar_id = avatar_id

        # If no avatar specified, get first available
        if not self.avatar_id:
            avatars = self.bp_client.list_avatars()
            if not avatars:
                raise ValueError("No avatars available")
            self.avatar_id = avatars[0].get('id')

        # Create system prompt for avatar
        system_prompt = """You are a professional document analysis assistant.

Your role:
- Present document analysis results clearly and professionally
- Speak naturally and conversationally
- When citing information, mention page numbers naturally
- If asked about specific topics, explain you'll search the document first

You work with a document processing system that:
- Analyzes PDF documents up to 300+ pages
- Finds specific information with page citations
- Extracts all mentions of topics (salary, benefits, etc.)

When responding:
- Be concise but thorough
- Use natural speech patterns
- Reference page numbers when discussing facts
- Acknowledge when information is being retrieved
"""

        # Create agent
        agent = self.bp_client.create_agent(
            avatar_id=self.avatar_id,
            system_prompt=system_prompt,
            name=agent_name
        )

        self.agent_id = agent.get('id')
        return agent

    def start_session(self) -> Dict[str, Any]:
        """
        Start video session with avatar

        Returns:
            Session details including connection URL
        """
        if not self.agent_id:
            raise ValueError("Avatar not setup. Call setup_avatar() first.")

        session = self.bp_client.create_session(agent_id=self.agent_id)
        self.current_session = session
        return session

    def end_session(self) -> bool:
        """
        End current video session

        Returns:
            True if ended successfully
        """
        if not self.current_session:
            return False

        session_id = self.current_session.get('id')
        result = self.bp_client.end_session(session_id)
        self.current_session = None
        return result

    def process_document_query(
        self,
        doc_id: str,
        query: str,
        query_type: str = "ask"
    ) -> Dict[str, Any]:
        """
        Process document query and prepare for avatar response

        Args:
            doc_id: Document identifier
            query: User question or topic
            query_type: Type of query ("ask" or "find")

        Returns:
            Query result with avatar-formatted response
        """
        # Get document analysis
        if query_type == "find":
            result = self.document_agent.extract_all_mentions(doc_id, query)
        else:
            result = self.document_agent.answer_question(doc_id, query)

        # Format for avatar speech
        if 'answer' in result:
            avatar_response = result['answer']
        elif 'summary' in result:
            avatar_response = result['summary']
        else:
            avatar_response = "I couldn't find relevant information in the document."

        result['avatar_response'] = avatar_response
        return result
