"""One-off CLI to create/update a dashboard login. Run from orchestrator/: `python scripts/create_user.py`"""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from auth import hash_password
from db import get_connection, init_db

init_db()
username = input("Username: ").strip()
password = getpass.getpass("Password: ")

conn = get_connection()
conn.execute(
    "INSERT INTO users (username, password_hash) VALUES (?, ?) "
    "ON CONFLICT(username) DO UPDATE SET password_hash = excluded.password_hash",
    (username, hash_password(password)),
)
conn.commit()
conn.close()
print(f"User '{username}' saved.")
