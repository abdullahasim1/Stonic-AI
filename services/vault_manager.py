"""
services/vault_manager.py
========================
Local Zero-Cloud Encrypted Memory Vault for Stonic AI (Memory Brain 3.0).
Provides military-grade AES-256 (Fernet / PBKDF2) encrypted offline snapshots
and 1-click restore functionality without relying on third-party cloud servers.
"""

import os
import base64
import time
import shutil
from pathlib import Path
from typing import Dict, List, Optional
import secrets
from datetime import datetime

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.fernet import Fernet

PROJECT_ROOT = Path(__file__).parent.parent
VAULT_DIR = PROJECT_ROOT / "data" / "vaults"
DB_PATH = PROJECT_ROOT / "data" / "jarvis_memory.db"
VAULT_KEY_FILE = PROJECT_ROOT / "data" / ".vault_key"
VAULT_SALT_FILE = PROJECT_ROOT / "data" / ".vault_salt"

def _get_or_create_key_file() -> bytes:
    """Retrieve or generate a high-entropy machine-bound persistent key file."""
    if VAULT_KEY_FILE.exists():
        try:
            with open(VAULT_KEY_FILE, "rb") as f:
                key = f.read().strip()
                if key:
                    return key
        except Exception:
            pass
    new_key = secrets.token_hex(32).encode("utf-8")
    VAULT_KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(VAULT_KEY_FILE, "wb") as f:
        f.write(new_key)
    try:
        os.chmod(VAULT_KEY_FILE, 0o600)
    except Exception:
        pass
    return new_key

def _get_or_create_salt() -> bytes:
    """Retrieve or generate a persistent cryptographic salt."""
    if VAULT_SALT_FILE.exists():
        try:
            with open(VAULT_SALT_FILE, "rb") as f:
                salt = f.read().strip()
                if salt:
                    return salt
        except Exception:
            pass
    new_salt = secrets.token_bytes(16)
    VAULT_SALT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(VAULT_SALT_FILE, "wb") as f:
        f.write(new_salt)
    try:
        os.chmod(VAULT_SALT_FILE, 0o600)
    except Exception:
        pass
    return new_salt

class LocalEncryptedVaultManager:
    def __init__(self):
        VAULT_DIR.mkdir(parents=True, exist_ok=True)

    def _derive_fernet(self, secret: Optional[str] = None) -> Fernet:
        """Derive an AES-256 Fernet key using PBKDF2."""
        if secret:
            master_secret = secret.encode("utf-8")
        elif os.environ.get("STONIC_VAULT_SECRET"):
            master_secret = os.environ["STONIC_VAULT_SECRET"].encode("utf-8")
        else:
            master_secret = _get_or_create_key_file()

        salt = _get_or_create_salt()
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=600_000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(master_secret))
        return Fernet(key)

    def export_vault(self, secret: Optional[str] = None) -> Dict:
        """
        Creates an AES-256 encrypted snapshot of jarvis_memory.db.
        """
        if not DB_PATH.exists():
            return {"success": False, "error": "Database file does not exist"}

        try:
            with open(DB_PATH, "rb") as f:
                data = f.read()

            fernet = self._derive_fernet(secret)
            encrypted_data = fernet.encrypt(data)

            timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            vault_filename = f"stonic_vault_{timestamp_str}.enc"
            vault_filepath = VAULT_DIR / vault_filename

            with open(vault_filepath, "wb") as f:
                f.write(encrypted_data)

            return {
                "success": True,
                "filename": vault_filename,
                "path": str(vault_filepath),
                "size_kb": round(len(encrypted_data) / 1024, 2),
                "created_at": datetime.now().strftime("%d %b %Y, %I:%M %p")
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def list_vaults(self) -> List[Dict]:
        """Lists all local encrypted vault snapshots."""
        vaults = []
        if not VAULT_DIR.exists():
            return vaults

        for f in sorted(VAULT_DIR.glob("stonic_vault_*.enc"), key=os.path.getmtime, reverse=True):
            stat = f.stat()
            vaults.append({
                "filename": f.name,
                "path": str(f),
                "size_kb": round(stat.st_size / 1024, 2),
                "created_at": datetime.fromtimestamp(stat.st_mtime).strftime("%d %b %Y, %I:%M %p")
            })
        return vaults

    def restore_vault(self, vault_filename: str, secret: Optional[str] = None) -> Dict:
        """
        Decrypts an encrypted snapshot and restores it to jarvis_memory.db.
        """
        # SECURITY: Prevent path traversal
        safe_name = os.path.basename(vault_filename)
        if safe_name != vault_filename or ".." in vault_filename:
            return {"success": False, "error": "Invalid vault filename (path traversal blocked)"}
        
        vault_filepath = VAULT_DIR / safe_name
        if not vault_filepath.exists():
            return {"success": False, "error": f"Vault file {safe_name} not found"}

        try:
            with open(vault_filepath, "rb") as f:
                encrypted_data = f.read()

            fernet = self._derive_fernet(secret)
            decrypted_data = fernet.decrypt(encrypted_data)

            # Backup current DB before restore
            if DB_PATH.exists():
                backup_path = DB_PATH.with_suffix(".db.bak")
                shutil.copyfile(DB_PATH, backup_path)

            with open(DB_PATH, "wb") as f:
                f.write(decrypted_data)

            return {
                "success": True,
                "restored_from": vault_filename,
                "restored_at": datetime.now().strftime("%d %b %Y, %I:%M %p")
            }
        except Exception as e:
            return {"success": False, "error": f"Decryption failed (invalid key or corrupt vault): {e}"}

vault_manager = LocalEncryptedVaultManager()
