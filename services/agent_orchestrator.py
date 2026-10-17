"""
Agent Orchestrator — Native LLM Function Calling Loop
=====================================================
The brain that lets Stonic control the whole system via voice/text.

Flow:
  user command → LLM (with tools) → tool call → risk check → execute
  → (optional) vision verify → LLM sees result → reply / next tool call

Supports Groq (llama tool_use) and Gemini (function_declarations) with
automatic fallback. Multi-step: LLM can chain up to MAX_EXECUTION_STEPS tools.
"""

import asyncio
import json
from typing import Any, Dict, List, Optional

import httpx

from services.config import config
from services.tool_registry import tool_registry
from services.reply_engine import reply_engine


class AgentOrchestrator:
    """Multi-step tool-use loop between LLM and the local system."""

    def __init__(self):
        self._groq_key = config.api_keys.GROQ_API_KEY
        self._groq_url = config.api_endpoints.GROQ_API_BASE_URL
        self._gemini_key = config.api_keys.GEMINI_API_KEY
        self._tool_model = config.function_calling.GROQ_TOOL_MODEL
        self._gemini_tool_model = config.function_calling.GEMINI_TOOL_MODEL

    # ==========================================================================
    # Provider calls
    # ==========================================================================

    async def _call_groq_tools(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        """Call Groq chat.completions with tools. Returns raw response JSON."""
        if not self._groq_key:
            return None
        # Config may store the full completions URL or just the base — handle both
        base = self._groq_url.rstrip("/")
        if base.endswith("/chat/completions"):
            url = base
        else:
            url = f"{base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self._groq_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self._tool_model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
            "max_tokens": 2048,
        }
        try:
            async with httpx.AsyncClient(timeout=config.timeouts.GROQ_TOOL_TIMEOUT) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                return resp.json()
        except Exception as e:
            print(f"[Orchestrator] Groq tool call failed: {e}")
            return None

    async def _call_gemini_tools(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        """Call Gemini with function declarations (fallback path)."""
        if not self._gemini_key:
            return None

        def _sanitize_gemini_schema(schema: Any) -> Any:
            if not isinstance(schema, dict):
                return schema
            s = dict(schema)
            if s.get("type") == "array" and "items" not in s:
                s["items"] = {"type": "string"}
            if "properties" in s and isinstance(s["properties"], dict):
                s["properties"] = {k: _sanitize_gemini_schema(v) for k, v in s["properties"].items()}
            if "items" in s and isinstance(s["items"], dict):
                s["items"] = _sanitize_gemini_schema(s["items"])
            return s

        # Convert OpenAI-style tools → Gemini function_declarations
        declarations = []
        for t in tools:
            fn = t.get("function", {})
            params = _sanitize_gemini_schema(fn.get("parameters", {}))
            declarations.append({
                "name": fn.get("name"),
                "description": fn.get("description"),
                "parameters": params,
            })

        # Convert messages → Gemini contents
        contents = []
        system_text = ""
        for m in messages:
            role = m.get("role")
            content = m.get("content") or ""
            if role == "system":
                system_text += content + "\n"
                continue
            parts = []
            if content:
                parts.append({"text": content})
            if role == "assistant" and m.get("tool_calls"):
                for tc in m["tool_calls"]:
                    fn = tc.get("function", {})
                    parts.append({
                        "functionCall": {
                            "name": fn.get("name"),
                            "args": json.loads(fn.get("arguments") or "{}"),
                        }
                    })
            if role == "tool":
                parts.append({
                    "functionResponse": {
                        "name": m.get("name", "tool"),
                        "response": {"result": m.get("content", "")},
                    }
                })
            if parts:
                contents.append({
                    "role": "model" if role == "assistant" else "user",
                    "parts": parts,
                })

        payload: Dict[str, Any] = {
            "contents": contents,
            "tools": [{"functionDeclarations": declarations}],
        }
        if system_text.strip():
            payload["systemInstruction"] = {"parts": [{"text": system_text.strip()}]}

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self._gemini_tool_model}:generateContent"
        )
        try:
            async with httpx.AsyncClient(timeout=config.timeouts.GEMINI_API_TIMEOUT) as client:
                resp = await client.post(
                    url,
                    params={"key": self._gemini_key},
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()
                # Normalize Gemini response → OpenAI-ish structure
                return self._normalize_gemini(data)
        except Exception as e:
            err_text = ""
            if hasattr(e, "response") and e.response is not None:
                err_text = f" Response: {e.response.text[:300]}"
            print(f"[Orchestrator] Gemini tool call failed: {e}{err_text}")
            return None

    def _normalize_gemini(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Convert Gemini generateContent response to OpenAI-like shape."""
        candidates = data.get("candidates") or [{}]
        cand = candidates[0] if candidates else {}
        parts = (cand.get("content") or {}).get("parts") or []
        text = ""
        tool_calls = []
        for p in parts:
            if "text" in p:
                text += p["text"]
            fc = p.get("functionCall")
            if fc:
                tool_calls.append({
                    "id": f"call_{len(tool_calls)}",
                    "type": "function",
                    "function": {
                        "name": fc.get("name"),
                        "arguments": json.dumps(fc.get("args") or {}),
                    },
                })
        return {
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": text or None,
                    "tool_calls": tool_calls or None,
                }
            }]
        }

    async def _call_llm_tools(self, messages, tools):
        """Try Groq first, then Gemini."""
        result = await self._call_groq_tools(messages, tools)
        if result:
            return result, "groq"
        result = await self._call_gemini_tools(messages, tools)
        if result:
            return result, "gemini"
        return None, None

    # ==========================================================================
    # Learning loop
    # ==========================================================================

    def _learn_reply(self, user_command: str, reply: str, actions_log: list):
        """Store real replies into the adaptive engine (zero-hardcode growth)."""
        if not reply or len(reply.strip()) < 8:
            return
        try:
            from services.local_ai.adaptive_engine import adaptive_engine
            tools_used = ", ".join(a.get("tool", "") for a in actions_log[:3]) or "none"
            adaptive_engine.store_llm_response(
                user_input=user_command[:200],
                llm_response=reply[:400],
                emotion="happy" if actions_log else "neutral",
                context={"tools": tools_used, "via": "orchestrator"},
            )
        except Exception as e:
            print(f"[Orchestrator] learn note: {e}")

    # ==========================================================================
    # Main orchestration loop
    # ==========================================================================

    async def run(
        self,
        user_command: str,
        system_context: str = "",
        on_event: Optional[Any] = None,
        risk_check: Optional[Any] = None,
        confirm_callback: Optional[Any] = None,
        cancel_message: str = "User cancelled the action.",
    ) -> Dict[str, Any]:
        """
        Execute a user command with native function calling.

        Args:
            user_command: raw text/voice command from the user
            system_context: persona/memory context (Stonic style)
            on_event: async callback(event: dict) for UI streaming
            risk_check: callable(tool, args) -> "allow"|"confirm"|"block"
            confirm_callback: async callable(tool, args, question) -> bool
                (called when risk_check returns "confirm")

        Returns:
            {"reply": str, "actions": [...], "success": bool}
        """
        tools = tool_registry.get_tools_for_llm()

        system_prompt = (
            (system_context or "") + "\n\n"
            "You have tools available to control this Linux system: files, apps, "
            "browser, system settings, camera and phone. Use tools when the user "
            "asks for a real action. For pure conversation, reply directly without "
            "tools. After a tool result, briefly confirm success in your own warm "
            "voice. Never invent tool results."
        )

        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_command},
        ]

        actions_log: List[Dict[str, Any]] = []
        max_steps = config.function_calling.MAX_EXECUTION_STEPS

        for step in range(max_steps):
            resp, provider = await self._call_llm_tools(messages, tools)
            if not resp:
                reply = await reply_engine.generate(
                    situation="llm_connection_failed",
                    context="tool orchestration loop",
                    emotion="stressed",
                )
                if not reply:
                    reply = "[LLM unreachable — orchestrator]"
                return {"reply": reply, "actions": actions_log, "success": False}

            choice = (resp.get("choices") or [{}])[0]
            message = choice.get("message") or {}
            tool_calls = message.get("tool_calls") or []

            # Final reply (no more tool calls)
            if not tool_calls:
                reply = message.get("content") or ""
                if not reply:
                    situation = "action_completed" if actions_log else "awaiting_user"
                    reply = await reply_engine.generate(
                        situation=situation,
                        context=f"{len(actions_log)} tool(s) executed for: {user_command[:80]}",
                        emotion="happy" if actions_log else "neutral",
                    )
                    if not reply:
                        reply = f"[LLM returned empty — {len(actions_log)} action(s) done]"
                # Learn: store dynamic replies so adaptive engine grows variety
                self._learn_reply(user_command, reply, actions_log)
                return {"reply": reply, "actions": actions_log, "success": True}

            # ── Parallel tool execution ─────────────────────────────────────────
            # All tool calls in one assistant turn run simultaneously via
            # asyncio.gather (3 tools → ~3x faster). Risk gating happens per
            # tool BEFORE execution; results return in original order so the
            # LLM message chain stays coherent.
            parsed_calls = []
            for tc in tool_calls:
                fn = tc.get("function", {})
                name = fn.get("name", "")
                try:
                    args = json.loads(fn.get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = {}
                parsed_calls.append((tc, name, args))

            async def _execute_one(tc, name, args):
                """Risk-gated single tool execution (safe to run in parallel)."""
                if not tool_registry.has_tool(name):
                    return {"success": False, "error": f"Unknown tool {name}"}, "unknown"
                decision = "allow"
                if risk_check:
                    decision = risk_check(name, args)
                if decision == "block":
                    return {"success": False, "error": "Blocked for safety — this action is not allowed."}, "block"
                if decision == "confirm":
                    if confirm_callback:
                        approved = await confirm_callback(name, args, user_command)
                        if approved:
                            return await tool_registry.execute_tool(name, args), "confirmed"
                        return {"success": False, "error": cancel_message}, "cancelled"
                    return {"success": False, "error": "Confirmation required but no callback available."}, "confirm"
                return await tool_registry.execute_tool(name, args), "allow"

            # Fire all tool calls in parallel
            outcomes = await asyncio.gather(
                *[_execute_one(tc, name, args) for tc, name, args in parsed_calls],
                return_exceptions=True,
            )

            # Collect in original order
            for (tc, name, args), outcome in zip(parsed_calls, outcomes):
                if isinstance(outcome, Exception):
                    tool_result = {"success": False, "error": f"{type(outcome).__name__}: {outcome}"}
                    decision = "error"
                else:
                    tool_result, decision = outcome

                actions_log.append({
                    "step": step + 1,
                    "tool": name,
                    "args": args,
                    "result_summary": _summarize(tool_result),
                    "approved": decision not in ("block",),
                    "parallel": len(parsed_calls) > 1,
                })

                if on_event:
                    try:
                        await on_event({
                            "type": "tool_result",
                            "tool": name,
                            "args": args,
                            "result": tool_result,
                        })
                    except Exception:
                        pass

                # Feed the result back to the LLM (order preserved)
                messages.append({
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [tc],
                })
                messages.append({
                    "role": "tool",
                    "name": name,
                    "tool_call_id": tc.get("id", f"call_{step}"),
                    "content": json.dumps(tool_result, default=str)[:4000],
                })

        reply = await reply_engine.generate(
            situation="max_steps_reached",
            context=f"stopped after {max_steps} steps on: {user_command[:80]}",
            emotion="calm",
        )
        if not reply:
            reply = f"[LLM unavailable — stopped at {max_steps} steps]"
        return {"reply": reply, "actions": actions_log, "success": True}


def _summarize(result: Dict[str, Any]) -> str:
    """Short human summary of a tool result for logging."""
    if not isinstance(result, dict):
        return str(result)[:120]
    if result.get("success"):
        for key in ("output", "content", "result", "message", "path", "deleted"):
            if result.get(key):
                return str(result[key])[:120]
        return "OK"
    return str(result.get("error", "failed"))[:120]


# Global singleton
agent_orchestrator = AgentOrchestrator()
