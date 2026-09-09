# Password Generator Feature
import hashlib
import secrets
import string
from typing import Dict
from services.super_features.base import get_db

class PasswordGenerator:
    def generate(self, length: int = 16) -> Dict:
        chars = string.ascii_letters + string.digits + "!@#$%^&*"
        password = ''.join(secrets.choice(chars) for _ in range(length))
        return {"success": True, "password": password, "length": length}

    def get_vault(self) -> list:
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT id, site, username, notes, created_at FROM passwords ORDER BY id DESC")
            rows = c.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception:
            return []

    def save_to_vault(self, site: str, username: str, password: str, notes: str = "") -> Dict:
        try:
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            conn = get_db()
            c = conn.cursor()
            c.execute("INSERT INTO passwords (site, username, password_hash, notes) VALUES (?, ?, ?, ?)",
                      (site, username, password_hash, notes))
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}
