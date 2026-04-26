---
name: video-browser-harness
description: Full video watching and analysis capability via browser automation. Watch YouTube, Instagram, and other video platforms with full visual comprehension, not just transcription.
---

# Video Browser Harness

Watch and analyze videos on YouTube, Instagram, and other platforms with full visual understanding.

## Capabilities

- Navigate to video URLs via browser automation
- Extract video metadata (title, description, duration, etc.)
- Capture frames at key intervals for visual analysis
- Transcribe audio using speech-to-text
- Provide full visual + audio comprehension
- Support for Instagram Reels, YouTube Shorts, regular videos

## Usage

### Watch YouTube Video
```
browser open url:"<youtube-url>" label:"video"
browser snapshot targetId:"video"
# Extract video info, capture frames, analyze
```

### Watch Instagram Video
```
browser open url:"<instagram-url>" label:"video"
browser snapshot targetId:"video"
```

### Download and Analyze
```
# Use yt-dlp for extraction
yt-dlp -o video.mp4 <url>
ffmpeg -i video.mp4 -vf "fps=1/5,scale=480:-1" frames/frame_%04d.jpg
# Analyze frames
```

## Implementation

The harness combines:
1. Browser navigation (CDP via OpenClaw browser skill)
2. Video download (yt-dlp)
3. Frame extraction (ffmpeg)
4. Visual analysis (vision model)
5. Audio transcription (whisper/stt)
6. Content synthesis

## Requirements

- yt-dlp: `pip install yt-dlp`
- ffmpeg: Already installed
- Browser automation skill: Already available
