const BASE = ''  // same origin; Vite proxy handles /api in dev

async function request(path, opts = {}) {
  const headers = { 'Content-Type': 'application/json', ...opts.headers }
  if (document.documentElement.dataset.lab && path.includes('?')) {
    // La clave SWR sigue aislada por cuenta aunque la URL pública no la contenga.
    const url = new URL(path, location.origin)
    const account = url.searchParams.get('user')
    if (account) headers['X-FitQuest-Account'] = account
    url.searchParams.delete('user')
    path = url.pathname + url.search
  }
  const res = await fetch(BASE + path, {
    ...opts, headers,
  })
  if (res.status === 401) window.dispatchEvent(new Event('fitquest:expired'))
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.json()
}

export const api = {
  get:  (path)        => request(path),
  post: (path, body)  => request(path, { method: 'POST', body: JSON.stringify(body) }),
}

// Named fetchers used by SWR
export const fetcher = (url) => api.get(url)
