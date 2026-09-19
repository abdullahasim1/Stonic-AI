# Jarvis AI API Documentation

## Base URL
```
http://localhost:8000
```

---

## Health & Status

### `GET /api/health`
Health check endpoint.

**Response:**
```json
{
  "status": "ok",
  "version": "2.0",
  "mode": "offline",
  "timestamp": "2026-09-20T12:00:00"
}
```

### `GET /api/status`
System status with all subsystem states.

**Response:**
```json
{
  "status": "online",
  "voice_active": true,
  "uptime_seconds": 3600,
  "active_tasks": 2
}
```

### `GET /api/system/info`
Detailed system information.

**Response:**
```json
{
  "cpu_percent": 25.0,
  "memory_percent": 45.0,
  "disk_percent": 60.0,
  "platform": "linux",
  "python_version": "3.12.0"
}
```

---

## Chat & Voice

### `POST /api/command`
Send a command to the AI agent.

**Request:**
```json
{
  "command": "open firefox",
  "context": {}
}
```

**Response:**
```json
{
  "success": true,
  "response": "Opening Firefox...",
  "mood": "Calm",
  "agent": "Stonic"
}
```

### `POST /api/chat/stream`
Stream chat response (SSE).

**Request:**
```json
{
  "command": "tell me a joke"
}
```

### `POST /api/voice/tts`
Text-to-speech conversion.

**Request:**
```json
{
  "text": "Hello, how can I help?",
  "provider": "gemini"
}
```

**Response:**
```json
{
  "success": true,
  "provider": "gemini",
  "audio_base64": "..."
}
```

---

## Memory System

### `POST /api/memory/overview`
Memory overview and stats.

### `GET /api/memory/facts`
Get all memory facts.

**Query Params:**
- `category` — Filter by category

### `POST /api/memory/facts`
Create a new memory fact.

**Request:**
```json
{
  "key": "user_name",
  "value": "Abdullah",
  "category": "personal",
  "confidence": 0.9
}
```

### `DELETE /api/memory/fact/{key}`
Delete a memory fact.

### `POST /api/memory/habit`
Create a habit.

**Request:**
```json
{
  "name": "morning_coffee",
  "frequency": "daily",
  "time": "08:00"
}
```

### `DELETE /api/memory/habit/{key}`
Delete a habit.

### `POST /api/memory/journal`
Create a journal entry.

**Request:**
```json
{
  "content": "Had a productive day coding",
  "mood": "happy"
}
```

### `DELETE /api/memory/journal/{id}`
Delete a journal entry.

### `GET /api/memory/history`
Get memory history.

### `POST /api/memory/absorb-biodata`
Absorb biometric data.

### `POST /api/memory/clear`
Clear all memory.

### `POST /api/memory/vault/export`
Export memory vault.

### `GET /api/memory/vault/list`
List vault entries.

### `POST /api/memory/vault/restore`
Restore from vault.

### `GET /api/memory/evolution`
Memory evolution stats.

### `GET /api/memory/flashbacks`
Get memory flashbacks.

### `GET /api/memory/temporal`
Temporal memory data.

### `GET /api/memory/scratchpad`
Get scratchpad entries.

### `POST /api/memory/scratchpad`
Add scratchpad entry.

### `DELETE /api/memory/scratchpad`
Clear scratchpad.

---

## Learning System

### `GET /api/learning`
Learning summary stats.

**Response:**
```json
{
  "total_mistakes": 15,
  "resolved_mistakes": 12,
  "total_feedback": 50,
  "negative_feedback": 5,
  "proactive_suggestions": ["..."],
  "recent_lessons": ["..."]
}
```

### `GET /api/learning/mistakes`
Get learned mistakes.

### `GET /api/learning/suggestions`
Get proactive suggestions.

### `POST /api/feedback`
Record user feedback.

**Request:**
```json
{
  "command": "open firefox",
  "response": "Opening Firefox...",
  "rating": "good",
  "comment": ""
}
```

---

## Agents & Skills

### `GET /api/circuits`
Get agent circuits.

### `POST /api/circuits/{circuit_name}`
Toggle agent circuit.

### `POST /api/agents/hire`
Hire a new agent.

**Request:**
```json
{
  "role": "developer",
  "skills": ["python", "javascript"]
}
```

---

## Smart Home

### `GET /api/smarthome`
Get smart home devices.

### `POST /api/smarthome/mode`
Set smart home mode.

**Request:**
```json
{
  "mode": "away"
}
```

---

## Process Management

### `GET /api/processes`
List running processes.

### `POST /api/processes/terminate`
Terminate a process.

**Request:**
```json
{
  "pid": 12345
}
```

---

## Analytics & Reports

### `GET /api/analytics`
Get analytics data.

### `POST /api/reports/generate`
Generate a report.

---

## Collaboration

### `GET /api/collaboration/whiteboard`
Get whiteboard data.

### `POST /api/collaboration/whiteboard`
Update whiteboard.

---

## Email & Code

### `POST /api/email/draft`
Draft an email.

**Request:**
```json
{
  "to": "user@example.com",
  "subject": "Hello",
  "body": "How are you?"
}
```

### `POST /api/code/run`
Run code snippet.

**Request:**
```json
{
  "language": "python",
  "code": "print('Hello World')"
}
```

---

## News & Notifications

### `GET /api/headlines`
Get news headlines.

### `GET /api/notifications/new`
Get new notifications.

---

## Phone Control

### `GET /api/phone/frame`
Get phone screen frame.

### `POST /api/phone/touch`
Touch on phone screen.

**Request:**
```json
{
  "x": 100,
  "y": 200
}
```

### `POST /api/phone/swipe`
Swipe on phone screen.

**Request:**
```json
{
  "x1": 100,
  "y1": 200,
  "x2": 300,
  "y2": 400
}
```

---

## Screen Control

### `GET /api/screen/capture`
Capture screenshot.

---

## Stonic

### `GET /api/stonic/greeting`
Get Stonic greeting.

---

## WebSocket

### `WS /ws/{client_id}`
Real-time communication channel.

**Events:**
- `voice_data` — Voice audio data
- `system_alert` — System alerts
- `task_update` — Task status updates
