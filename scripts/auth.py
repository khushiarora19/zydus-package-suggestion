import os
import time
from pathlib import Path

import httpx


ENV_FILE = Path(__file__).parent.parent / ".env"
TOKEN_URL = os.environ["BASE_URL"].rstrip("/") + "/oauth/token"
SCOPES = "master.package.read master.service.read master.tariff.read"


token = None
expires_at = 0


def get_token():
    global token, expires_at
    if time.time() > expires_at - 60:
        token, lifetime = request_token()
        expires_at = time.time() + lifetime
        save_token(token)
    return token


def request_token():
    response = httpx.post(TOKEN_URL, data={
        "grant_type": "client_credentials",
        "scope": SCOPES,
        "client_id": os.environ["CLIENT_ID"],
        "client_secret": os.environ["CLIENT_SECRET"],
    })
    response.raise_for_status()
    body = response.json()
    return body["access_token"], body["expires_in"]


def save_token(new_token):
    lines = ENV_FILE.read_text().splitlines()
    lines = [line for line in lines if not line.startswith("ACCESS_TOKEN=")]
    lines.append(f"ACCESS_TOKEN={new_token}")
    ENV_FILE.write_text("\n".join(lines) + "\n")

