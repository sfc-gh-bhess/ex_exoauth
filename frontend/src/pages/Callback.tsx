import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { exchangeCode } from '../api'

export default function Callback() {
	const navigate = useNavigate()
	const [params] = useSearchParams()
	const [error, setError] = useState<string | null>(null)

	useEffect(() => {
		const code = params.get('code')
		const state = params.get('state') || undefined
		const savedState = localStorage.getItem('oauth_state') || undefined
		if (!code) {
			setError('Missing authorization code')
			return
		}
		if (savedState && state && savedState !== state) {
			setError('Invalid state')
			return
		}

		const run = async () => {
			try {
				await exchangeCode(code, state)
				navigate('/')
			} catch (e: any) {
				setError(e?.message ?? 'Exchange failed')
			}
		}
		run()
	}, [navigate, params])

	return (
		<div style={{ padding: 24 }}>
			<h2>Signing you in...</h2>
			{error && <p style={{ color: 'red' }}>Error: {error}</p>}
		</div>
	)
} 