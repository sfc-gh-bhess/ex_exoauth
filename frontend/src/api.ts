type SessionStatus = {
	authenticated: boolean
	session_token?: string
	expires_at?: number
}

const BASE_URL = import.meta.env.VITE_BACKEND_URL

async function http<T>(path: string, opts?: RequestInit, sessionToken?: string): Promise<T> {
	const r = await fetch(`${BASE_URL}${path}`, {
		credentials: 'include',
		headers: {
			'Content-Type': 'application/json',
			...(sessionToken ? { 'X-Session-Token': sessionToken } : {}),
			...(opts?.headers || {}),
		},
		...opts,
	})
	if (!r.ok) {
		const text = await r.text()
		throw new Error(text || `HTTP ${r.status}`)
	}
	return r.json() as Promise<T>
}

export async function exchangeCode(code: string, state?: string): Promise<SessionStatus> {
	return http<SessionStatus>('/auth/exchange', { method: 'POST', body: JSON.stringify({ code, state }) })
}

export async function getSession(): Promise<SessionStatus> {
	return http<SessionStatus>('/auth/session', { method: 'GET' })
}

// TODO: This is where you will build your protected API calls.
export async function callProtectedApi(sessionToken?: string): Promise<unknown> {
	return http<unknown>('/api', { method: 'GET' }, sessionToken)
}

export async function logout(): Promise<{ ok: boolean }> {
	return http<{ ok: boolean }>('/auth/logout', { method: 'POST' })
} 