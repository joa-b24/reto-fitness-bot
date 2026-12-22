import { useState, lazy, Suspense } from 'react'
import useSWR from 'swr'
import { fetcher } from './lib/api'
import { Icon } from './components/ui/Icon'
import { Sidebar }   from './components/layout/Sidebar'
import { Topbar }    from './components/layout/Topbar'
import { MobileNav } from './components/layout/MobileNav'
import { Inicio }    from './screens/Inicio'
import { Registro }  from './screens/Registro'
import { Vision }    from './screens/Vision'
import { Plan }      from './screens/Plan'
const Insights = lazy(() => import('./screens/Insights').then(m => ({ default: m.Insights })))
import { Mas }       from './screens/Mas'
import { USERS }     from './lib/constants'
import './styles/globals.css'

const SCREENS = { inicio: Inicio, registro: Registro, vision: Vision, plan: Plan, insights: Insights, mas: Mas }

function StorageNotice({user}) {
  const {data} = useSWR('/api/storage-status?user='+user, fetcher, {refreshInterval: 300000})
  return data?.warning ? <p role="alert" className="storage-notice">
    Queda un 10 % o menos del espacio para archivos. Revisa el uso de Storage en Supabase.
  </p> : null
}

export default function App({ account, onLogout, onSwitch, screens, initialScreen } = {}) {
  const [screen, setScreen] = useState(initialScreen || 'inicio')
  const [user,   setUser]   = useState(account || USERS[0].id)
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem('fitquest.sidebar')==='hidden')
  function toggleSidebar() {
    localStorage.setItem('fitquest.sidebar', collapsed ? 'visible' : 'hidden')
    setCollapsed(!collapsed)
  }
  const [recordDay,setRecordDay] = useState(null)
  const [profileView,setProfileView] = useState(null)
  const [masTab, setMasTab] = useState('retos')

  function switchUser(id) {
    document.documentElement.classList.add('no-transitions')
    setUser(id)
    requestAnimationFrame(() =>
      requestAnimationFrame(() =>
        document.documentElement.classList.remove('no-transitions')
      )
    )
  }

  function navigate(s, tab) {
    setRecordDay(s==='registro' && typeof tab==='string' ? tab : null)
    setProfileView(s==='insights' && tab?.key ? tab : null)
    setScreen(s)
    if (s === 'mas') setMasTab(tab || 'retos')
  }

  const chooseUser = account ? onSwitch && (id => onSwitch(id,screen)) : switchUser
  const Screen = screens?.[screen] || SCREENS[screen] || Inicio

  return (
    <div className="app-shell" data-collapsed={collapsed}>
      <Sidebar lab={!!screens} screen={screen} onScreen={navigate} user={user} onUser={chooseUser} />

      <button type="button" className="sidebar-toggle" aria-controls="main-sidebar" aria-expanded={!collapsed}
        aria-label={collapsed?'Mostrar barra lateral':'Ocultar barra lateral'}
        title={collapsed?'Mostrar barra lateral':'Ocultar barra lateral'} onClick={toggleSidebar}>
        <Icon name={collapsed?'panel-open':'panel-close'} size={16}/>
      </button>
      <main className="main-content">
        <Topbar lab={!!screens} onLogout={onLogout} screen={screen} user={user} onUser={chooseUser} />
        <div key={screen} className={screens ? "main-body lab-route" : "main-body"}>
          {import.meta.env.MODE === 'fitquest' && account && <StorageNotice user={user}/>}
          <Suspense fallback={<div className="route-placeholder" role="status" aria-label="Cargando"/>}>
            {screen === 'mas'
              ? <Mas key={masTab} user={user} onScreen={navigate} defaultTab={masTab} Goals={screens?.goals} previewExamples={screens?.previewExamples} />
              : <Screen profileView={profileView} initialDay={recordDay} lab={!!screens} user={user} onScreen={navigate} competition={screens?.competition} agenda={screens?.agenda} />
            }
          </Suspense>
        </div>
      </main>

      <MobileNav lab={!!screens} screen={screen} onScreen={navigate} />
    </div>
  )
}
