#!/usr/bin/env python3
"""
Video Agent - YouTube/Instagram Video Analysis with Full Visual Comprehension
"""

import asyncio
import json
import time
import subprocess
from pathlib import Path
from typing import Optional, List, Dict
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VideoAgent:
    def __init__(self, workspace: str = "~/narrative-engine-agi"):
        self.workspace = Path(workspace).expanduser()
        self.download_dir = self.workspace / "downloads"
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.yt_dlp_available = self._check_yt_dlp()
        
    def _check_yt_dlp(self) -> bool:
        try:
            subprocess.run(["yt-dlp", "--version"], capture_output=True, timeout=5)
            return True
        except:
            return False
    
    async def download_video(self, url: str, platform: str = "auto") -> Optional[Path]:
        """Download video using yt-dlp"""
        if not self.yt_dlp_available:
            logger.error("yt-dlp not installed")
            return None
        
        timestamp = int(time.time())
        output_template = self.download_dir / f"video_{timestamp}.%(ext)s"
        
        try:
            result = subprocess.run(
                ["yt-dlp", "-f", "best[height<=720]", "-o", str(output_template), url],
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode == 0:
                # Find the downloaded file
                downloaded = list(self.download_dir.glob(f"video_{timestamp}.*"))
                if downloaded:
                    return downloaded[0]
        except Exception as e:
            logger.error(f"Download failed: {e}")
        
        return None
    
    async def extract_metadata(self, url: str) -> dict:
        """Extract video metadata"""
        if not self.yt_dlp_available:
            return {"error": "yt-dlp not available"}
        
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
                    "description": data.get("description", "")[:500],
                    "duration": data.get("duration"),
                    "uploader": data.get("uploader"),
                    "upload_date": data.get("upload_date"),
                    "view_count": data.get("view_count"),
                    "like_count": data.get("like_count"),
                    "thumbnail": data.get("thumbnail"),
                    "tags": data.get("tags", [])[:10],
                    "platform": "youtube" if "youtube" in url else "unknown"
                }
        except Exception as e:
            logger.error(f"Metadata extraction failed: {e}")
        
        return {"error": "Could not extract metadata", "url": url}
    
    async def extract_frames(self, video_path: Path, num_frames: int = 10) -> List[Path]:
        """Extract key frames from video"""
        frames_dir = self.download_dir / f"frames_{int(time.time())}"
        frames_dir.mkdir(exist_ok=True)
        
        try:
            # Get video duration
            result = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", 
                 "-of", "json", str(video_path)],
                capture_output=True,
                text=True,
                timeout=10
            )
            duration = float(json.loads(result.stdout)["format"]["duration"])
            
            # Calculate frame timestamps
            timestamps = [i * duration / (num_frames + 1) for i in range(1, num_frames + 1)]
            
            frames = []
            for i, ts in enumerate(timestamps):
                frame_path = frames_dir / f"frame_{i:03d}.jpg"
                subprocess.run(
                    ["ffmpeg", "-ss", str(ts), "-i", str(video_path), 
                     "-vframes", "1", "-q:v", "2", str(frame_path)],
                    capture_output=True,
                    timeout=10
                )
                if frame_path.exists():
                    frames.append(frame_path)
            
            return frames
        except Exception as e:
            logger.error(f"Frame extraction failed: {e}")
        
        return []
    
    async def analyze_video(self, url: str, platform: str = "auto") -> dict:
        """Full video analysis: metadata + frames + transcription"""
        logger.info(f"Analyzing video: {url}")
        
        # Extract metadata
        metadata = await self.extract_metadata(url)
        
        # Download video
        video_path = await self.download_video(url, platform)
        
        frames = []
        transcription = "Download failed - cannot extract audio"
        
        if video_path:
            # Extract frames
            frames = await self.extract_frames(video_path, num_frames=10)
            
            # Extract audio transcription
            transcription = await self._extract_transcription(video_path)
        
        return {
            "url": url,
            "platform": metadata.get("platform", "unknown"),
            "metadata": metadata,
            "video_path": str(video_path) if video_path else None,
            "frames_count": len(frames),
            "frames": [str(f) for f in frames],
            "transcription": transcription,
            "analysis": {
                "summary": f"Video: {metadata.get('title', 'Unknown')}",
                "duration": metadata.get("duration"),
                "key_moments": f"Captured {len(frames)} frames for visual analysis",
                "content_type": "video"
            }
        }
    
    async def _extract_transcription(self, video_path: Path) -> str:
        """Extract audio and transcribe"""
        try:
            audio_path = video_path.with_suffix(".wav")
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(video_path), "-vn", 
                 "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", str(audio_path)],
                capture_output=True,
                timeout=60
            )
            
            if audio_path.exists():
                # Try whisper
                try:
                    result = subprocess.run(
                        ["whisper", str(audio_path), "--model", "base", 
                         "--output_format", "txt", "--output_dir", str(self.download_dir)],
                        capture_output=True,
                        text=True,
                        timeout=120
                    )
                    if result.returncode == 0:
                        txt_file = audio_path.with_suffix(".txt")
                        if txt_file.exists():
                            return txt_file.read_text().strip()
                except:
                    pass
                
                return f"Audio extracted to {audio_path}. Whisper transcription required."
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
        
        return "Transcription not available"

# Singleton
_video_agent = None

def get_video_agent():
    global _video_agent
    if _video_agent is None:
        _video_agent = VideoAgent()
    return _video_agent

if __name__ == "__main__":
    async def main():
        agent = get_video_agent()
        result = await agent.analyze_video("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        print(json.dumps(result, indent=2, default=str))
    
    asyncio.run(main())
