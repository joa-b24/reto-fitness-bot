import { useState } from 'react'

export function PasswordLink({link}) {
  const [phase, setPhase] = useState(link.invalid ? 'invalid' : 'ready')
  const [error, setError] = useState('')
  const busy = phase === 'saving'
  const invite = link.type === 'invite'
  const messages = {
    done: 'Contraseña guardada. Ya puedes entrar con tu usuario y tu nueva contraseña.',
    partial: 'Contraseña guardada. No se pudo confirmar el cierre de todas las sesiones. Avisa a la administradora.',
    invalid: 'Este enlace no es válido, ya se usó o ha caducado. Pide uno nuevo a la administradora.',
    rejected: 'No se aceptó la contraseña. Pide un enlace nuevo y elige otra contraseña.',
    unknown: 'No se pudo confirmar el cambio. Prueba a iniciar sesión y, si lo necesitas, pide otro enlace.',
  }

  async function save(event) {
    event.preventDefault()
    if (busy) return
    const form = event.currentTarget
    const password = form.elements.password.value
    if (!password.trim() || [...password].length < 12 || new TextEncoder().encode(password).length > 72) {
      return setError('Usa al menos 12 caracteres y un máximo de 72 bytes. Los acentos y emojis pueden ocupar más de un byte.')
    }
    if (password !== form.elements.confirmation.value) return setError('Las contraseñas no coinciden.')
    setError('')
    setPhase('saving')
    form.reset()
    try {
      const result = await fetch('/api/auth/password', {
        method:'POST', credentials:'omit', redirect:'error',
        headers:{'Content-Type':'application/json'}, body:JSON.stringify({...link,password}),
      })
      if (result.ok) setPhase((await result.json()).remote ? 'done' : 'partial')
      else if (result.status === 422) setPhase('rejected')
      else setPhase([400,401,403].includes(result.status) ? 'invalid' : 'unknown')
    } catch {
      setPhase('unknown')
    } finally {
      delete link.token_hash
    }
  }

  return <main className="dev-login">
    <form onSubmit={save}>
      <strong>FitQuest <span>2.0</span></strong>
      <h1>{invite ? 'Crea tu contraseña' : 'Recupera tu cuenta'}</h1>
      {messages[phase] ? <p role="status">{messages[phase]}</p> : <>
        <p>Usa al menos 12 caracteres. Elige una contraseña que no utilices en otros sitios.</p>
        <label>Nueva contraseña<input type="password" name="password" autoComplete="new-password" required disabled={busy}/></label>
        <label>Repite la contraseña<input type="password" name="confirmation" autoComplete="new-password" required disabled={busy}/></label>
        {error && <p role="alert">{error}</p>}
        <button type="submit" disabled={busy}>{busy ? 'Guardando…' : 'Guardar contraseña'}</button>
      </>}
      <a href="/">Volver al inicio de sesión</a>
    </form>
  </main>
}
