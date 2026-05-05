"""
Authentication Service — Handles user registration, login, and simple JSON storage.
"""
import os
import json
import hashlib
import secrets
from typing import Optional, Dict
from pydantic import BaseModel

USERS_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "data", "users.json")

class UserRegisterRequest(BaseModel):
    username: str
    password: str

class UserLoginRequest(BaseModel):
    username: str
    password: str

class AuthService:
    def __init__(self):
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        os.makedirs(os.path.dirname(USERS_FILE), exist_ok=True)
        if not os.path.exists(USERS_FILE):
            with open(USERS_FILE, "w") as f:
                json.dump({}, f)

    def _load_users(self) -> dict:
        try:
            with open(USERS_FILE, "r") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return {}

    def _save_users(self, users: dict):
        with open(USERS_FILE, "w") as f:
            json.dump(users, f, indent=4)

    def _hash_password(self, password: str, salt: bytes = None) -> tuple[str, str]:
        """Returns (hashed_password_hex, salt_hex)"""
        if salt is None:
            salt = secrets.token_bytes(16)
        
        # pbkdf2_hmac is built into hashlib, requires no external dependencies
        key = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt,
            100000 # iterations
        )
        return key.hex(), salt.hex()

    def register(self, request: UserRegisterRequest) -> bool:
        users = self._load_users()
        username = request.username.strip().lower()
        
        if username in users:
            return False # User already exists

        hashed_pwd, salt = self._hash_password(request.password)
        
        users[username] = {
            "password_hash": hashed_pwd,
            "salt": salt
        }
        
        self._save_users(users)
        return True

    def login(self, request: UserLoginRequest) -> Optional[Dict]:
        users = self._load_users()
        username = request.username.strip().lower()

        if username not in users:
            return None

        user_data = users[username]
        salt = bytes.fromhex(user_data["salt"])
        hashed_pwd, _ = self._hash_password(request.password, salt)

        if hashed_pwd == user_data["password_hash"]:
            return {"username": username} # Return user info on success
        
        return None

auth_service = AuthService()
