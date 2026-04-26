#!/usr/bin/env python3
"""
Narrative Engine AGI - Agent Orchestrator
Manages multi-agent coordination, task distribution, and consensus building.
"""

import asyncio
import json
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AgentState(Enum):
    IDLE = "idle"
    WORKING = "working"
    WAITING = "waiting"
    ERROR = "error"
    EVOLVING = "evolving"

@dataclass
class Agent:
    agent_id: str
    agent_type: str
    state: AgentState = AgentState.IDLE
    current_task: Optional[str] = None
    capabilities: List[str] = field(default_factory=list)
    memory: Dict[str, Any] = field(default_factory=dict)
    last_active: float = field(default_factory=time.time)
    
    def to_dict(self):
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "state": self.state.value,
            "current_task": self.current_task,
            "capabilities": self.capabilities,
            "last_active": self.last_active
        }

@dataclass
class Task:
    task_id: str
    description: str
    agent_type: str
    priority: int = 1
    status: str = "pending"
    created_at: float = field(default_factory=time.time)
    assigned_agent: Optional[str] = None
    result: Optional[Any] = None
    
    def to_dict(self):
        return {
            "task_id": self.task_id,
            "description": self.description,
            "agent_type": self.agent_type,
            "priority": self.priority,
            "status": self.status,
            "created_at": self.created_at,
            "assigned_agent": self.assigned_agent
        }

class AgentOrchestrator:
    def __init__(self):
        self.agents: Dict[str, Agent] = {}
        self.tasks: Dict[str, Task] = {}
        self.message_queue: asyncio.Queue = asyncio.Queue()
        self.consensus_threshold = 0.7
        
    async def register_agent(self, agent_type: str, capabilities: List[str]) -> Agent:
        agent_id = f"{agent_type}-{len(self.agents)}"
        agent = Agent(
            agent_id=agent_id,
            agent_type=agent_type,
            capabilities=capabilities
        )
        self.agents[agent_id] = agent
        logger.info(f"Registered agent: {agent_id} with capabilities: {capabilities}")
        return agent
    
    async def create_task(self, description: str, agent_type: str, priority: int = 1) -> Task:
        task_id = f"task-{len(self.tasks)}"
        task = Task(
            task_id=task_id,
            description=description,
            agent_type=agent_type,
            priority=priority
        )
        self.tasks[task_id] = task
        logger.info(f"Created task: {task_id} for {agent_type}")
        return task
    
    async def assign_task(self, task_id: str, agent_id: str):
        task = self.tasks.get(task_id)
        agent = self.agents.get(agent_id)
        
        if not task or not agent:
            raise ValueError("Task or agent not found")
            
        if task.agent_type != agent.agent_type:
            raise ValueError(f"Agent type mismatch: {task.agent_type} vs {agent.agent_type}")
            
        task.assigned_agent = agent_id
        task.status = "assigned"
        agent.current_task = task_id
        agent.state = AgentState.WORKING
        
        logger.info(f"Assigned task {task_id} to agent {agent_id}")
    
    async def route_message(self, from_agent: str, to_agent: str, message: dict):
        await self.message_queue.put({
            "from": from_agent,
            "to": to_agent,
            "message": message,
            "timestamp": time.time()
        })
        logger.info(f"Routed message from {from_agent} to {to_agent}")
    
    async def build_consensus(self, agents: List[str], proposal: dict) -> dict:
        """Multi-agent consensus building"""
        votes = []
        for agent_id in agents:
            agent = self.agents.get(agent_id)
            if agent and agent.state == AgentState.IDLE:
                # Simulate agent voting
                vote = await self._simulate_vote(agent, proposal)
                votes.append(vote)
        
        approval_rate = sum(votes) / len(votes) if votes else 0
        
        return {
            "approved": approval_rate >= self.consensus_threshold,
            "approval_rate": approval_rate,
            "votes": len(votes),
            "proposal": proposal
        }
    
    async def _simulate_vote(self, agent: Agent, proposal: dict) -> float:
        # Placeholder - in real implementation, agents would analyze and vote
        await asyncio.sleep(0.1)
        return 0.8  # Simulated approval
    
    async def get_status(self) -> dict:
        return {
            "agents": {aid: a.to_dict() for aid, a in self.agents.items()},
            "tasks": {tid: t.to_dict() for tid, t in self.tasks.items()},
            "queue_size": self.message_queue.qsize()
        }
    
    async def evolve_agents(self):
        """Trigger self-evolution for all agents"""
        for agent_id, agent in self.agents.items():
            if agent.state == AgentState.IDLE:
                agent.state = AgentState.EVOLVING
                logger.info(f"Agent {agent_id} entering evolution mode")
                # Evolution logic here
                await asyncio.sleep(1)
                agent.state = AgentState.IDLE

# Singleton instance
_orchestrator = None

def get_orchestrator() -> AgentOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AgentOrchestrator()
    return _orchestrator

if __name__ == "__main__":
    async def main():
        orch = get_orchestrator()
        
        # Register agents
        await orch.register_agent("browser", ["navigation", "scraping", "automation"])
        await orch.register_agent("coder", ["coding", "reviewing", "refactoring"])
        await orch.register_agent("research", ["searching", "analyzing", "summarizing"])
        
        # Create tasks
        task1 = await orch.create_task("Scrape latest AI papers", "browser", 2)
        task2 = await orch.create_task("Implement browser harness", "coder", 1)
        
        # Get status
        status = await orch.get_status()
        print(json.dumps(status, indent=2))
    
    asyncio.run(main())
