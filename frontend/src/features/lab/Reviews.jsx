import {useState} from 'react'
import {Icon} from '../../components/ui/Icon'
import styles from './Reviews.module.css'

const day=value=>new Date(value+'T12:00:00').toLocaleDateString('es-MX',{day:'numeric',month:'short'})
function title(entry){
  return entry.kind==='week'?day(entry.start)+' – '+day(entry.end)+' · '+entry.end.slice(0,4):
    entry.kind==='period'?entry.label+' · '+entry.start.slice(0,4):entry.label
}

export function Reviews({reviews,period,compact=false}) {
  const [limit,setLimit]=useState(6)
  if (!reviews?.length) return null
  const rows=period?reviews.filter(r=>r.kind===(period.annual?'season':'period') &&
    r.start===period.start && r.end===period.end):reviews
  if (!rows.length) return null
  const latest=rows[0]
  if (compact) return <aside className={styles.notice} role="status">
    <Icon name="trophy" size={16}/>
    <div><strong>Cambio de ganadora · {title(latest)}</strong>
      <p>{latest.previous} → {latest.current}</p>
      <small>Se mantienen los premios y castigos. Historial en Perfil → Puntos.</small>
    </div>
  </aside>
  return <section className={styles.history} aria-label="Cambios de ganadora">
    <strong>Cambios de ganadora</strong>
    <p>Las correcciones actualizan la clasificación y conservan las asignaciones originales.</p>
    {rows.slice(0,limit).map(r=><div key={r.id}>
      <span>{title(r)}<small>Corregido el {new Date(r.changed).toLocaleDateString('es-MX')}</small></span>
      <span>{r.previous} → <strong>{r.current}</strong></span>
    </div>)}
    {rows.length>limit && <button onClick={()=>setLimit(limit+12)}>Ver más cambios</button>}
  </section>
}
