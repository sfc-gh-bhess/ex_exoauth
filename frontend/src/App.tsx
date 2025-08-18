import { useEffect, useState } from 'react'
import { buildAuthorizeUrl, randomState } from './auth'
import { getSession, callProtectedApi, logout as apiLogout } from './api'

interface Session {
	authenticated: boolean
	session_token?: string
	expires_at?: number
}

export default function App() {
	const [session, setSession] = useState<Session>({ authenticated: false })
	const [apiResult, setApiResult] = useState<string | null>(null)
	const [loading, setLoading] = useState<boolean>(true)

	useEffect(() => {
		const load = async () => {
			try {
				const s = await getSession()
				setSession(s)
			} finally {
				setLoading(false)
			}
		}
		load()
	}, [])

	const onLogin = () => {
		const state = randomState()
		localStorage.setItem('oauth_state', state)
		window.location.href = buildAuthorizeUrl({ state })
	}

	const onCallApi = async () => {
		setApiResult(null)
		try {
			const res = await callProtectedApi(session.session_token)
			setApiResult(JSON.stringify(res))
		} catch (e: any) {
			setApiResult(`Error: ${e?.message ?? e}`)
		}
	}

	const onLogout = async () => {
		await apiLogout()
		setSession({ authenticated: false })
	}

	if (loading) return <div style={{ padding: 24 }}>Loading...</div>

	if (!session.authenticated) {
		return (
			<div style={{ padding: 24 }}>
				<h2>Welcome</h2>
				<p>You are not logged in.</p>
				<button onClick={onLogin}>Login with Identity Provider</button>
			</div>
		)
	}

	return (
		// TODO: This is where you will build your logged-in experience.
		<div style={{ padding: 24 }}>
			<h2>Dashboard</h2>
			<p>Session active. Expires at: {session.expires_at}</p>
			<div style={{ display: 'flex', gap: 8 }}>
				<button onClick={onCallApi}>Call API</button>
				<button onClick={onLogout}>Logout</button>
			</div>
			{apiResult && (
				<pre style={{ marginTop: 16, background: '#f6f8fa', padding: 12 }}>{apiResult}</pre>
			)}
		</div>
	)
} 