import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App'
import { PasswordLink } from './PasswordLink'
import './devAuth.css'
import { Diary, Competition, Planner, Agenda } from './features/lab/Laboratory'
import {Profile} from './features/profile/Profile'
import { previewExamples } from './features/lab/examples'
import { drafts } from './features/lab/drafts'
import { Goals } from './features/goals/Goals'

import { USERS } from './lib/constants'

const production = import.meta.env.MODE === 'fitquest'
function hydrate(identity) {
  if (production && identity) USERS.splice(0, USERS.length, ...identity.users)
}

const local = !production && document.documentElement.dataset.lab === 'local'
const extended = production || local || document.documentElement.dataset.lab === 'supabase'
const screens = extended ? { insights: Profile, registro: Diary, competition: Competition, plan: Planner, goals: Goals, agenda: Agenda, previewExamples } : undefined

// Solo se conserva la pestaña durante la recarga que separa las cachés.
const previousScreen = sessionStorage.getItem('fq.switchScreen')
sessionStorage.removeItem('fq.switchScreen')
const initialScreen = ['inicio','registro','vision','plan','insights','mas'].includes(previousScreen) ? previousScreen : null
const channel = new BroadcastChannel(production ? 'fitquest' : 'fitquest-dev')
const base = '/api/auth/'
const messages = {
  400: production ? 'Revisa tu usuario y contraseña.' : 'Usa admin, demo1, demo2 o demo3.',
  401: 'Revisa la cuenta y la contraseña.',
  429: 'Demasiados intentos. Espera antes de volver a probar.',
}

function expire(){
  drafts.clear()
  location.replace('/')
}

export default function Gate() {
  const [account, setAccount] = useState(null)
  const [checkingSession, setCheckingSession] = useState(true)
  const [canSwitch, setCanSwitch] = useState(false)
  const [target, setTarget] = useState(null)
  const dialog = useRef(null)
  useEffect(() => {
    if (target) dialog.current?.showModal()
  }, [target])
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')
  const [deadline,setDeadline]=useState(null)
  const [remaining,setRemaining]=useState(null)
  const [offline,setOffline]=useState(false)

  function updateDeadline(res) {
    const seconds=Number(res.headers.get('X-FitQuest-Expires-In'))
    if (seconds>0) setDeadline(Date.now()+seconds*1000)
    setOffline(false)
  }

  useEffect(()=>{
    if (!account || !deadline) return
    function tick(){
      const seconds=Math.ceil((deadline-Date.now())/1000)
      if (seconds<=0) return expire()
      setRemaining(seconds<=300?Math.ceil(seconds/60):null)
    }
    const timer=setInterval(tick,1000)
    document.addEventListener('visibilitychange',tick)
    return ()=>{
      clearInterval(timer)
      document.removeEventListener('visibilitychange',tick)
    }
  },[account,deadline])

  useEffect(() => {
    const controller = new AbortController()
    let pending=false
    async function check() {
      if (pending) return
      pending=true
      try {
        const res = await fetch(base + 'session', { signal: controller.signal })
        if (account && (res.status===403 || res.status===401)) return expire()
        if (!res.ok && res.status !== 401) throw Error()
        const identity = res.ok ? await res.json() : null
        hydrate(identity)
        if (identity) updateDeadline(res)
        const current = identity?.account ?? null
        setCanSwitch(!!identity?.canSwitch)
        if (account && current !== account) return location.reload()
        setAccount(current)
      } catch {
        if (controller.signal.aborted) return
        if (account) return setOffline(true)
        setError('No se pudo comprobar la sesión. Revisa la conexión.')
      } finally {
        pending=false
        if (!controller.signal.aborted) {
          setCheckingSession(false)
          setBusy(false)
        }
      }
    }
    if (!account) check()
    const timer = account && setInterval(check, 60000)
    channel.onmessage = () => location.reload()
    const wake = () => { if (document.visibilityState === 'visible' && account) check() }
    document.addEventListener('visibilitychange', wake)
    return () => {
      controller.abort()
      clearInterval(timer)
      document.removeEventListener('visibilitychange', wake)
      channel.onmessage = null
    }
  }, [account])

  async function login(event) {
    event.preventDefault()
    const form = event.currentTarget
    const data = Object.fromEntries(new FormData(form))
    form.elements.password.value = ''
    setBusy(true)
    setError('')
    try {
      const res = await fetch(base + 'login', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...data, account: data.account.trim().toLowerCase().split('@')[0] }),
      })
      if (!res.ok) return setError(messages[res.status] || 'Acceso no disponible. Revisa el servidor.')
      const identity = await res.json()
      updateDeadline(res)
      setCanSwitch(!!identity.canSwitch)
      hydrate(identity)
      setAccount(identity.account)
      channel.postMessage('change')
    } catch {
      setError('No se pudo conectar con el servidor.')
    } finally {
      setBusy(false)
    }
  }

  async function switchTo(name, screen, password) {
    if (busy || name===account) return
    if (!target && drafts.size && !confirm('¿Descartar los cambios sin guardar y cambiar de cuenta?')) return
    setBusy(true)
    setError('')
    try {
      const res = await fetch(base+'switch', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({from:account,account:name,password}),
      })
      if (res.status===428) return setTarget({name,screen})
      if (res.status===409 || (res.status===401 && !password)) return location.reload()
      if (!res.ok) {
        setTarget({name,screen})
        return setError(messages[res.status] || 'No se pudo abrir la cuenta. Comprueba que esté activa.')
      }
      drafts.clear()
      sessionStorage.setItem('fq.switchScreen',screen)
      channel.postMessage('change')
      location.reload()
    } catch {
      location.reload()
    } finally {
      setBusy(false)
    }
  }

  async function logout() {
    if (drafts.size && !confirm('Hay cambios sin guardar. ¿Salir y descartarlos?')) return
    try {
      const res = await fetch(base + 'logout', { method: 'POST' })
      if (!res.ok) throw Error()
      if (!(await res.json()).remote) alert('Sesión local cerrada. Supabase no confirmó el cierre remoto.')
      drafts.clear()
      channel.postMessage('change')
      location.replace('/')
    } catch {
      alert('No se confirmó el cierre. Vuelve a intentarlo.')
    }
  }

  if (checkingSession) return <main className="dev-login" aria-busy="true">
    <strong role="status" aria-label="Comprobando sesión">FitQuest <span>2.0</span></strong>
  </main>
  if (account) return <>
    <App account={account} onLogout={logout} screens={screens} initialScreen={initialScreen}
      onSwitch={canSwitch ? switchTo : undefined}/>
    {(offline || remaining) && <aside role="status" className="dev-expiry">
      {offline && 'Sin conexión. Conservamos esta vista y volveremos a comprobar la sesión. '}
      {remaining && 'La sesión termina en '+remaining+' min. Guarda los cambios antes de volver a entrar.'}
    </aside>}
    {target && <dialog className="dev-switch" ref={dialog} aria-labelledby="switch-title"
      onCancel={e=>{if (busy) e.preventDefault(); else setTarget(null)}}>
      <div className="dev-login">
        <form onSubmit={event=>{
          event.preventDefault()
          const input = event.currentTarget.elements.password
          switchTo(target.name,target.screen,input.value)
          input.value=''
        }}>
          <strong id="switch-title">Abrir {target.name.toUpperCase()}</strong>
          <p>Verifica esta cuenta una vez. Podrás alternar entre las cuentas abiertas hasta que caduque la sesión o pulses Salir.</p>
          <label>{local ? 'Código local' : 'Contraseña'} de {target.name}
            <input type="password" name="password" autoComplete="off" required autoFocus/>
          </label>
          {error && <p role="alert">{error}</p>}
          <button disabled={busy}>{busy ? 'Verificando…' : 'Cambiar de cuenta'}</button>
          <button disabled={busy} type="button" onClick={()=>setTarget(null)}>Cancelar</button>
        </form>
      </div>
    </dialog>}
  </>
  return (
    <main className="dev-login">
      <form onSubmit={login}>
        <strong>FitQuest <span>2.0</span></strong>
        <h1>Inicia sesión</h1>
        <p>{production ? 'Accede con tu cuenta de FitQuest.' : local ? 'Usa el código temporal de la terminal. Sin conexión a Supabase.' : 'Entorno de desarrollo · Solo cuentas ficticias'}</p>
        <label>{production ? 'Usuario' : 'Cuenta de prueba'}
          <input required name="account" autoComplete="username" placeholder={production ? undefined : 'demo1'}
            pattern={production ? '[a-zA-Z0-9_]+' : '(admin|demo[123])(@fitquest[.]example)?'} />
        </label>
        <label>{local ? 'Código local' : 'Contraseña'}
          <input required type="password" name="password" autoComplete={local ? 'off' : 'current-password'} />
        </label>
        {error && <p role="alert">{error}</p>}
        <button disabled={busy}>{busy ? 'Verificando…' : 'Entrar'}</button>
        {production && <details>
          <summary>¿Olvidaste tu contraseña?</summary>
          <p>Pide un enlace privado a la administradora de FitQuest. Ábrelo para elegir una contraseña nueva. No compartas el enlace ni tu contraseña.</p>
        </details>}
      </form>
    </main>
  )
}

window.addEventListener('fitquest:expired', expire)
function readPasswordLink() {
  if (!location.hash.startsWith('#fq=')) return null
  const params = new URLSearchParams(location.hash.slice(1))
  history.replaceState(null, '', '/')
  const type = params.get('fq')
  const proof = params.get('token_hash') || ''
  if (!['recovery', 'invite'].includes(type) || !/^[a-zA-Z0-9_-]{32,256}$/.test(proof)) {
    return {invalid:true}
  }
  return {type, token_hash:proof}
}

const link = production && readPasswordLink()
createRoot(document.getElementById('root')).render(link ? <PasswordLink link={link}/> : <Gate />)
