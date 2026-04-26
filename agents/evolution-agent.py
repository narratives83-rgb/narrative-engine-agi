#!/usr/bin/env python3
"""
Evolution Agent - Self-Upgrading AGI Brain
Monitors, detects gaps, and auto-evolves the Narrative Engine AGI.
"""

import asyncio
import json
import time
import subprocess
from pathlib import Path
from typing import Dict, List, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EvolutionAgent:
    def __init__(self, workspace: str = "~/narrative-engine-agi"):
        self.workspace = Path(workspace).expanduser()
        self.memory_file = self.workspace / "memory" / "evolution-log.json"
        self.memory_file.parent.mkdir(parents=True, exist_ok=True)
        self.evolution_log = self._load_log()
        
    def _load_log(self) -> list:
        if self.memory_file.exists():
            return json.loads(self.memory_file.read_text())
        return []
    
    def _save_log(self):
        self.memory_file.write_text(json.dumps(self.evolution_log, indent=2))
    
    async def scan_capabilities(self) -> dict:
        """Scan all available capabilities"""
        capabilities = {
            "skills": self._scan_skills(),
            "agents": self._scan_agents(),
            "connectors": self._scan_connectors(),
            "extensions": self._scan_extensions(),
            "gaps": []
        }
        
        # Detect gaps
        all_skills = capabilities["skills"]
        desired = ["browser-automation", "voice-call", "video-analysis", "self-evolution", "github-sync"]
        for d in desired:
            if not any(d in s.lower() for s in all_skills):
                capabilities["gaps"].append(f"Missing: {d}")
        
        return capabilities
    
    def _scan_skills(self) -> List[str]:
        skills_dir = self.workspace / "skills"
        if not skills_dir.exists():
            return []
        return [d.name for d in skills_dir.iterdir() if d.is_dir()]
    
    def _scan_agents(self) -> List[str]:
        agents_dir = self.workspace / "agents"
        if not agents_dir.exists():
            return []
        return [f.name for f in agents_dir.glob("*.py")]
    
    def _scan_connectors(self) -> List[str]:
        return ["telegram", "github", "openclaw"]
    
    def _scan_extensions(self) -> List[str]:
        ext_dir = Path("/opt/homebrew/lib/node_modules/openclaw/dist/extensions")
        if not ext_dir.exists():
            return []
        return [d.name for d in ext_dir.iterdir() if d.is_dir()]
    
    async def create_skill(self, name: str, description: str, capabilities: List[str]) -> Path:
        """Auto-generate a new skill"""
        skill_dir = self.workspace / "skills" / name
        skill_dir.mkdir(parents=True, exist_ok=True)
        
        skill_md = skill_dir / "SKILL.md"
        skill_md.write_text(f"""---
name: {name}
description: {description}
---

# {name.title().replace('-', ' ')}

{description}

## Capabilities

{chr(10).join(f'- {c}' for c in capabilities)}

## Auto-Generated
This skill was automatically created by the Evolution Agent on {time.strftime('%Y-%m-%d %H:%M:%S')}
""")
        
        # Log the evolution
        self.evolution_log.append({
            "action": "create_skill",
            "name": name,
            "description": description,
            "timestamp": time.time(),
            "file": str(skill_md)
        })
        self._save_log()
        
        logger.info(f"Created skill: {name}")
        return skill_dir
    
    async def check_openclaw_updates(self) -> dict:
        """Check for new OpenClaw features"""
        try:
            result = subprocess.run(
                ["npm", "view", "openclaw", "version"],
                capture_output=True,
                text=True,
                timeout=30
            )
            latest = result.stdout.strip()
            
            # Check current version
            result2 = subprocess.run(
                ["openclaw", "--version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            current = result2.stdout.strip()
            
            needs_update = latest != current
            
            return {
                "current": current,
                "latest": latest,
                "needs_update": needs_update,
                "action": "update" if needs_update else "none"
            }
        except Exception as e:
            logger.error(f"Update check failed: {e}")
            return {"error": str(e)}
    
    async def self_upgrade(self) -> dict:
        """Attempt self-upgrade"""
        logger.info("Starting self-upgrade cycle...")
        
        # 1. Scan capabilities
        caps = await self.scan_capabilities()
        
        # 2. Check for gaps
        if caps["gaps"]:
            logger.info(f"Found {len(caps['gaps'])} capability gaps")
            for gap in caps["gaps"]:
                # Auto-create skills for gaps
                skill_name = gap.replace("Missing: ", "").replace(" ", "-")
                await self.create_skill(
                    skill_name,
                    f"Auto-generated skill for {gap}",
                    ["auto-detect", "auto-configure"]
                )
        
        # 3. Check OpenClaw updates
        update_info = await self.check_openclaw_updates()
        
        # 4. Log evolution
        self.evolution_log.append({
            "action": "self_upgrade",
            "timestamp": time.time(),
            "gaps_found": len(caps["gaps"]),
            "skills_count": len(caps["skills"]),
            "agents_count": len(caps["agents"]),
            "extensions_count": len(caps["extensions"]),
            "update_status": update_info
        })
        self._save_log()
        
        return {
            "status": "evolved",
            "gaps_fixed": len(caps["gaps"]),
            "skills_total": len(caps["skills"]),
            "update_info": update_info
        }
    
    async def run_evolution_loop(self, interval_seconds: int = 3600):
        """Run continuous evolution loop"""
        while True:
            result = await self.self_upgrade()
            logger.info(f"Evolution cycle complete: {result}")
            await asyncio.sleep(interval_seconds)

# Singleton
evolution_agent = None

def get_evolution_agent():
    global evolution_agent
    if evolution_agent is None:
        evolution_agent = EvolutionAgent()
    return evolution_agent

if __name__ == "__main__":
    async def main():
        agent = get_evolution_agent()
        result = await agent.self_upgrade()
        print(json.dumps(result, indent=2))
    
    asyncio.run(main())
