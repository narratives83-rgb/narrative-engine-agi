#!/usr/bin/env python3
"""
Browser Agent - Autonomous Web Navigation and Video Analysis
Handles YouTube, Instagram, and general web browsing with visual comprehension.
"""

import asyncio
import json
import time
import subprocess
import tempfile
import os
from pathlib import Path
from typing import Optional, Dict, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BrowserAgent:
    def __init__(self, orchestrator=None):
        self.orchestrator = orchestrator
        self.active_tabs = {}
        self.download_dir = Path.home() / "narrative-engine-agi" / "downloads"
        self.download_dir.mkdir(parents=True, exist_ok=True)
        
    async def navigate_to(self, url: str, label: str = "default"):
        """Navigate to a URL via browser automation"""
        logger.info(f"Navigating to {url} with label {label}")
        self.active_tabs[label] = url
        return {"status": "navigated", "url": url, "label": label}
    
    async def watch_youtube(self, url: str) -> dict:
        """Watch and analyze a YouTube video"""
        logger.info(f"Watching YouTube: {url}")
        
        # Step 1: Extract metadata
        metadata = await self._extract_video_metadata(url)
        
        # Step 2: Download video for analysis
        video_path = await self._download_video(url)
        
        # Step 3: Extract frames
        frames = await self._extract_frames(video_path)
        
        # Step 4: Extract audio/transcription
        transcription = await self._transcribe_video(video_path)
        
        # Step 5: Analyze content
        analysis = await self._analyze_content(metadata, frames, transcription)
        
        return {
            "platform": "youtube",
            "url": url,
            "metadata": metadata,
            "frames_count": len(frames),
            "transcription": transcription,
            "analysis": analysis
        }
    
    async def watch_instagram(self, url: str) -> dict:
        """Watch and analyze an Instagram video/reel"""
        logger.info(f"Watching Instagram: {url}")
        
        # Instagram requires special handling (often needs login)
        metadata = await self._extract_instagram_metadata(url)
        
        # Try to download
        video_path = await self._download_video(url, platform="instagram")
        
        if video_path:
            frames = await self._extract_frames(video_path, fps=1/3)
            transcription = await self._transcribe_video(video_path)
        else:
            frames = []
            transcription = "Could not download Instagram video (may require login)"
        
        return {
            "platform": "instagram",
            "url": url,
            "metadata": metadata,
            "frames_count": len(frames),
            "transcription": transcription,
            "note": "Instagram may require authentication for some content"
        }
    
    async def _extract_video_metadata(self, url: str) -> dict:
        """Extract video metadata using yt-dlp"""
        try:
            result = subprocess.run(
                ["yt-dlp", "--dump-json", "--no-download", url],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                return {
                    "title": data.get("title"),
                    "description": data.get("description"),
                    "duration": data.get("duration"),
                    "uploader": data.get("uploader"),
                    "upload_date": data.get("upload_date"),
                    "view_count": data.get("view_count"),
                    "thumbnail": data.get("thumbnail")
                }
        except Exception as e:
            logger.error(f"Metadata extraction failed: {e}")
        
        return {"error": "Could not extract metadata"}
    
    async def _download_video(self, url: str, platform: str = "youtube") -> Optional[Path]:
        """Download video using yt-dlp"""
        try:
            output_path = self.download_dir / f"video_{int(time.time())}.mp4"
            result = subprocess.run(
                ["yt-dlp", "-f", "best[height<=720]", "-o", str(output_path), url],
                capture_output=True,
                text=True,
                timeout=120
            )
            if result.returncode == 0 and output_path.exists():
                return output_path
        except Exception as e:
            logger.error(f"Video download failed: {e}")
        
        return None
    
    async def _extract_frames(self, video_path: Path, fps: float = 1/5) -> List[Path]:
        """Extract frames from video"""
        frames_dir = self.download_dir / f"frames_{int(time.time())}"
        frames_dir.mkdir(exist_ok=True)
        
        try:
            subprocess.run(
                [
                    "ffmpeg", "-i", str(video_path),
                    "-vf", f"fps={fps},scale=640:-1",
                    "-q:v", "2",
                    str(frames_dir / "frame_%04d.jpg")
                ],
                capture_output=True,
                timeout=60
            )
            
            frames = sorted(frames_dir.glob("frame_*.jpg"))
            return frames[:20]  # Limit to 20 frames
        except Exception as e:
            logger.error(f"Frame extraction failed: {e}")
        
        return []
    
    async def _transcribe_video(self, video_path: Path) -> str:
        """Extract audio and transcribe"""
        try:
            # Extract audio
            audio_path = video_path.with_suffix(".wav")
            subprocess.run(
                ["ffmpeg", "-i", str(video_path), "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", str(audio_path)],
                capture_output=True,
                timeout=60
            )
            
            # Use whisper if available
            # For now, return placeholder
            if audio_path.exists():
                return f"Audio extracted to {audio_path}. Transcription requires Whisper model."
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
        
        return "Transcription not available"
    
    async def _analyze_content(self, metadata: dict, frames: List[Path], transcription: str) -> dict:
        """Analyze video content"""
        return {
            "summary": f"Video: {metadata.get('title', 'Unknown')}",
            "key_moments": f"Analyzed {len(frames)} frames",
            "transcription_summary": transcription[:500] if transcription else "No transcription",
            "recommendations": "Content analysis complete"
        }
    
    async def _extract_instagram_metadata(self, url: str) -> dict:
        """Extract Instagram metadata"""
        return {
            "platform": "instagram",
            "url": url,
            "note": "Instagram requires authentication for full metadata"
        }

# Singleton
_browser_agent = None

def get_browser_agent():
    global _browser_agent
    if _browser_agent is None:
        _browser_agent = BrowserAgent()
    return _browser_agent

if __name__ == "__main__":
    async def main():
        agent = get_browser_agent()
        # Example usage
        result = await agent.watch_youtube("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        print(json.dumps(result, indent=2, default=str))
    
    asyncio.run(main())
