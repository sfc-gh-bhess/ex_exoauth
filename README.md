## ex_exoauth 

Simple React + FastAPI app demonstrating OAuth authorization-code flow with an external IdP (e.g., Okta) and a protected API that makes REST calls to Snowflake.

### Prerequisites
- Node.js 18+
- Python 3.10+

## Setup
You will need to set up an Identity Provider (like Okta) and your Snowflake account.

First, configure your Snowflake account to use External OAuth to authenticate users.
Follow the [Snowflake documentation](https://docs.snowflake.com/en/sql-reference/sql/create-security-integration-oauth-external) 
to create this `SECURITY INTEGRATION`. For example, to configure Okta, review 
[this](https://docs.snowflake.com/en/user-guide/oauth-okta) documentation page.

Next, you will need to create an application in your Identity Provider for this application. This will
allow you to authenticate users to your application using your Identity Provider. You will want to set
it up with client credentials. For example, [this](https://developer.okta.com/docs/guides/implement-grant-type/clientcreds/main/)
is the documentation for doing this in Okta. You will need to note the following information, and then input it
into the `.env` files as described below:
- Your Authorization endpoint (`VITE_IDP_AUTH_URL` below)
- Your Token endpoint (`IDP_TOKEN_URL` below)
- Your Client ID (`VITE_CLIENT_ID` and `IDP_CLIENT_ID` below)
- Your Client Secret (`IDP_CLIENT_SECRET` below)


### Environment
Create and edit these files:

- Frontend: `frontend/.env` (copy from `frontend/.env.example`)
  - `VITE_IDP_AUTH_URL=https://YOUR_OKTA_DOMAIN/oauth2/default/v1/authorize`
  - `VITE_CLIENT_ID=YOUR_CLIENT_ID`
  - `VITE_REDIRECT_URI=http://localhost:8080/auth/callback`
  - `VITE_SCOPE=session:role-any`
  - `VITE_BACKEND_URL=http://localhost:8000`

- Backend: `backend/.env` (copy from `backend/.env.example`)
  - `IDP_TOKEN_URL=https://YOUR_OKTA_DOMAIN/oauth2/default/v1/token`
  - `IDP_CLIENT_ID=YOUR_CLIENT_ID`
  - `IDP_CLIENT_SECRET=YOUR_CLIENT_SECRET`
  - `IDP_REDIRECT_URI=http://localhost:8080/auth/callback`
  - `FRONTEND_ORIGIN=http://localhost:8080`
  - `SESSION_COOKIE_NAME=session_token`
  - `COOKIE_SECURE=false`
  - `SNOWFLAKE_URL=https://YOUR_SNOWFLAKE_ACCOUNT.snowflakecomputing.com`

Note: Backend loads `backend/.env` via `python-dotenv` without overriding real environment variables.

### Install

Backend:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

Frontend:
```bash
cd frontend
npm install
```

### Run

Backend:
```bash
source .venv/bin/activate
uvicorn backend.main:app --reload --port 8000
```

Frontend (dev):
```bash
cd frontend
npm run dev
```

Open `http://localhost:8080`.

### Flow
- Click Login → redirected to the IdP authorize endpoint.
- IdP redirects to `/auth/callback` with `code`.
- Frontend sends `code` to backend `/auth/exchange`.
- Backend exchanges for tokens, stores them in-memory for the session, sets a session cookie, and returns a `session_token`.
- Clicking "Call API" calls backend `/api`. It posts an example SQL statement to Snowflake using the access token.

### Customize
Look for the `TODO` comments in `frontend/src/App.tsx`, `frontend/src/api.ts`, `backend/main.py`, and other locations
for places to customize the app.

#### Frontend
- Modify the `App()` function in `frontend/src/App.tsx` to customize the logged-in experience (and, optionally, the logged-out experience).
- Modify the `callProtectedApi()` function in `frontend/src/api.tx` to customize the API call(s) to the backend.

#### Backend
- Modify `backend/main.py` in `/api` to call different Snowflake REST APIs or run other statements.
- Use `session['access_token']` for the `Authorization: Bearer ...` header when calling Snowflake.

### Notes
- Tokens are stored in-memory for demo purposes only.
- Set `COOKIE_SECURE=true` in production and serve over HTTPS. 
