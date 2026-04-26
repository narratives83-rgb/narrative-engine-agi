#!/usr/bin/env python3
"""
Voice Agent - Full Duplex Voice Communication
Handles voice input (STT) and voice output (TTS) for OpenClaw.
"""

import asyncio
import json
import time
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, Dict
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VoiceAgent:
    def __init__(self, workspace: str = "~/narrative-engine-agi"):
        self.workspace = Path(workspace).expanduser()
        self.audio_dir = self.workspace / "media" / "audio"
        self.audio_dir.mkdir(parents=True, exist_ok=True)
        self.voice_enabled = True
        self.default_voice = "Samantha"  # macOS voice
        
    async def process_voice_input(self, audio_path: Path) -> str:
        """Transcribe voice message to text"""
        logger.info(f"Transcribing: {audio_path}")
        
        # Try whisper if available
        try:
            result = subprocess.run(
                ["whisper", str(audio_path), "--model", "base", "--output_format", "txt"],
                capture_output=True,
                text=True,
                timeout=60
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except:
            pass
        
        # Fallback: use speech recognition
        return f"[Voice message received - transcription requires whisper setup]"
    
    async def generate_voice_response(self, text: str, voice: Optional[str] = None) -> Path:
        """Generate voice response using TTS"""
        voice = voice or self.default_voice
        timestamp = int(time.time())
        output_path = self.audio_dir / f"response_{timestamp}.mp3"
        
        # Try ElevenLabs first (if API key available)
        elevenlabs_result = await self._try_elevenlabs(text, output_path)
        if elevenlabs_result:
            return output_path
        
        # Fallback: macOS say command (aiff format, convert to mp3)
        aiff_path = output_path.with_suffix(".aiff")
        subprocess.run(
            ["say", "-v", voice, "-o", str(aiff_path), text],
            capture_output=True,
            timeout=30
        )
        
        # Convert to mp3
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(aiff_path), "-ar", "24000", "-ac", "1", str(output_path)],
            capture_output=True,
            timeout=30
        )
        
        aiff_path.unlink(missing_ok=True)
        return output_path
    
    async def _try_elevenlabs(self, text: str, output_path: Path) -> bool:
        """Try ElevenLabs TTS if API key is available"""
        try:
            api_key = Path("~/.elevenlabs-api-key").expanduser().read_text().strip()
            if not api_key:
                return False
            
            import urllib.request
            url = "https://api.elevenlabs.io/v1/text-to-speech/XB0fDUnXU5powFXDhCwa"
            headers = {
                "xi-api-key": api_key,
                "Content-Type": "application/json"
            }
            data = json.dumps({
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {"stability": 0.5, "similarity_boost": 0.5}
            }).encode()
            
            req = urllib.request.Request(url, data=data, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=30) as response:
                output_path.write_bytes(response.read())
                return True
        except Exception as e:
            logger.debug(f"ElevenLabs failed: {e}")
        return False
    
    async def enable_voice_chat(self) -> dict:
        """Enable voice chat mode"""
        self.voice_enabled = True
        return {
            "status": "enabled",
            "mode": "full_duplex",
            "input": "stt",
            "output": "tts",
            "voice": self.default_voice
        }
    
    async def send_voice_message(self, text: str) -> str:
        """Generate voice message and return path for OpenClaw to send"""
        audio_path = await self.generate_voice_response(text)
        
        # Return the MEDIA directive for OpenClaw
        return f"""[[audio_as_voice]]
MEDIA:{audio_path}

{text}"""

# Singleton
_voice_agent = None

def get_voice_agent():
    global _voice_agent
    if _voice_agent is None:
        _voice_agent = VoiceAgent()
    return _voice_agent

if __name__ == "__main__":
    async def main():
        agent = get_voice_agent()
        result = await agent.generate_voice_response("Hello! Voice system is active.")
        print(f"Generated: {result}")
    
    asyncio.run(main())
