---
name: voice-communication
description: Enable voice chats and voice responses between user and OpenClaw agent with full duplex audio communication.
---

# Voice Communication System

Enable natural voice conversations between user and OpenClaw agent.

## Architecture

```
User Voice → Telegram Voice Message → OpenClaw → Speech-to-Text → AI Processing → Text-to-Speech → Voice Response
```

## Components

### 1. Speech-to-Text (Input)
- Telegram voice messages are automatically transcribed
- Can use Whisper API or local whisper model
- Supports multiple languages

### 2. Text-to-Speech (Output)
- ElevenLabs integration for high-quality voice synthesis
- Multiple voice options
- Custom voice cloning available
- Local TTS fallback using macOS `say` command

### 3. Voice Response Modes
- **Automatic**: Always respond with voice when user sends voice
- **On Demand**: User can request voice response with /voice command
- **Hybrid**: Text + voice summary for long responses

## Configuration

### ElevenLabs Setup
```json
{
  "voice": {
    "provider": "elevenlabs",
    "apiKey": "your-elevenlabs-api-key",
    "voiceId": "XB0fDUnXU5powFXDhCwa", // Default voice
    "model": "eleven_multilingual_v2"
  }
}
```

### Local TTS (macOS)
```bash
say -v "Samantha" "Hello, this is your AI assistant speaking"
```

## Usage

### Send Voice Response
```
[[audio_as_voice]]
MEDIA:/path/to/generated/audio.mp3
```

### In Conversation
- User sends voice message → AI transcribes → Processes → Generates voice response
- User sends text → AI can optionally respond with voice using `[[audio_as_voice]]`

## Telegram Integration

Telegram supports:
- Voice messages (OGG format)
- Audio files (MP3, etc.)
- Inline audio playback

## Implementation Notes

1. When user sends voice, transcribe first
2. Process the transcribed text normally
3. If response should be voice:
   - Generate TTS audio file
   - Include `[[audio_as_voice]]` directive
   - Attach audio file with `MEDIA:` line
4. Telegram will render as playable voice message

## Future Enhancements

- Real-time voice streaming (WebRTC)
- Voice activity detection
- Speaker diarization
- Voice cloning for personalized responses
- Multi-language voice support
