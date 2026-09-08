import os
import asyncio
import httpx
from typing import Optional, Any
from agents.memory_db import memory_db

class TelegramCompanionBridge:
    """
    24/7 Mobile Companion Sync Bridge.
    Connects your mobile phone (via Telegram) directly to Stonic AI & Jarvis.
    Uses outbound long-polling (getUpdates) requiring zero open ports or domain certificates.
    """

    def __init__(self, agent: Optional[Any] = None):
        self.agent = agent
        self.bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        self.allowed_user_id = os.environ.get("TELEGRAM_ALLOWED_USER_ID", "").strip()
        self.is_running = False
        self._offset = 0
        self._task = None

    def reload_config(self):
        self.bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        self.allowed_user_id = os.environ.get("TELEGRAM_ALLOWED_USER_ID", "").strip()

    async def start(self):
        self.reload_config()
        if not self.bot_token:
            print("📱 Telegram Bridge Standby: Add TELEGRAM_BOT_TOKEN to .env to enable 24/7 Mobile Sync.")
            return

        self.is_running = True
        print("📱 Telegram Mobile Companion Bridge Online! Listening for mobile messages...")
        
        async with httpx.AsyncClient(timeout=35.0) as client:
            while self.is_running:
                try:
                    url = f"https://api.telegram.org/bot{self.bot_token}/getUpdates"
                    params = {"offset": self._offset, "timeout": 20}
                    resp = await client.get(url, params=params)
                    
                    if resp.status_code == 200:
                        data = resp.json()
                        for update in data.get("result", []):
                            self._offset = update["update_id"] + 1
                            msg = update.get("message") or update.get("edited_message")
                            if not msg:
                                continue

                            chat_id = msg.get("chat", {}).get("id")
                            user_id = str(msg.get("from", {}).get("id", ""))
                            text = msg.get("text", "").strip()

                            # Security filter: if TELEGRAM_ALLOWED_USER_ID is set, restrict to authorized user
                            if self.allowed_user_id and user_id != self.allowed_user_id:
                                continue

                            if not text:
                                continue

                            # Indicate Stonic is typing on user's phone
                            try:
                                await client.post(
                                    f"https://api.telegram.org/bot{self.bot_token}/sendChatAction",
                                    json={"chat_id": chat_id, "action": "typing"}
                                )
                            except Exception:
                                pass

                            # Process command through Stonic
                            reply_text = ""
                            if self.agent:
                                res = await self.agent.execute_command(text, target_agent="STONIC")
                                reply_text = res.get("response", "")
                            
                            if not reply_text:
                                user_name = memory_db.get_fact("user_name") or "dost"
                                recent = memory_db.get_recent_conversations(limit=1)
                                last_topic = recent[0].get("summary", "") if recent else ""
                                if last_topic:
                                    reply_text = f"{user_name}, tumhara message mil gaya. Pichli baat '{last_topic}' yaad hai. Batao, kya karna hai?"
                                else:
                                    reply_text = f"{user_name}, tumhara message mil gaya. Batao kya karna hai?"

                            # Send response back to user's Telegram
                            await client.post(
                                f"https://api.telegram.org/bot{self.bot_token}/sendMessage",
                                json={"chat_id": chat_id, "text": reply_text}
                            )

                    elif resp.status_code == 401:
                        print("⚠️ Telegram Bridge: Invalid Bot Token. Please verify TELEGRAM_BOT_TOKEN in .env.")
                        await asyncio.sleep(60)
                    else:
                        await asyncio.sleep(5)

                except asyncio.CancelledError:
                    break
                except Exception as e:
                    await asyncio.sleep(4)

    def stop(self):
        self.is_running = False

telegram_bridge = TelegramCompanionBridge()

