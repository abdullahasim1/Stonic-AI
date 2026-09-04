"""Activity Logger - Logs all agent activities for auditing and analytics."""
import json
import os
from datetime import datetime
from typing import Dict, List, Any, Optional


class ActivityLogger:
    """Logs agent activities to a JSON log file for auditing and analysis."""
    
    def __init__(self, log_path: str = "data/jarvis_activity.log"):
        self.log_path = log_path
        self.ensure_log_dir()
    
    def ensure_log_dir(self):
        """Ensure the log directory exists."""
        log_dir = os.path.dirname(self.log_path)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
    
    def log_activity(self, agent: str, command: str, response: str, 
                     duration: float, success: bool, **kwargs) -> Dict[str, Any]:
        """Log a single activity entry."""
        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "agent": agent,
            "command": command,
            "response": response[:200] if response else "",
            "duration_seconds": round(duration, 2),
            "success": success,
            "kwargs": kwargs
        }
        
        # Append to log file
        self.ensure_log_dir()
        with open(self.log_path, "a") as f:
            f.write(json.dumps(entry) + "\n")
        
        return entry
    
    def get_recent_activities(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent activities from the log file."""
        entries = []
        if not os.path.exists(self.log_path):
            return entries
        
        with open(self.log_path, "r") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        
        # Return most recent first, limited
        return entries[:limit]
    
    def get_agent_stats(self, agent_name: str) -> Dict[str, Any]:
        """Get statistics for a specific agent."""
        activities = self.get_recent_activities(100)
        
        agent_activities = [a for a in activities if a.get("agent") == agent_name]
        
        total = len(agent_activities)
        successful = sum(1 for a in agent_activities if a.get("success", False))
        failed = total - successful
        avg_duration = sum(a.get("duration_seconds", 0) for a in agent_activities) / total if total > 0 else 0
        
        # Count by command type
        command_counts: Dict[str, int] = {}
        for a in agent_activities:
            cmd = a.get("command", "")
            if cmd:
                prefix = cmd.split()[0] if cmd.split() else "other"
                command_counts[prefix] = command_counts.get(prefix, 0) + 1
        
        return {
            "agent": agent_name,
            "total_commands": total,
            "successful": successful,
            "failed": failed,
            "success_rate": round((successful / total * 100) if total > 0 else 0, 2),
            "average_duration": round(avg_duration, 2),
            "command_breakdown": command_counts
        }
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get overall system statistics."""
        activities = self.get_recent_activities(200)
        
        total = len(activities)
        successful = sum(1 for a in activities if a.get("success", False))
        failed = total - successful
        avg_duration = sum(a.get("duration_seconds", 0) for a in activities) / total if total > 0 else 0
        
        # Count by agent
        agent_counts: Dict[str, int] = {}
        for a in activities:
            agent = a.get("agent", "unknown")
            agent_counts[agent] = agent_counts.get(agent, 0) + 1
        
        # Count by success
        success_counts: Dict[str, int] = {"successful": 0, "failed": 0}
        for a in activities:
            if a.get("success", False):
                success_counts["successful"] += 1
            else:
                success_counts["failed"] += 1
        
        # Command types
        command_counts: Dict[str, int] = {}
        for a in activities:
            cmd = a.get("command", "")
            if cmd:
                prefix = cmd.split()[0] if cmd.split() else "other"
                command_counts[prefix] = command_counts.get(prefix, 0) + 1
        
        return {
            "total_commands": total,
            "successful": successful,
            "failed": failed,
            "success_rate": round((successful / total * 100) if total > 0 else 0, 2),
            "average_duration": round(avg_duration, 2),
            "agents": agent_counts,
            "command_breakdown": command_counts
        }


# Global logger instance
_activity_logger: Optional[ActivityLogger] = None


def get_activity_logger() -> ActivityLogger:
    """Get or create the global activity logger instance."""
    global _activity_logger
    if _activity_logger is None:
        _activity_logger = ActivityLogger()
    return _activity_logger


def log_activity(agent: str, command: str, response: str, 
                 duration: float, success: bool, **kwargs) -> Dict[str, Any]:
    """Convenience function to log activity."""
    return get_activity_logger().log_activity(agent, command, response, duration, success, **kwargs)


def get_recent_activities(limit: int = 50) -> List[Dict[str, Any]]:
    """Convenience function to get recent activities."""
    return get_activity_logger().get_recent_activities(limit)


def get_agent_stats(agent_name: str) -> Dict[str, Any]:
    """Convenience function to get agent stats."""
    return get_activity_logger().get_agent_stats(agent_name)


def get_system_stats() -> Dict[str, Any]:
    """Convenience function to get system stats."""
    return get_activity_logger().get_system_stats()
# Module-level instance for convenience (used via: activity_logger.log_activity())
activity_logger = ActivityLogger()
