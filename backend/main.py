import os
import time
import secrets
from typing import Optional, Dict, Any

import httpx
from fastapi import FastAPI, HTTPException, Response, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from pathlib import Path

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables from backend/.env and then root .env if present, without overriding existing env
BACKEND_ENV_PATH = Path(__file__).parent / ".env"
load_dotenv(BACKEND_ENV_PATH, override=False)

# Configuration from environment
IDP_TOKEN_URL = os.getenv("IDP_TOKEN_URL", "")
IDP_CLIENT_ID = os.getenv("IDP_CLIENT_ID", "")
IDP_CLIENT_SECRET = os.getenv("IDP_CLIENT_SECRET", "")
IDP_REDIRECT_URI = os.getenv("IDP_REDIRECT_URI", "http://localhost:8080/auth/callback")

FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:8080")
SESSION_COOKIE_NAME = os.getenv("SESSION_COOKIE_NAME", "session_token")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
SNOWFLAKE_URL = os.getenv("SNOWFLAKE_URL", "")

if not IDP_TOKEN_URL or not IDP_CLIENT_ID or not IDP_CLIENT_SECRET:
	print("[backend] Warning: Missing one or more required IDP_* environment variables.")

app = FastAPI()

# In-memory session store: session_token -> token bundle
SESSION_STORE: Dict[str, Dict[str, Any]] = {}

app.add_middleware(
	CORSMiddleware,
	allow_origins=[FRONTEND_ORIGIN],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)


class ExchangeRequest(BaseModel):
	code: str
	state: Optional[str] = None


class SessionStatus(BaseModel):
	authenticated: bool
	session_token: Optional[str] = None
	expires_at: Optional[int] = None


def get_session_token_from_request(request: Request) -> Optional[str]:
	# Prefer explicit header, fall back to cookie
	session_token = request.headers.get("X-Session-Token")
	if session_token:
		return session_token
	return request.cookies.get(SESSION_COOKIE_NAME)


@app.get("/healthz")
async def healthz():
	return {"status": "ok"}


@app.post("/auth/exchange", response_model=SessionStatus)
async def exchange_code(body: ExchangeRequest, response: Response):
	if not body.code:
		raise HTTPException(status_code=400, detail="Missing code")
	if not IDP_TOKEN_URL:
		raise HTTPException(status_code=500, detail="Server not configured with IDP_TOKEN_URL")

	form = {
		"grant_type": "authorization_code",
		"code": body.code,
		"redirect_uri": IDP_REDIRECT_URI,
		"client_id": IDP_CLIENT_ID,
		"client_secret": IDP_CLIENT_SECRET,
	}

	async with httpx.AsyncClient(timeout=15.0) as client:
		try:
			res = await client.post(IDP_TOKEN_URL, data=form, headers={"Content-Type": "application/x-www-form-urlencoded"})
			res.raise_for_status()
		except httpx.HTTPStatusError as exc:
			raise HTTPException(status_code=exc.response.status_code, detail=f"Token exchange failed: {exc.response.text}")
		except Exception as exc:
			raise HTTPException(status_code=500, detail=f"Token exchange error: {exc}")

	data = res.json()
	access_token = data.get("access_token")
	refresh_token = data.get("refresh_token")
	expires_in = data.get("expires_in")
	id_token = data.get("id_token")
	if not access_token:
		raise HTTPException(status_code=502, detail="Identity provider did not return access_token")

	expires_at = int(time.time()) + int(expires_in or 3600)

	# Create session
	session_token = secrets.token_urlsafe(32)
	SESSION_STORE[session_token] = {
		"created_at": int(time.time()),
		"expires_at": expires_at,
		"access_token": access_token,
		"refresh_token": refresh_token,
		"id_token": id_token,
	}

	# Set HttpOnly cookie for convenience; frontend may also use X-Session-Token header
	response.set_cookie(
		key=SESSION_COOKIE_NAME,
		value=session_token,
		# http_only=True,
		secure=COOKIE_SECURE,
		samesite="lax",
		path="/",
	)

	return SessionStatus(authenticated=True, session_token=session_token, expires_at=expires_at)


@app.get("/auth/session", response_model=SessionStatus)
async def session_status(request: Request):
	session_token = get_session_token_from_request(request)
	if not session_token:
		return SessionStatus(authenticated=False)
	bundle = SESSION_STORE.get(session_token)
	if not bundle:
		return SessionStatus(authenticated=False)
	return SessionStatus(authenticated=True, session_token=session_token, expires_at=bundle.get("expires_at"))


@app.post("/auth/logout")
async def logout(request: Request, response: Response):
	session_token = get_session_token_from_request(request)
	if session_token and session_token in SESSION_STORE:
		SESSION_STORE.pop(session_token, None)
	response.delete_cookie(SESSION_COOKIE_NAME, path="/")
	return {"ok": True}


@app.get("/api")
async def protected_api(request: Request):
	session_token = get_session_token_from_request(request)
	if not session_token:
		return SessionStatus(authenticated=False)
	bundle = SESSION_STORE.get(session_token)
	headers = {
		"Content-Type": "application/json",
		"Authorization": f"Bearer {bundle['access_token']}",
	}

	# TODO: This is where you can specify the Snowflake API endpoint route and payload.
	#       This example shows using the SQL API to get the current user, role, database, schema, and warehouse.
	route = "/api/v2/statements"
	payload = {
		"statement": "SELECT current_user(), current_role(), current_database(), current_schema(), current_warehouse()",
	}

	async with httpx.AsyncClient(timeout=15.0) as client:
		res = await client.post(SNOWFLAKE_URL.rstrip('/') + route, json=payload, headers=headers)
		res.raise_for_status()

	return {"response": res.json()} 
