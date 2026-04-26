#!/usr/bin/env python3
"""
Memory Agent - Three-Tier Memory System for AGI
Working Memory → Episodic Memory → Semantic Memory
"""

import asyncio
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Any
import hashlib
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MemoryTier:
    def __init__(self, name: str, retention_seconds: float, path: Path):
        self.name = name
        self.retention = retention_seconds
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()
    
    def _load(self) -> dict:
        if self.path.exists():
            return json.loads(self.path.read_text())
        return {"entries": [], "metadata": {"created": time.time()}}
    
    def _save(self):
        self.path.write_text(json.dumps(self._data, indent=2))
    
    def add(self, content: dict) -> str:
        entry_id = hashlib.md5(f"{time.time()}{json.dumps(content)}".encode()).hexdigest()[:12]
        entry = {
            "id": entry_id,
            "content": content,
            "timestamp": time.time(),
            "tier": self.name
        }
        self._data["entries"].append(entry)
        self._cleanup()
        self._save()
        return entry_id
    
    def get(self, entry_id: str) -> Optional[dict]:
        for entry in self._data["entries"]:
            if entry["id"] == entry_id:
                return entry
        return None
    
    def search(self, query: str) -> List[dict]:
        results = []
        query_lower = query.lower()
        for entry in self._data["entries"]:
            content_str = json.dumps(entry["content"]).lower()
            if query_lower in content_str:
                results.append(entry)
        return sorted(results, key=lambda x: x["timestamp"], reverse=True)[:20]
    
    def _cleanup(self):
        now = time.time()
        if self.retention > 0:
            self._data["entries"] = [
                e for e in self._data["entries"]
                if now - e["timestamp"] < self.retention
            ]
    
    def consolidate(self) -> List[dict]:
        """Return entries ready for next tier"""
        if self.retention <= 0:
            return []
        now = time.time()
        old = [e for e in self._data["entries"] if now - e["timestamp"] > self.retention]
        self._data["entries"] = [e for e in self._data["entries"] if e not in old]
        self._save()
        return old

class MemoryAgent:
    def __init__(self, workspace: str = "~/narrative-engine-agi"):
        self.workspace = Path(workspace).expanduser()
        self.memory_dir = self.workspace / "memory"
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        
        # Three-tier memory
        self.working = MemoryTier(
            "working",
            retention_seconds=3600,  # 1 hour
            path=self.memory_dir / "working-memory.json"
        )
        
        self.episodic = MemoryTier(
            "episodic",
            retention_seconds=86400 * 7,  # 7 days
            path=self.memory_dir / "episodic-memory.json"
        )
        
        self.semantic = MemoryTier(
            "semantic",
            retention_seconds=0,  # Never expires
            path=self.memory_dir / "semantic-memory.json"
        )
        
        self.tiers = [self.working, self.episodic, self.semantic]
    
    async def remember(self, content: dict, tier: str = "working") -> str:
        """Store memory in specified tier"""
        tier_obj = getattr(self, tier, self.working)
        entry_id = tier_obj.add(content)
        logger.info(f"Stored memory [{tier}]: {entry_id}")
        return entry_id
    
    async def recall(self, query: str, tier: str = "all") -> List[dict]:
        """Search memories across tiers"""
        results = []
        search_tiers = self.tiers if tier == "all" else [getattr(self, tier, self.working)]
        
        for t in search_tiers:
            results.extend(t.search(query))
        
        return sorted(results, key=lambda x: x["timestamp"], reverse=True)[:30]
    
    async def consolidate(self):
        """Move old memories to next tier"""
        # Working → Episodic
        working_old = self.working.consolidate()
        for entry in working_old:
            self.episodic.add(entry["content"])
        
        # Episodic → Semantic (summarize first)
        episodic_old = self.episodic.consolidate()
        for entry in episodic_old:
            summary = await self._summarize(entry["content"])
            self.semantic.add(summary)
        
        logger.info(f"Consolidated: {len(working_old)} → episodic, {len(episodic_old)} → semantic")
        return {"working_to_episodic": len(working_old), "episodic_to_semantic": len(episodic_old)}
    
    async def _summarize(self, content: dict) -> dict:
        """Summarize episodic memory for semantic storage"""
        return {
            "type": "semantic_summary",
            "original_type": content.get("type", "unknown"),
            "summary": f"Event occurred at {content.get('timestamp', 'unknown time')}",
            "data": content
        }
    
    async def get_stats(self) -> dict:
        return {
            "working": len(self.working._data["entries"]),
            "episodic": len(self.episodic._data["entries"]),
            "semantic": len(self.semantic._data["entries"]),
            "total": sum(len(t._data["entries"]) for t in self.tiers)
        }
    
    async def run_consolidation_loop(self, interval_seconds: int = 3600):
        """Run continuous consolidation"""
        while True:
            result = await self.consolidate()
            logger.info(f"Consolidation complete: {result}")
            await asyncio.sleep(interval_seconds)

# Singleton
memory_agent = None

def get_memory_agent():
    global memory_agent
    if memory_agent is None:
        memory_agent = MemoryAgent()
    return memory_agent

if __name__ == "__main__":
    async def main():
        agent = get_memory_agent()
        
        # Test
        await agent.remember({"type": "conversation", "text": "Hello world"}, "working")
        await agent.remember({"type": "event", "text": "System started"}, "episodic")
        
        results = await agent.recall("hello")
        print(f"Found {len(results)} memories")
        
        stats = await agent.get_stats()
        print(json.dumps(stats, indent=2))
    
    asyncio.run(main())
