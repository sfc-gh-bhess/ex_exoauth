export function buildAuthorizeUrl(params: { state: string }) {
	const authUrl = import.meta.env.VITE_IDP_AUTH_URL
	const clientId = import.meta.env.VITE_CLIENT_ID
	const redirectUri = import.meta.env.VITE_REDIRECT_URI
	const scope = import.meta.env.VITE_SCOPE

	const url = new URL(authUrl)
	url.searchParams.set('response_type', 'code')
	url.searchParams.set('client_id', clientId)
	url.searchParams.set('redirect_uri', redirectUri)
	url.searchParams.set('scope', scope)
	url.searchParams.set('state', params.state)
	return url.toString()
}

export function randomState(length = 24) { 
	const randomBytes = new Uint8Array(length);
	crypto.getRandomValues(randomBytes);
	return Array.from(randomBytes).map(b => b.toString(16).padStart(2, '0')).join('');
  }