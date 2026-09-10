"""
Email Processor — Auto-processing for Gmail/IMAP

Fetches, categorizes, and manages emails with LLM-powered intelligence.
Supports Gmail API via OAuth or IMAP fallback.
"""

import os
import json
import imaplib
import email
from email.header import decode_header
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional
from dataclasses import dataclass, field, asdict

from services.config import config, DATA_DIR


@dataclass
class EmailMessage:
    id: str = ""
    sender: str = ""
    subject: str = ""
    body: str = ""
    received_at: str = ""
    labels: list[str] = field(default_factory=list)
    category: str = "uncategorized"
    is_read: bool = False
    action_taken: bool = False


class EmailProcessor:
    """Email auto-processing with Gmail API and IMAP fallback."""

    def __init__(self):
        self._cache_path = DATA_DIR / "emails.json"
        self._emails: dict[str, dict] = {}
        self._gmail_service = None
        self._imap_conn: Optional[imaplib.IMAP4_SSL] = None
        self._load_cache()
        self._init_gmail()
        self._init_imap()

    def _load_cache(self):
        try:
            if self._cache_path.exists():
                with open(self._cache_path) as f:
                    self._emails = json.load(f)
        except Exception:
            self._emails = {}

    def _save_cache(self):
        try:
            DATA_DIR.mkdir(exist_ok=True)
            with open(self._cache_path, "w") as f:
                json.dump(self._emails, f, indent=2, default=str)
        except Exception:
            pass

    def _init_gmail(self):
        """Try to initialize Gmail API via OAuth."""
        try:
            creds_file = config.api_keys.GMAIL_CREDENTIALS_FILE
            token_file = config.api_keys.GMAIL_TOKEN_FILE
            if not Path(creds_file).exists():
                return

            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from google.auth.transport.requests import Request
            from googleapiclient.discovery import build

            creds = None
            if Path(token_file).exists():
                creds = Credentials.from_authorized_user_file(token_file)

            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not Path(creds_file).exists():
                        return
                    flow = InstalledAppFlow.from_client_secrets_file(
                        creds_file, ["https://www.googleapis.com/auth/gmail.readonly"]
                    )
                    creds = flow.run_local_server(port=0)
                with open(token_file, "w") as token:
                    token.write(creds.to_json())

            self._gmail_service = build("gmail", "v1", credentials=creds)
        except Exception:
            self._gmail_service = None

    def _init_imap(self):
        """Initialize IMAP connection as fallback."""
        try:
            host = os.getenv("IMAP_HOST", "imap.gmail.com")
            user = os.getenv("IMAP_USER", "")
            password = os.getenv("IMAP_PASS", "")
            if not user or not password:
                return
            self._imap_conn = imaplib.IMAP4_SSL(host)
            self._imap_conn.login(user, password)
        except Exception:
            self._imap_conn = None

    def _decode_header_value(self, value: str) -> str:  # noqa: E501
        """Decode email header value."""
        try:
            decoded_parts = decode_header(value)
            parts = []
            for part, charset in decoded_parts:
                if isinstance(part, bytes):
                    parts.append(part.decode(charset or "utf-8", errors="replace"))
                else:
                    parts.append(part)
            return " ".join(parts)
        except Exception:
            return value or ""

    def _extract_body(self, msg) -> str:
        """Extract body from email.message.Message."""
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    try:
                        body = part.get_payload(decode=True).decode(
                            part.get_content_charset() or "utf-8", errors="replace"
                        )
                        break
                    except Exception:
                        continue
        else:
            try:
                body = msg.get_payload(decode=True).decode(
                    msg.get_content_charset() or "utf-8", errors="replace"
                )
            except Exception:
                body = ""
        return body[:5000]

    def _msg_to_dict(self, msg, uid: str) -> dict:
        """Convert email.message.Message to dict."""
        return {
            "id": uid,
            "sender": self._decode_header_value(msg.get("From", "")),
            "subject": self._decode_header_value(msg.get("Subject", "")),
            "body": self._extract_body(msg),
            "received_at": msg.get("Date", ""),
            "labels": [],
            "category": "uncategorized",
            "is_read": False,
            "action_taken": False,
        }

    async def fetch_emails(self, max_results: int = 20, label: str = "INBOX") -> list[dict]:
        """Fetch emails from Gmail API or IMAP."""
        emails = []

        # Try Gmail API first
        if self._gmail_service:
            try:
                from services.llm_gateway import llm_gateway
                results = (
                    self._gmail_service.users()
                    .messages()
                    .list(userId="me", labelIds=[label], maxResults=max_results)
                    .execute()
                )
                messages = results.get("messages", [])
                for msg_data in messages:
                    msg = (
                        self._gmail_service.users()
                        .messages()
                        .get(userId="me", id=msg_data["id"], format="full")
                        .execute()
                    )
                    headers = {h["name"]: h["value"] for h in msg.get("payload", {}).get("headers", [])}
                    body = ""
                    payload = msg.get("payload", {})
                    if payload.get("mimeType") == "text/plain":
                        body = payload.get("body", {}).get("data", "")
                        import base64
                        body = base64.urlsafe_b64decode(body).decode("utf-8", errors="replace")
                    email_dict = {
                        "id": msg_data["id"],
                        "sender": headers.get("From", ""),
                        "subject": headers.get("Subject", ""),
                        "body": body[:5000],
                        "received_at": headers.get("Date", ""),
                        "labels": msg.get("labelIds", []),
                        "category": "uncategorized",
                        "is_read": "UNREAD" not in msg.get("labelIds", []),
                        "action_taken": False,
                    }
                    self._emails[email_dict["id"]] = email_dict
                    emails.append(email_dict)
                self._save_cache()
                return emails
            except Exception:
                pass

        # Fallback to IMAP
        if self._imap_conn:
            try:
                status, data = self._imap_conn.select(label, readonly=True)
                if status != "OK":
                    return emails

                search_status, msg_ids = self._imap_conn.search(None, "ALL")
                if search_status != "OK":
                    return emails

                id_list = msg_ids[0].split()[-max_results:]
                for uid in id_list:
                    status, msg_data = self._imap_conn.fetch(uid, "(RFC822)")
                    if status != "OK":
                        continue
                    raw_email = msg_data[0][1]
                    msg = email.message_from_bytes(raw_email)
                    email_dict = self._msg_to_dict(msg, uid.decode())
                    self._emails[email_dict["id"]] = email_dict
                    emails.append(email_dict)
                self._save_cache()
            except Exception:
                pass

        return emails

    async def categorize_email(self, email_id: str) -> str:
        """Categorize email using LLM."""
        email_data = self._emails.get(email_id)
        if not email_data:
            return "unknown"

        try:
            from services.llm_gateway import llm_gateway
            prompt = (
                f"Categorize this email into ONE category: urgent, newsletter, transactional, social, spam.\n"
                f"Subject: {email_data['subject']}\n"
                f"From: {email_data['sender']}\n"
                f"Body preview: {email_data['body'][:500]}\n"
                f"Reply with ONLY the category name."
            )
            result = await llm_gateway.generate(prompt, temperature=0.1)
            if result:
                category = result.strip().lower()
                valid = {"urgent", "newsletter", "transactional", "social", "spam"}
                if category in valid:
                    self._emails[email_id]["category"] = category
                    self._save_cache()
                    return category
        except Exception:
            pass

        # Fallback: keyword-based categorization
        subject = (email_data.get("subject", "") + " " + email_data.get("body", "")).lower()
        if any(w in subject for w in ["unsubscribe", "newsletter", "weekly digest"]):
            category = "newsletter"
        elif any(w in subject for w in ["urgent", "asap", "immediately", "critical"]):
            category = "urgent"
        elif any(w in subject for w in ["receipt", "invoice", "order", "payment"]):
            category = "transactional"
        elif any(w in subject for w in ["friend", "group", "invitation"]):
            category = "social"
        elif any(w in subject for w in ["unsubscribe", "opt out", "remove"]):
            category = "spam"
        else:
            category = "uncategorized"

        self._emails[email_id]["category"] = category
        self._save_cache()
        return category

    async def process_inbox(self) -> dict:
        """Categorize all unread emails and return summary."""
        unread = [eid for eid, e in self._emails.items() if not e.get("is_read")]
        categorized = {}
        for eid in unread:
            cat = await self.categorize_email(eid)
            categorized.setdefault(cat, []).append(eid)

        return {
            "total_unread": len(unread),
            "categories": {k: len(v) for k, v in categorized.items()},
            "categorized_ids": categorized,
        }

    async def get_urgent_emails(self) -> list[dict]:
        """Filter urgent emails."""
        return [
            e for e in self._emails.values()
            if e.get("category") == "urgent" and not e.get("action_taken")
        ]

    async def archive_email(self, email_id: str) -> bool:
        """Archive an email."""
        try:
            if self._gmail_service:
                self._gmail_service.users().messages().modify(
                    userId="me",
                    id=email_id,
                    body={"removeLabelIds": ["INBOX"]},
                ).execute()
            if email_id in self._emails:
                self._emails[email_id]["action_taken"] = True
                self._save_cache()
            return True
        except Exception:
            return False

    async def mark_read(self, email_id: str) -> bool:
        """Mark email as read."""
        try:
            if self._gmail_service:
                self._gmail_service.users().messages().modify(
                    userId="me",
                    id=email_id,
                    body={"removeLabelIds": ["UNREAD"]},
                ).execute()
            if email_id in self._emails:
                self._emails[email_id]["is_read"] = True
                self._save_cache()
            return True
        except Exception:
            return False

    async def get_email_summary(self, hours: int = 24) -> dict:
        """Generate a digest of recent emails."""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent = []
        for e in self._emails.values():
            try:
                received = datetime.fromisoformat(e.get("received_at", ""))
                if received >= cutoff:
                    recent.append(e)
            except Exception:
                recent.append(e)

        categories = {}
        for e in recent:
            cat = e.get("category", "uncategorized")
            categories.setdefault(cat, []).append(e)

        return {
            "period_hours": hours,
            "total": len(recent),
            "categories": {k: len(v) for k, v in categories.items()},
            "top_senders": self._top_senders(recent),
            "urgent_count": len(categories.get("urgent", [])),
        }

    def _top_senders(self, emails: list[dict], limit: int = 5) -> list[dict]:
        """Get top senders by email count."""
        senders: dict[str, int] = {}
        for e in emails:
            s = e.get("sender", "unknown")
            senders[s] = senders.get(s, 0) + 1
        return sorted(senders.items(), key=lambda x: x[1], reverse=True)[:limit]

    async def auto_reply(self, email_id: str, tone: str = "professional") -> str:
        """Generate an auto-reply via LLM."""
        email_data = self._emails.get(email_id)
        if not email_data:
            return ""

        try:
            from services.llm_gateway import llm_gateway
            prompt = (
                f"Generate a {tone} email reply to:\n"
                f"From: {email_data['sender']}\n"
                f"Subject: {email_data['subject']}\n"
                f"Message: {email_data['body'][:1000]}\n"
                f"Write only the reply body, no subject line."
            )
            reply = await llm_gateway.generate(prompt, temperature=0.7)
            return reply or ""
        except Exception:
            return ""


# Singleton instance
email_processor = EmailProcessor()
