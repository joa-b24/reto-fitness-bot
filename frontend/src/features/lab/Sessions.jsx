import { useEffect, useState } from 'react'
import useSWR from 'swr'
import { Chip } from '../../components/ui/Chip'
import { FieldRow } from '../../components/ui/FieldRow'
import old from '../../screens/Registro.module.css'
import ui from './Sessions.module.css'
import { CardHeader } from '../../components/ui/Card'
import { Icon } from '../../components/ui/Icon'
import { SliderInput } from '../../components/ui/SliderInput'
import { api, fetcher } from '../../lib/api'
import { drafts, localDay } from './drafts'
import s from './Laboratory.module.css'

const labels = {
  planned:'Programada', skipped:'Omitida', completed:'Completada',
  replaced:'Sustituida', rescheduled:'Reprogramada',
}

function Action({title,icon,pressed,onClick}) {
  return <button type="button" className={ui.action} aria-label={title} aria-pressed={pressed}
    title={title} onClick={onClick}><Icon name={icon} size={16}/></button>
}

export function Sessions({ day, user, locked=false, refresh }) {
  const { data, error, mutate } = useSWR('/api/training?user=' + user + '&day=' + day, fetcher)
  const draftKey = 'session/'+user+'/'+day
  const [selected, setSelected] = useState(() => drafts.get(draftKey)?.selected)
  const [form, setForm] = useState(() => drafts.get(draftKey)?.form)
  const initial = selected?.initial
  const dirty = initial && Object.keys(initial).some(k =>
    initial[k] !== (k==='minutes' ? Number(form[k]) : form[k]))
  useEffect(() => {
    if (dirty) drafts.set(draftKey, {selected,form})
    else drafts.delete(draftKey)
  }, [dirty, draftKey, selected, form])
  const [showNotes,setShowNotes] = useState(!!form?.notes)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  if (error) return <p role="alert">No se pudo cargar el entrenamiento.</p>
  if (!data) return <div className={s.skeleton} role="status" aria-label="Cargando sesiones"/>
  const { plans, workouts, activities } = data
  const byCode = Object.fromEntries(activities.map(a => [a.code,a]))
  const link = selected?.plan
  const saved = selected?.work
  const total = workouts.reduce((sum,w) => sum + w.minutes,0)
  function update(key,value) { setForm(f => ({...f,[key]:value})); setMessage('') }
  function select(plan,work) {
    if (dirty && !confirm('¿Descartar los cambios de la sesión?')) return
    const id = work?.id ?? plan?.id ?? 'free'
    const initial = {
      activity:work?.activity ?? plan?.activity ?? 'correr',
      minutes:work?.minutes ?? plan?.minutes ?? 30, rpe:work?.rpe ?? 5,
      km:work?.metrics.km ?? null, notes:work?.notes ?? '',
    }
    setSelected(selected?.id===id ? null : {id,plan,work,initial,execution:crypto.randomUUID()})
    setForm(initial)
    setShowNotes(!!initial.notes)
    setMessage('')
  }
  async function send(action, extra) {
    if (busy || locked) return
    if (dirty && ['skip','cancel'].includes(action) && extra.id===selected.id &&
        !confirm('¿Descartar los cambios y actualizar esta sesión?')) return
    setBusy(true)
    try {
      const result = await api.post('/api/training',{user,day,action,...extra})
      await mutate(result,false)
      if (action==='complete' || action==='editWorkout' ||
          (['skip','cancel'].includes(action) && extra.id===selected?.id)) {
        setSelected(null)
      }
      setMessage('Sesiones actualizadas')
      refresh?.()
    } catch (err) {
      setMessage(err.message.startsWith('409') ? 'Esta sesión ya cambió. Revisa el listado.' : 'No se guardó. Revisa los datos.')
      await mutate()
    } finally {setBusy(false)}
  }
  function submit(e) {
    e.preventDefault()
    const values = {...form,minutes:Number(form.minutes)}
    if (saved) {
      if (dirty) send('editWorkout',{...values,id:saved.id,version:saved.version})
    } else {
      send('complete',{...values,id:link?.id,execution:selected.execution,outdoors:false})
    }
  }

  const rows=plans.map(plan=>({plan,work:workouts.find(w=>w.planned_id===plan.id)}))
  for (const work of workouts) if (!work.planned_id) rows.push({work})
  return <div className={ui.sessions}>
    <CardHeader title="Sesiones" subtitle={workouts.length+' realizadas · '+total+' min'}/>
    <fieldset disabled={locked || busy} className={s.stack}>
      <ul className={ui.list} aria-label="Sesiones del día">
        {rows.map(({plan,work})=>{
          const sport=byCode[work?.activity ?? plan.activity]
          const chosen=selected?.id===(work?.id ?? plan.id)
          const editable=!!work || plan.status==='planned'
          const info=work ? [sport.name,work.minutes+' min',work.rpe!=null && 'RPE '+work.rpe,
            work.metrics.km!=null && work.metrics.km+' km'] : [plan.hour,sport.name,plan.minutes+' min']
          const content=<>
            <Icon name={sport.icon} size={17}/>
            <span className={ui.info}>
              <strong>{plan?.details.title || sport.name}</strong>
              <small data-status={plan?.status || 'free'}>{plan ? labels[plan.status] : 'Libre'}</small>
              {plan?.previous_id && <small>Trasladada</small>}
              <span>{info.filter(v=>v && (v!==sport.name || plan?.details.title)).join(' · ')}</span>
              {work?.notes && <span>{work.notes}</span>}
            </span>
          </>
          return <li key={plan?.id || work.id} className={ui.entry} data-selected={chosen}>
            {editable ? <button type="button" className={ui.pick} aria-pressed={chosen}
              data-session={work?'workout':'planned'} onClick={()=>select(plan,work)}>{content}</button>
              : <div className={ui.pick}>{content}</div>}
            <div className={ui.tools}>
              {work && <>
                <Action title="Al aire libre" icon="sun" pressed={work.outdoors}
                  onClick={()=>send('outdoors',{id:work.id,outdoors:!work.outdoors})}/>
                <Action title="Anular ejecución" icon="undo" onClick={()=>send('cancel',{id:work.id})}/>
              </>}
              {plan?.status==='skipped' && <Action title="Deshacer omisión" icon="undo" onClick={()=>send('restore',{id:plan.id})}/>}
              {plan?.status==='planned' && day<=localDay() &&
                <Action title="Omitir" icon="skip" onClick={()=>send('skip',{id:plan.id})}/>}
            </div>
          </li>
        })}
        <li>
          <button type="button" className={ui.free} aria-pressed={selected?.id==='free'} onClick={()=>select()}>
            <Icon name="plus" size={16}/>Sesión libre
          </button>
        </li>
      </ul>
      {selected && <form onSubmit={submit} className={s.stack}>
        <div className={ui.top}>
          <FieldRow label="Tipo de actividad" hint={saved ? 'Editar sesión' : link ? 'Programada' : 'Libre'}>
            <div className={old.chipRow+' '+ui.chips}>
              {activities.map(a=><Chip key={a.code} active={form.activity===a.code} color="var(--lane-fisico)"
                onClick={()=>update('activity',a.code)}><Icon name={a.icon} size={12}/>{a.name}</Chip>)}
            </div>
          </FieldRow>
          <FieldRow label="Duración">
            <div className={old.numWrap}>
              <input name="minutes" aria-label="Duración" className={old.numInput} type="number" inputMode="numeric"
                min={1} max={1440} required value={form.minutes} onChange={e=>update('minutes',e.target.value)}/>
              <span className={old.numUnit}>min</span>
            </div>
          </FieldRow>
        </div>
        <div className={ui.metrics}>
          <FieldRow label="Intensidad RPE">
            <SliderInput label="Esfuerzo RPE" name="rpe" required max={10} step={0.5} color="var(--lane-fisico)"
              value={form.rpe} suffix="/10" onChange={v=>update('rpe',v)}/>
          </FieldRow>
          <FieldRow label="Distancia">
            <SliderInput name="km" label="Distancia" max={10000} scale={20} step={0.1} color="var(--lane-fisico)"
              value={form.km} suffix=" km" onChange={v=>update('km',v)}/>
          </FieldRow>
        </div>
        <button type="button" className={ui.notes} aria-expanded={showNotes} onClick={()=>setShowNotes(!showNotes)}>
          {showNotes?'−':form.notes?'Editar':'+'} Notas
        </button>
        {showNotes && <textarea aria-label="Notas" rows={3} maxLength={500} placeholder="Notas de la sesión"
          value={form.notes} onChange={e=>update('notes',e.target.value)}/>}
        <button disabled={!!saved && !dirty} className={s.primary}>{saved ? 'Guardar cambios' : link ? (link.activity===form.activity ? 'Completar sesión' : 'Guardar sustitución') : 'Guardar sesión'}</button>
      </form>}
    </fieldset>
    {message && <p className={s.note} role="status">{message}</p>}
  </div>
}
