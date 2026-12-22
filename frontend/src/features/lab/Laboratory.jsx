import { useState } from 'react'
import useSWR, { mutate } from 'swr'
import { Card, CardHeader } from '../../components/ui/Card'
import { Icon } from '../../components/ui/Icon'
import { api, fetcher } from '../../lib/api'
import { DailyMeals, Nutrition } from '../nutrition/Nutrition'
import {mealPreview} from '../nutrition/planner'
import {ClearableField, Health, Habits, Rest} from './DiaryPanels'
import photoStyles from '../../components/ui/PhotoUpload.module.css'
import { drafts, changeDraft, recoverDraft, localDay } from './drafts'
import { Reviews } from './Reviews'
import { PeriodMenu } from './PeriodMenu'
import { TrainingPlan } from './TrainingPlan'
import planStyles from '../../screens/Plan.module.css'
import {PhotoViewer} from '../../components/PhotoViewer'
import { Sessions } from './Sessions'
import { useHard75 } from '../../hooks/useHard75'
import { evalDay, countDone, HARD75_TASKS } from '../../lib/hard75'
import { Hard75Tasks } from '../../components/Hard75'
import s from './Laboratory.module.css'

import legacy from '../../screens/Registro.module.css'
import { SummaryItem } from '../../components/ui/DaySummaryItem'
import { SliderInput } from '../../components/ui/SliderInput'
import limits from '../../config/recordLimits.json'

const colors = { sport:'var(--lane-fisico)', food:'var(--lane-nutricion)', health:'var(--ok)', habits:'var(--lane-habitos)', rest:'var(--lane-descanso)' }
const lanes = [
  ['sport', 'Actividad', 'dumbbell'], ['food','Nutrición','utensils'], ['health','Salud','scale'],
  ['habits','Hábitos','brain'], ['rest','Descanso','moon'],
]
const fields = {
  sport: [['pasos','Pasos','pasos']],
  food: [['agua','Agua','L'],['alimentacion','Alimentación limpia','/ 10']],

}
const invalidate = () => mutate(k => typeof k === 'string' && /^\/api\/(profile|latest|kpi|points|ranking|competition|historia|hard75|heatmap|agenda|training\?user=[^&]+&week=1|logros-usuario)/.test(k))

export function Competition({ user, Board, weekly }) {
  const { data, error } = useSWR('/api/competition?user=' + user, fetcher, {refreshInterval:60000})
  const [index, setIndex] = useState(-1)
  const current = data?.windows[index]
  const rows = current?.rows.map(row => ({ ...row, usuario: row.usuario === 'Admin Demo' ? 'admin' : row.usuario.toLowerCase().replaceAll(' ', '') }))
  return (
    <Board user={user} ranking={rows || weekly} subtitle={
      <PeriodMenu windows={data?.windows} index={index} onChange={setIndex}/>}>
      {error && <p role="alert">No se pudo consultar la clasificación.</p>}
      {import.meta.env.MODE !== "fitquest" && current && <p className="lab-note">Totales de ensayo · sin entrega de premios</p>}
      <Reviews reviews={data?.reviews} period={current} compact/>
    </Board>
  )
}

export function Agenda({user, onScreen, Timeline}) {
  const {data:events,error} = useSWR('/api/agenda?user='+user,fetcher,{refreshInterval:60000})
  const {data} = useSWR('/api/competition?user='+user,fetcher)
  const today = localDay()
  const season = data?.timeline ? (data.timeline.start ? {...data.timeline,label:data.timeline.name} : null) : data?.windows.find(w=>w.annual && w.start<=today && today<=w.end)
  const checkpoints = (data?.checkpoints || []).filter(cp=>season && cp.day>=season.start && cp.day<=season.end).map(cp=>{
    const days=1+(Date.parse(cp.day)-Date.parse(season.start))/86400000
    return {...cp,fecha:cp.day, corto:cp.title, semana:Math.ceil(days/7),icono:'flag',
      position:100*days/(1+(Date.parse(season.end)-Date.parse(season.start))/86400000)}
  })
  return <>
    {!data && <div className={s.skeleton} role="status" aria-label="Cargando cronología"/>}
    {season && <Timeline season={season} checkpoints={checkpoints}/>}
    <Card>
    <div className={s.page}>
      <CardHeader title="Pendientes" subtitle="Comidas y entrenamientos programados sin completar · próximos 7 días"
        action={<button className={s.goPlan} onClick={()=>onScreen('plan')}>Ir al plan <Icon name="arrow-right" size={14}/></button>}/>
      {error && <p role="alert">No se pudo consultar la agenda.</p>}
      {events?.length===0 && <p className={s.note}>Aún no hay comidas ni entrenamientos pendientes.</p>}
      {events?.map((e,i)=><div className={s.item} key={i}>
        <span><Icon name={e.kind==='sport'?'dumbbell':'utensils'} size={16}/>{e.label}</span>
        <small>{e.day===today?'Hoy':e.day} · {e.hour || 'Sin hora'}</small>
      </div>)}
    </div>
  </Card>
  </>
}

function DayPicker({ day, setDay, disabled }) {
  const today = localDay()
  return (
    <div className={s.row}>
      <label>Fecha <input aria-label="Fecha de registro" type="date" value={day} max={today} disabled={disabled}
        onChange={e => { if (e.target.value && e.target.validity.valid) setDay(e.target.value) }} /></label>
      <button type="button" disabled={disabled} onClick={() => setDay(today)}>Hoy</button>
    </div>
  )
}

export function Planner({ user }) {
  const [day, setDay] = useState(localDay)
  const [training,setTraining] = useState(true)
  return <div className={planStyles.page}>
    <div className={planStyles.sectionToggle}>
      {[[true,'Entrenamiento','dumbbell'],[false,'Nutrición','utensils']].map(([mode,label,icon])=>
        <button key={label} type="button" aria-pressed={training===mode}
          className={planStyles.sectionBtn+' '+(training===mode?planStyles.sectionBtnActive:'')}
          onClick={()=>setTraining(mode)}>
          <Icon name={icon} size={14} color={training===mode?'var(--accent)':'var(--text-3)'}/>{label}
        </button>)}
    </div>
    {training ? <TrainingPlan {...{user,day,setDay}}/> : <div className={s.page}>
      <Nutrition user={user} day={day} setDay={setDay}/>
    </div>}
  </div>
}

function ProgressPhoto({user, day, disabled, marked, toggle}) {
  const {data, error, mutate:refresh} = useSWR('/api/fotos?user='+user+'&tipo=progreso',fetcher)
  const [message,setMessage] = useState('')
  const [busy,setBusy] = useState(false)
  const existing = data?.find(photo=>photo.fecha.slice(0,10)===day)
  async function upload(e) {
    const file = e.target.files[0]
    e.target.value = ''
    if (!file || busy) return
    if (file.size > 6*1024**2) return setMessage('El archivo supera 6 MB.')
    setBusy(true)
    try {
      const result = await fetch('/api/progress-photo/'+day, {method:'POST', headers:{'X-FitQuest-Account':user}, body:file})
      if (result.status===401) window.dispatchEvent(new Event('fitquest:expired'))
      if (result.status===409) setMessage('Ya tienes una foto para esta fecha.')
      else if (result.status===503) setMessage('Almacenamiento no disponible. Vuelve a intentarlo.')
      else if (!result.ok) setMessage('Usa una imagen JPG, PNG o WebP de hasta 6 MB y 16 megapíxeles.')
      else {
        setMessage('Foto guardada.')
        if (import.meta.env.MODE === 'fitquest') mutate('/api/storage-status?user='+user)
      }
      await refresh()
      invalidate()
    } catch { setMessage('No se pudo confirmar la carga.') }
    finally { setBusy(false) }
  }
  return <Card>
    <CardHeader title="Foto de progreso" subtitle={import.meta.env.MODE === "fitquest" ? "Una foto privada por día" : <span className="lab-note">Una por día. Solo imágenes ficticias en este equipo.</span>}
      action={<button type="button" className={s.bare} title="Tomé mi foto de progreso" aria-label="Tomé mi foto de progreso"
        disabled={!!existing || disabled} aria-pressed={!!existing || marked} onClick={toggle}><Icon name="check-circle" size={22}/></button>}/>
    {existing ? <PhotoViewer className={s.photo} src={existing.url} alt={'Progreso del '+day}/> :
      <label className={photoStyles.compactBtn+' '+s.photoPick}><Icon name="camera" size={16}/> Guardar foto
        <input type="file" hidden accept="image/jpeg,image/png,image/webp" onChange={upload}
          disabled={!data || busy || disabled}/>
      </label>}
    <p className={s.note} role="status">{error ? 'No se pudo abrir la galería.' : message || 'La carga se guarda por separado del diario.'}</p>
  </Card>
}

export function Diary({ user, initialDay }) {
  const [day, setDay] = useState(initialDay || localDay)
  const [lane, setLane] = useState('sport')
  const [saving, setSaving] = useState(false)
  const key = '/api/diary?user=' + user + '&day=' + day
  const production = import.meta.env.MODE==='fitquest'
  const hard=useHard75(user)
  const {data:history,error:historyError}=useSWR(production && lane==='health'?'/api/options/health?user='+user:null,fetcher)
  useSWR(lane==='sport'?'/api/training?user='+user+'&day='+day:null,fetcher,{dedupingInterval:15000,revalidateOnFocus:false})
  useSWR(lane==='food'?'/api/nutrition?user='+user+'&day='+day:null,fetcher,{dedupingInterval:15000,revalidateOnFocus:false})
  const { data, error, mutate: reload } = useSWR(key, url=>fetcher(url+(production?'&compact=1':'')), {dedupingInterval:12000, revalidateOnFocus: false, keepPreviousData: true })
  return <div className={s.page+' '+s.diaryRoot}>
    <DayPicker day={day} setDay={setDay} disabled={saving} />
    {historyError && <p role="alert">No se pudo cargar el historial de Salud.</p>}
    {error ? <p role="alert">No se pudo abrir el día. <button onClick={() => reload()}>Reintentar</button></p> :
      data ? <div className={s.transition} inert={data.day!==day} aria-busy={data.day!==day}><Editor key={data.day} cacheKey={'/api/diary?user='+user+'&day='+data.day} user={user} day={data.day} lane={lane} setLane={setLane}
        hard={hard} snapshot={production && history?{...data,history}:data} reload={reload} saving={saving} setSaving={setSaving}/></div> : <div role="status" aria-label="Cargando registro" className={s.skeleton}/>}
  </div>
}

function Editor({ cacheKey, user, day, lane, setLane, snapshot, reload, saving, setSaving, hard }) {


  const {data:photos} = useSWR(hard.active || lane==='health' ? '/api/fotos?user='+user+'&tipo=progreso' : null,fetcher,{dedupingInterval:30000})
  const hasPhoto = photos?.some(photo=>photo.fecha.slice(0,10)===day)
  const [draft, setDraft] = useState(() => drafts.get(cacheKey))
  const [message, setMessage] = useState('')
  const values = { ...snapshot.values, ...draft?.changes }
  const editingMeals = draft?.changes.slots || draft?.changes.extra || draft?.changes.overrides
  const menuKey='/api/nutrition?user='+user+'&day='+day
  const {data:menu,isLoading} = useSWR(lane==='food' || editingMeals ? menuKey : null,fetcher)
  const preview=menu && mealPreview(menu,day,values)
  if (editingMeals && preview) Object.assign(values,preview.derived)
  const invalid = Object.keys(draft?.changes || {}).filter(code => {
    const v = values[code], rule = limits[code]
    return rule && v != null && (!Number.isFinite(v) || v < (rule.inputMin??0) || v > rule.max || (rule.integer && !Number.isInteger(v)))
  })

  if (editingMeals) {
    for (const code of ['calorias','proteina']) {
      if (values[code]<0 || values[code]>limits[code].max) invalid.push(code)
    }
  }
  const stale = draft && draft.version !== snapshot.version
  const recoverable = stale && recoverDraft(snapshot, draft)
  function remember(next) {
    if (next) drafts.set(cacheKey, next)
    else drafts.delete(cacheKey)
    setDraft(next)
    setMessage('')
  }
  function change(code, value) {
    if (saving || stale) return
    if (code==='sueño' && value==null) return clearSleep()
    remember(changeDraft(snapshot,draft,code,value))
  }
  function clearSleep() {
    if (saving || stale) return
    const next=changeDraft(snapshot,draft,'sueño',null)
    remember(changeDraft(snapshot,next,'calidad_sueño',null))
  }
  async function save(e) {
    e.preventDefault()
    if (!draft || saving || stale || invalid.length || (editingMeals && !menu)) return
    setSaving(true)
    try {
      const result = await api.post('/api/diary',{ user,day,version:draft.version,changes:draft.changes })
      remember(null)
      await reload(result,false)
      if(import.meta.env.MODE==='fitquest') mutate('/api/options/health?user='+user)
      setMessage('Registro guardado')
      invalidate()
      if (editingMeals) mutate(menuKey)
    } catch (err) {
      if (err.message.startsWith('409')) await reload()
      setMessage('No se guardó. Revisa el registro y vuelve a intentarlo.')
    } finally { setSaving(false) }
  }
  const tasks = hard.active && day >= hard.cfg.inicio ? evalDay(hasPhoto ? {...values,foto:1} : values, hard.cfg) : null
  const display = {...values}
  for (const [key,value] of Object.entries(values.custom || {})) {
    if (key.startsWith('custom-') || snapshot.habits.some(h=>h.key===key && h.style==='multi')) {
      display[key]=Array.isArray(value)?value.length:value
    }
  }
  const mealTarget = snapshot.targets.comidas ?? 5
  const summary = [
    ['peso','Peso','scale','health',' kg'], ['cintura','Cintura','ruler','health',' cm'],
    ['pasos','Pasos','footprints','sport',''], ['ejercicio','Entrenamiento','dumbbell','sport',' min'],
    ['comidas','Comidas','utensils','food',' / '+mealTarget],['agua','Agua','droplet','food',' L'], ['calorias','Energía','flame','food',' kcal'],
    ['proteina','Proteína','utensils','food',' g'], ['lectura','Lectura','book-open','habits',' min'],
    ['duolingo','Duolingo','headphones','habits',' XP'], ['celular','Celular','phone-off','habits',' h'],
    ['dientes','Dientes','star','habits',''], ['ducha','Ducha','shower','habits',''],
    ...snapshot.habits.filter(h=>h.key.startsWith('custom-')).map(h=>[h.key,h.name,h.icon,'habits',' '+h.unit]),
    ['sueño','Sueño','moon','rest',' h'],
  ]
  return <>
    <form onSubmit={save} className={s.toolbar}>

      <div className={s.actions}>
        <span role="status">{stale ? (recoverable
          ? 'Cambió otro dato del día. Puedes conservar tus cambios y revisarlos antes de guardar.'
          : 'El día cambió. Revisa tu borrador antes de descartarlo para ver la versión guardada.') : message}</span>
        {recoverable && <button type="button" className={s.bare} onClick={()=>remember(recoverable)}>Conservar mis cambios</button>}
        {draft && <button className={s.bare} type="button" title="Descartar" aria-label="Descartar" disabled={saving} onClick={() => remember(null)}><Icon name="undo" size={17}/></button>}
        <button className={s.primary} disabled={!draft || saving || stale || invalid.length > 0 || !!(editingMeals && !menu)}><Icon name="check-circle" size={15}/>{saving ? 'Guardando…' : 'Guardar registro'}</button>
      </div>
      {invalid.length > 0 && <p role="alert">Revisa los valores de {invalid.join(', ')} antes de guardar.</p>}
    </form>
    <div className={legacy.laneTabs + " " + s.tabs}>
      {lanes.map(([id,label,icon]) => <button key={id} className={legacy.laneTab} style={{'--lane': colors[id]}} aria-pressed={lane===id} onClick={() => setLane(id)}>
        <Icon name={icon} size={16}/>{label}
      </button>)}
    </div>
    <div className={legacy.body + ' ' + s.layout}>
      <div className={legacy.formCol}>
        <fieldset disabled={saving || stale}>
          {fields[lane] && <Card accent={colors[lane]}>
            <CardHeader title={lane==='sport'?'Movimiento':'Nutrición'}/>
            <div className={legacy.formStack}>
              {fields[lane].map(([code,label,unit])=>{
                const rule=limits[code]
                const target=(code==='pasos' && snapshot.targets.pasos<50 ? null : snapshot.targets[code]) ?? ({agua:hard.cfg?.aguaMin??2,alimentacion:10,pasos:10000})[code]
                return <div key={code} className={s.measure}>
                  <div className={s.row}>
                    <strong>{label}</strong>
                    {code==='alimentacion' && <button type="button" className={s.sugar} title="Sin azúcar refinada"
                      aria-label="Sin azúcar refinada" aria-pressed={values.sin_azucar===1}
                      onClick={()=>change('sin_azucar',values.sin_azucar===1 ? 0 : 1)}>
                      <Icon name="candy-off" size={16}/>
                    </button>}
                    <small>Meta {target} {unit}</small>
                  </div>
                  <ClearableField label={label} value={values[code]} onClear={()=>change(code,null)}>
                    <SliderInput name={code} label={label} value={values[code]} suffix={' '+unit}
                      color={colors[lane]} {...rule} onChange={v=>change(code,v)}/>
                  </ClearableField>
                  {invalid.includes(code) && <small role="alert">Admite {rule.integer?'enteros ':''}de {rule.inputMin??0} a {rule.max} {unit}.</small>}
                </div>
              })}
              {lane==='sport' && <>
                {draft && <small>Guarda o descarta los cambios para editar sesiones.</small>}
                <Sessions user={user} day={day} locked={!!draft || saving} refresh={()=>{reload();invalidate()}}/>
              </>}
            </div>
          </Card>}
          {lane==='health' && <>
            <Health {...{values,change,snapshot,day}}/>
            <ProgressPhoto user={user} day={day} disabled={saving} marked={values.foto===1}
              toggle={()=>change('foto',values.foto===1?0:1)}/>
          </>}
          {lane==='rest' && <Rest targets={snapshot.targets} {...{values,change,clearSleep}}/>}
          {lane==='habits' && <Habits {...{snapshot,values,change}}/>}
          {lane==='food' && <DailyMeals {...{preview,change,menu,mealTarget}} loading={isLoading}/>}
        </fieldset>
      </div>
      <aside className={legacy.sidebar}>
        <Card>
          <CardHeader title="Resumen del día" subtitle={day}/>
          <div className={legacy.summaryList}>
            {lanes.map(([id,title])=><section key={id} className={s.summaryGroup}>
              <small>{title}</small>
              {summary.filter(row=>row[3]===id).map(([code,label,icon,group,suffix])=>
                <SummaryItem key={code} label={label} icon={icon} color={colors[group]} done={display[code]!=null}
                  value={display[code]==null ? '—' : display[code].toLocaleString('es-MX') + suffix}/>)}
            </section>)}
          </div>
          {tasks && <>
            <div className={legacy.summaryDivider}/>
            <div className={s.challenge}>
              <strong>75 Hard</strong>
              <Hard75Tasks tasks={tasks}/>
              <span className="mono">{countDone(tasks)}/{HARD75_TASKS.length}</span>
            </div>
          </>}
        </Card>
      </aside>
    </div>
  </>
}
