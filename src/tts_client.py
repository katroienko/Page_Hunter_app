"""
ElevenLabs Text-to-Speech client for generating audio responses.
"""

import os
from elevenlabs import ElevenLabs, Voice, VoiceSettings
from typing import Optional
import base64


class TTSClient:
    """Client for text-to-speech using ElevenLabs"""

    def __init__(self, api_key: str, voice_id: Optional[str] = None):
        """
        Initialize TTS client

        Args:
            api_key: ElevenLabs API key
            voice_id: Optional voice ID (defaults to Rachel)
        """
        self.client = ElevenLabs(api_key=api_key)
        # Default to Rachel voice if not specified
        self.voice_id = voice_id or "21m00Tcm4TlvDq8ikWAM"

    def text_to_speech(
        self,
        text: str,
        model: str = "eleven_multilingual_v2",
        stability: float = 0.5,
        similarity_boost: float = 0.75,
        voice_id: str = None
    ) -> bytes:
        """
        Convert text to speech audio

        Args:
            text: Text to convert to speech
            model: ElevenLabs model to use
            stability: Voice stability (0-1)
            similarity_boost: Voice similarity (0-1)
            voice_id: Optional voice ID override

        Returns:
            Audio bytes (MP3 format)
        """
        try:
            # Use provided voice_id or default
            use_voice_id = voice_id or self.voice_id

            # Generate audio using text_to_speech API
            audio = self.client.text_to_speech.convert(
                text=text,
                voice_id=use_voice_id,
                model_id=model,
                voice_settings=VoiceSettings(
                    stability=stability,
                    similarity_boost=similarity_boost,
                    style=0.0,
                    use_speaker_boost=True
                )
            )

            # Convert generator to bytes
            audio_bytes = b"".join(audio)
            return audio_bytes

        except Exception as e:
            print(f"TTS generation failed: {e}")
            import traceback
            traceback.print_exc()
            raise

    def text_to_speech_base64(
        self,
        text: str,
        voice_id: str = None,
        **kwargs
    ) -> str:
        """
        Convert text to speech and return as base64 string

        Args:
            text: Text to convert
            voice_id: Optional voice ID override
            **kwargs: Additional arguments for text_to_speech

        Returns:
            Base64 encoded audio string
        """
        audio_bytes = self.text_to_speech(text, voice_id=voice_id, **kwargs)
        return base64.b64encode(audio_bytes).decode('utf-8')

    def save_audio(
        self,
        text: str,
        output_path: str,
        **kwargs
    ) -> str:
        """
        Convert text to speech and save to file

        Args:
            text: Text to convert
            output_path: Path to save audio file
            **kwargs: Additional arguments for text_to_speech

        Returns:
            Path to saved file
        """
        audio_bytes = self.text_to_speech(text, **kwargs)

        with open(output_path, 'wb') as f:
            f.write(audio_bytes)

        return output_path

    def list_voices(self):
        """
        List available voices

        Returns:
            List of available voices
        """
        try:
            voices = self.client.voices.get_all()
            return voices.voices
        except Exception as e:
            print(f"Failed to list voices: {e}")
            return []


# Popular voice IDs
VOICE_IDS = {
    "rachel": "21m00Tcm4TlvDq8ikWAM",  # American female
    "clyde": "2EiwWnXFnvU5JabPnv8n",   # American male
    "domi": "AZnzlk1XvdvUeBnXmlld",    # American female
    "dave": "CYw3kZ02Hs0563khs1Fj",    # British male
    "fin": "D38z5RcWu1voky8WS1ja",     # Irish male
    "sarah": "EXAVITQu4vr4xnSDxMaL",   # American female
    "antoni": "ErXwobaYiN019PkySvjV",  # American male
    "thomas": "GBv7mTt0atIp3Br8iCZE",  # American male
}
