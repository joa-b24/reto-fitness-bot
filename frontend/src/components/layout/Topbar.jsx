import { useState } from 'react'
import { mutate } from 'swr'
import { Avatar } from '../ui/Avatar'
import { Icon } from '../ui/Icon'
import { USERS } from '../../lib/constants'
import styles from './Topbar.module.css'

const TITLES = {
  inicio:    { title: 'Inicio',    sub: 'Dashboard general' },
  registro:  { title: 'Registro',  sub: 'Diario de hábitos' },
  vision:    { title: 'Visión',    sub: 'Vision board' },
  plan:      { title: 'Plan',      sub: 'Entrenamiento & nutrición' },
  insights:  { title: 'Insights',  sub: 'Análisis & reportes' },
  mas:       { title: 'Más',       sub: 'Retos, logros y metas' },
}

export function Topbar({ screen, user, onUser, onLogout, lab }) {
  const { title, sub } = lab && screen==='insights' ? {title:'Perfil',sub:'Salud y progreso'} : TITLES[screen] || { title: screen, sub: '' }
  const currentUser = USERS.find((u) => u.id === user)
  const [flushing, setFlushing] = useState(false)

  async function flushCache() {
    setFlushing(true)
    try {
      await fetch('/api/clear-cache')
      await mutate(() => true, undefined, { revalidate: true })
    } finally {
      setFlushing(false)
    }
  }

  return (
    <header className={styles.bar}>
      <div className={styles.heading}>
        <div className={styles.left}>
          <h1 className={styles.title}>{title}</h1>
          {sub && <p className={styles.sub}>{sub}</p>}
        </div>
      </div>

      <div className={styles.right}>
        {!onLogout &&
        <button
          type="button"
          className={styles.flushBtn}
          onClick={flushCache}
          disabled={flushing}
          title="Forzar recarga de datos desde Google Sheets"
        >
          <Icon
            name="refresh-cw"
            size={13}
            color={flushing ? 'var(--text-3)' : 'var(--text-2)'}
            className={flushing ? styles.spinning : ''}
          />
          {flushing ? 'Recargando…' : 'Sync'}
        </button>}

        <div className={styles.userToggle}>
          {USERS.filter(u=>onUser || user===u.id).map((u) => (
            <button
              key={u.id}
              type="button"
              className={`${styles.userBtn} ${user === u.id ? styles.active : ''}`}
              aria-label={'Cambiar a '+u.label} disabled={!onUser || user===u.id} aria-current={user===u.id ? "true" : undefined} onClick={() => onUser?.(u.id)}
            >
              <Avatar
                initials={u.initials}
                size={22}
                accent={user === u.id ? 'var(--accent)' : undefined}
              />
              {u.label}
            </button>
          ))}
        </div>
        {onLogout && <button className={styles.flushBtn} type="button" onClick={onLogout}
          aria-label={'Salir de '+currentUser?.label}>Salir</button>}
      </div>
    </header>
  )
}
