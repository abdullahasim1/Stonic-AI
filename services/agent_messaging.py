"""Inter-agent messaging system for Jarvis AI."""

import uuid
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

AGENTS = ["JARVIS", "ALICE", "BOB", "CAROL", "DAVE"]


@dataclass
class AgentMessage:
    id: str
    sender: str
    recipient: str
    content: str
    msg_type: str  # task, result, delegation, info
    priority: str  # low, normal, high, urgent
    timestamp: float
    status: str  # pending, delivered, read
    metadata: Dict = field(default_factory=dict)


class AgentMessaging:
    def __init__(self):
        self._queue: List[AgentMessage] = []

    def send(self, sender: str, recipient: str, content: str,
             msg_type: str = "info", priority: str = "normal",
             metadata: Optional[Dict] = None) -> AgentMessage:
        msg = AgentMessage(
            id=str(uuid.uuid4()),
            sender=sender,
            recipient=recipient,
            content=content,
            msg_type=msg_type,
            priority=priority,
            timestamp=time.time(),
            status="pending",
            metadata=metadata or {},
        )
        self._queue.append(msg)
        return msg

    def receive(self, recipient: str) -> List[AgentMessage]:
        pending = [m for m in self._queue if m.recipient == recipient and m.status == "pending"]
        for m in pending:
            m.status = "delivered"
        return pending

    def inbox(self, recipient: str) -> List[AgentMessage]:
        return [m for m in self._queue if m.recipient == recipient]

    def delegate(self, sender: str, recipient: str, task_description: str,
                 context: Optional[Dict] = None) -> AgentMessage:
        meta = {"task_description": task_description}
        if context:
            meta["context"] = context
        return self.send(sender, recipient, task_description,
                         msg_type="delegation", priority="high", metadata=meta)

    def reply(self, original_message_id: str, sender: str, content: str) -> Optional[AgentMessage]:
        original = next((m for m in self._queue if m.id == original_message_id), None)
        if not original:
            return None
        return self.send(sender, original.sender, content,
                         msg_type="info", priority=original.priority,
                         metadata={"reply_to": original_message_id})

    def broadcast(self, sender: str, content: str, msg_type: str = "info") -> List[AgentMessage]:
        return [self.send(sender, agent, content, msg_type=msg_type)
                for agent in AGENTS if agent != sender]

    def get_stats(self) -> Dict:
        stats: Dict = {"by_agent": {}, "by_type": {}, "by_status": {}}
        for m in self._queue:
            stats["by_agent"][m.sender] = stats["by_agent"].get(m.sender, 0) + 1
            stats["by_agent"][m.recipient] = stats["by_agent"].get(m.recipient, 0) + 1
            stats["by_type"][m.msg_type] = stats["by_type"].get(m.msg_type, 0) + 1
            stats["by_status"][m.status] = stats["by_status"].get(m.status, 0) + 1
        return stats

    def clear_delivered(self, older_than_seconds: int = 3600) -> int:
        now = time.time()
        before = len(self._queue)
        self._queue = [
            m for m in self._queue
            if not (m.status == "delivered" and now - m.timestamp > older_than_seconds)
        ]
        return before - len(self._queue)
