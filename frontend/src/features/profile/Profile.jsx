import {PhotoViewer} from '../../components/PhotoViewer'
import {Administration} from './Manage'
import {useState} from 'react'
import useSWR from 'swr'
import {ResponsiveContainer,LineChart,Line,Tooltip,XAxis,YAxis,CartesianGrid} from 'recharts'
import {Card,CardHeader} from '../../components/ui/Card'
import {Icon} from '../../components/ui/Icon'
import {ProgressBar} from '../../components/ui/ProgressBar'
import {fetcher} from '../../lib/api'
import {offset} from '../nutrition/planner'
import {WithProgress,Period} from './Period'
import {compareLabs,nextDayActivity,rollingWeek} from './analysis'
import {Reviews} from '../lab/Reviews'
import {Report} from './Report'
import {Settings} from './Settings'
import {avg,dailyItems,dailyProgress,dayValue,fmt,health,history,inRange,lanes,periods,personalProgress,series,span,streak} from './metrics'
import ui from './Profile.module.css'
import s from '../lab/Laboratory.module.css'

const tabs={summary:['Resumen','grid'],stats:['Estadísticas','line-chart'],health:['Salud','lock'],points:['Puntos','trophy'],settings:['Configuración','settings']}
const sum=(rows,key)=>rows.reduce((a,x)=>a+(x[key]??0),0)
const signed=n=>n>0?'+'+fmt(n):fmt(n)
const colors={personal:'var(--accent)',health:'var(--ok)'}
const tone=lane=>colors[lane] || 'var(--lane-'+lane+')'
const pointNames={habit:'Hábito',achievement:'Logro',challenge:'Reto',bingo:'Bingo'}
function plot(profile,item,range) {
  return (item.id?history(item):series(profile.days,item.key)).filter(row=>inRange(row.day,range))
}

function Chart({rows,item,compare=[],onDay}) {
  if (!rows.length) return <p className={ui.empty}>Sin mediciones en este periodo.</p>
  const color=tone(item.lane)
  const byDay=new Map(rows.map(r=>[r.day,{...r}]))
  for (const entry of compare) {
    const row=byDay.get(entry.day) || {day:entry.day}
    row.second=entry.value
    byDay.set(entry.day,row)
  }
  const data=[...byDay.values()].sort((a,b)=>a.day.localeCompare(b.day))
  return <div className={ui.chart} role="img" aria-label={'Evolución de '+item.name}>
    <ResponsiveContainer width="100%" height="100%">
      <LineChart data={data} onClick={e=>{
        const day=data[e?.activeTooltipIndex]?.day
        if (day && onDay) onDay(day)
      }} margin={{top:12,right:12,left:-18,bottom:2}}>
        <CartesianGrid stroke="var(--border)" vertical={false}/>
        <XAxis dataKey="day" tickFormatter={d=>d.slice(5)} tickLine={false} axisLine={false} minTickGap={24}/>
        <YAxis tickLine={false} axisLine={false} domain={['auto','auto']}/>
        {compare.length>0 && <YAxis yAxisId="right" orientation="right" axisLine={false} tickLine={false} domain={['auto','auto']}/>}
        <Tooltip contentStyle={{background:'var(--surface)',border:'1px solid var(--border)',borderRadius:10}}/>
        <Line name={item.name} dataKey="value" stroke={color} strokeWidth={2.5} dot={data.length<45} isAnimationActive={false} connectNulls/>
        {compare.length>0 && <Line name={compare[0].name} yAxisId="right" dataKey="second" stroke="var(--text-2)" strokeDasharray="5 4" dot isAnimationActive={false} connectNulls/>}
      </LineChart>
    </ResponsiveContainer>
  </div>
}

function Trend({profile,range,items,selected,setSelected,onScreen}) {
  const [second,setSecond]=useState('')
  const [rolling,setRolling]=useState(false)
  const [limit,setLimit]=useState(10)
  const item=items.find(i=>i.key===selected) || items[0]
  const other=items.find(i=>i.key===second && i.key!==item.key)
  const rows=plot(profile,item,range)
  const smooth=rolling && !item.id
  const trend=smooth?rollingWeek(series(profile.days,item.key)).filter(r=>inRange(r.day,range)):rows
  const compared=other?plot(profile,other,range).map(r=>({...r,name:other.name})):[]
  const options=items.map(i=><option key={i.key} value={i.key}>{i.name} {i.unit?'· '+i.unit:''}</option>)
  return <Card accent={tone(item.lane)}>
    <div className={ui.historyPanel}>
    <CardHeader title="Historial" subtitle={rows.length+' registros · '+item.name}/>
    <div className={ui.pair}>
      <label>Indicador<select value={item.key} onChange={e=>{setSelected(e.target.value);setLimit(10)}}>{options}</select></label>
      <label>Comparar con<select value={other?.key||''} onChange={e=>setSecond(e.target.value)}>
        <option value="">Sin comparación</option>{options}
      </select></label>
    </div>
    {!item.id && <div className={s.row}>
      <button aria-pressed={!smooth} onClick={()=>setRolling(false)}>Mediciones</button>
      <button aria-pressed={smooth} onClick={()=>setRolling(true)}>Media móvil · 7 días</button>
      <small>Toca un punto para abrir el día en Registro.</small>
    </div>}
    <Chart rows={trend} item={item} compare={compared} onDay={item.id?undefined:day=>onScreen('registro',day)}/>
    {other && <small>{compared.length?'Línea punteada · '+other.name+' en el eje derecho':'Sin registros para comparar.'}</small>}
    <div className={ui.history}>
      {rows.slice(-limit).reverse().map((row,i)=><div key={i} className={s.item}>
        <time>{row.day}</time><strong>{fmt(row.value)} {item.unit}</strong>
        {row.notes && <small>{row.notes}</small>}
        {!item.id && <button type="button" aria-label={'Abrir registro del '+row.day} onClick={()=>onScreen('registro',row.day)}><Icon name="arrow-right" size={14}/></button>}
      </div>)}
    </div>
    {rows.length>limit && <button onClick={()=>setLimit(limit+25)}>Ver más registros</button>}
    </div>
  </Card>
}

function Overview({profile,items,days,previous,settings,open,onScreen,user,windows,range}) {
  const {data:badges}=useSWR('/api/logros-usuario?user='+user,fetcher)
  const {data:comp}=useSWR('/api/competition?user='+user,fetcher)
  const earned=(badges||[]).filter(b=>b.completado).sort((a,b)=>b.fecha_completado.localeCompare(a.fecha_completado))
  const next=comp?.checkpoints.find(cp=>cp.day>=profile.today)
  const pins=settings.pins.length?settings.pins.map(k=>items.find(i=>i.key===k)).filter(Boolean):
    items.filter(i=>i.id && i.state==='active' || i.points>0 && !i.archived).slice(0,4)
  const r=streak(profile.days,profile.today)
  return <>
    <div className={ui.metrics}>
      {settings.metrics.map(key=>{
        const item=items.find(i=>i.key===key)
        if (!item) return null
        const values=series(days,key)
        const curr=avg(values.map(v=>v.value))
        const prev=avg(series(previous,key).map(v=>v.value))
        return <button key={key} className={ui.metric} onClick={()=>open(key)} style={{'--tone':tone(item.lane)}}>
          <span>{item.name}</span><strong>{fmt(curr)} <small>{item.unit}</small></strong>
          {values.length>0 && <small>Último · {values.at(-1).day.slice(5)} · {fmt(values.at(-1).value)}
            {values.length>1?' ('+signed(values.at(-1).value-values.at(-2).value)+')':''}</small>}
          <small>{curr==null?'Sin datos':prev==null?values.length+' días registrados':signed(curr-prev)+' vs. periodo anterior'}</small>
        </button>
      })}
    </div>
    <small>Promedios · {range.label} · {days.length} días con registro frente a {previous.length} en el periodo anterior</small>
    <div className={ui.pair}>
      <Card><CardHeader title="Mis metas" action={<button onClick={()=>onScreen('mas','metas')}>Ver todas</button>}/>
        {pins.length===0 && <small>Fija tus metas desde Configuración.</small>}
        {pins.map(item=>{
          const pct=item.id?personalProgress(item,range).percentage:dailyProgress(item,days).percentage
          return <button key={item.key} className={ui.pin} onClick={()=>open(item.key)}>
            <ProgressBar value={pct} color={tone(item.lane)} label={item.name} showPercent/>
          </button>
        })}
      </Card>
      <Card><CardHeader title="Constancia" subtitle="Días consecutivos con registro"/>
        <div className={ui.streak}><Icon name="flame" size={22}/>{r.current} días <small>Récord · {r.best}</small></div>
        <div className={s.item}><small>Próximo checkpoint</small><strong>{next?next.title+' · '+next.day:'Sin fecha'}</strong></div>
        <div className={s.item}><small>Temporada</small>{windows.find(w=>w.annual && inRange(profile.today,w))?.label || '—'}</div>
      </Card>
    </div>
    <Card><CardHeader title="Últimos logros" action={<button onClick={()=>onScreen('mas','logros')}>Ver logros</button>}/>
      {!earned.length && <small>Aquí aparecerán los logros obtenidos por tu cuenta.</small>}
      {earned.slice(0,4).map(b=><div className={ui.medal} key={b.id}><Icon name="award" size={22}/><strong>{b.titulo}</strong><small>{b.fecha_completado}</small></div>)}
    </Card>
    <Report {...{profile,settings,days,items,range}}/>
  </>
}

function Stats(props) {
  const {profile,range,selected,days,items,macros}=props
  const indicators=[...items,...['carbs','fat'].filter(key=>macros?.[key]).map(key=>({
    key,name:key==='carbs'?'Carbohidratos':'Grasas',lane:'nutricion',unit:'g',target:macros[key][0],
  }))]
  const work=profile.workouts.filter(w=>inRange(w.day,range))
  const plans=profile.plans.filter(p=>inRange(p.day,range))
  const fulfilled=plans.filter(p=>['completed','replaced'].includes(p.status))
  const pairs=nextDayActivity(series(days,'sueño'),series(days,'ejercicio'))
  const sports=[...new Set(work.map(w=>w.name))]
  const item=indicators.find(i=>i.key===selected) || indicators[0]
  const recorded=new Map(days.map(d=>[d.day,d]))
  const end=range.end<profile.today?range.end:profile.today
  const length=Math.min(366,Math.max(0,span(range.start,end)))
  return <>
    <Trend {...props} items={indicators}/>
    {!item.id && <Card><CardHeader title={'Cumplimiento · '+item.name} subtitle="Color intenso si alcanzaste la meta actual, tenue si registraste y gris si falta el dato."/>
      <div className={ui.heat} style={{'--tone':tone(item.lane)}}>{Array.from({length},(_,i)=>{
        const key=offset(end,i-length+1), day=recorded.get(key)
        const v=day && dayValue(day,item.key)
        return <button key={key} title={key+' · '+fmt(v)} aria-label={key+' · '+fmt(v)}
          data-state={v==null?'empty':(macros?.[item.key]?v>=macros[item.key][0] && v<=macros[item.key][1]:
            item.direction==='-'?v<=item.target:v>=item.target)?'met':'recorded'}
          onClick={()=>props.onScreen('registro',key)}/>
      })}</div>
    </Card>}
    <Card><CardHeader title="Entrenamientos" subtitle={work.length+' sesiones · '+sum(work,'minutes')+' min · '+fmt(sum(work,'km'))+' km · RPE medio '+fmt(avg(work.map(w=>w.rpe).filter(v=>v!=null)))}/>
      <div className={s.item}><span>Plan del periodo</span><strong>{fulfilled.length} de {plans.length} realizadas</strong>
        <small>{sum(plans,'minutes')} min previstos · {plans.filter(p=>p.status==='skipped').length} omitidas</small></div>
      {sports.map(name=>{
        const rows=work.filter(w=>w.name===name)
        const best=rows.filter(w=>w.km>0).sort((a,b)=>b.km-a.km)[0]
        return <div className={s.item} key={name}><strong>{name}</strong><small>{rows.length} sesiones</small>
          {best && <small>Mayor distancia · {fmt(best.km)} km · {best.day}</small>}
          <span>{sum(rows,'minutes')} min</span></div>
      })}
    </Card>
    <Card><CardHeader title="Duración y esfuerzo" subtitle="Minutos de actividad y RPE máximo de cada día"/>
      <Chart rows={series(days,'ejercicio')} item={{name:'Minutos',lane:'fisico'}}
        compare={series(days,'rpe').map(x=>({...x,name:'RPE'}))} onDay={d=>props.onScreen('registro',d)}/>
    </Card>
    <Card><CardHeader title="Descanso y actividad del día siguiente" subtitle="Solo días consecutivos con ambos datos."/>
      {pairs.length?<Chart rows={pairs.map(x=>({day:x.day,value:x.minutes}))} item={{name:'Minutos',lane:'fisico'}}
        compare={pairs.map(x=>({day:x.day,value:x.sleep,name:'Sueño previo (h)'}))} onDay={d=>props.onScreen('registro',d)}/>
        :<small>Sin pares de días para comparar.</small>}
    </Card>
    <div className={ui.pair}>{['nutricion','descanso'].map(lane=><Card key={lane}>
      <CardHeader title={lanes[lane]} subtitle="Días en meta / días registrados"/>
      {indicators.filter(i=>i.lane===lane).map(i=>{
        const vals=series(days,i.key)
        const bounds=macros?.[i.key]
        const achieved=vals.filter(({value})=>bounds ? value>=bounds[0] && value<=bounds[1] :
          i.direction==='-'?value<=i.target:value>=i.target)
        return <div className={s.item} key={i.key}>{i.name} {bounds && <small>{bounds.join('–')} {i.unit}</small>}
          <small>{achieved.length} / {vals.length}</small></div>
      })}
    </Card>)}</div>
  </>
}

function Health(props) {
  const {data:photos}=useSWR('/api/fotos?user='+props.user+'&tipo=progreso',fetcher)
  const {profile,days,range,open}=props
  const tests=compareLabs(days).reverse()
  const measurements=health.map(([key,name,unit])=>({key,name,unit,lane:'health'}))
  const [first,setFirst]=useState(range.start)
  const [last,setLast]=useState(range.end)
  const [visible,setVisible]=useState(false)
  const gallery=(photos||[]).filter(f=>inRange(f.fecha.slice(0,10),range))
  const [pair,setPair]=useState(['',''])
  const picked=[pair[0]||gallery.at(-1)?.fecha,pair[1]||gallery[0]?.fecha]
  if (props.settings.private && !visible) return <Card><CardHeader title="Salud privada" subtitle="Mediciones, laboratorio y fotografías"/>
    <button onClick={()=>setVisible(true)}>Mostrar datos privados</button></Card>
  return <>
    <Card><CardHeader title="Salud privada" subtitle="Último registro disponible hasta cada fecha."/>
      <div className={ui.pair}><label>Primera fecha<input type="date" max={last} value={first} onChange={e=>setFirst(e.target.value)}/></label>
        <label>Segunda fecha<input type="date" min={first} value={last} onChange={e=>setLast(e.target.value)}/></label></div>
      {measurements.map(item=>{
        const values=series(profile.days,item.key)
        const a=values.filter(x=>x.day<=first).at(-1), b=values.filter(x=>x.day<=last).at(-1)
        return <button key={item.key} className={ui.compare} onClick={()=>open(item.key)}>
          <span>{item.name}</span><span title={a?.day}>{fmt(a?.value)}</span><strong title={b?.day}>{fmt(b?.value)} {item.unit}</strong>
          <span>{a && b?signed(b.value-a.value):'—'}</span>
        </button>
      })}
      {days.filter(d=>d.details.body?.obesity).map(d=><div className={s.item} key={d.day}>{d.day}<small>Nivel de obesidad</small>{d.details.body.obesity}</div>)}
    </Card>
    <Trend {...props} items={measurements}/>
    <Card><CardHeader title="Laboratorio"/>
      {!tests.length && <small>Sin análisis en el periodo.</small>}
      {tests.map((x,i)=><div key={i} className={s.item}><small>{x.day}</small>{x.name}<strong>{x.value} {x.unit}</strong>
        {x.prior && <small>{signed(Number(x.value)-Number(x.prior.value))} desde {x.prior.day}</small>}</div>)}
    </Card>
    <Card><CardHeader title="Fotos de progreso"/>
      {!gallery.length && <small>Sin fotos en el periodo.</small>}
      {gallery.length>1 && <div className={ui.pair}>{picked.map((date,i)=>
        <label key={i}>{i?'Después':'Antes'}<select value={date} onChange={e=>setPair(picked.map((v,j)=>i===j?e.target.value:v))}>
          {gallery.map(f=><option key={f.fecha} value={f.fecha} disabled={i?f.fecha<picked[0]:f.fecha>picked[1]}>{f.fecha.slice(0,10)}</option>)}
        </select></label>)}</div>}
      <div className={ui.gallery}>{[...new Set(picked)].map(date=>gallery.find(f=>f.fecha===date)).filter(Boolean).map(f=><figure key={f.fecha}><PhotoViewer alt={'Progreso del '+f.fecha.slice(0,10)} src={f.url}/><figcaption>{f.fecha.slice(0,10)}</figcaption></figure>)}</div>
    </Card>
  </>
}

function Points({profile,range,windows,items,reviews}) {
  const entries=profile.events.filter(e=>inRange(e.day,range))
  const [limit,setLimit]=useState(20)
  const catalog=new Map(items.map(i=>[i.key,i]))
  const rank=w=>w.rows.findIndex(r=>r.usuario===profile.display_name)+1
  const totals=Object.entries({...lanes,other:'Retos y otros movimientos'})
  const periods=windows.filter(w=>w.start<=profile.today)
  return <>
    <Card><CardHeader title="Puntos del periodo" subtitle={fmt(sum(entries,'points'))+' pts netos'}/>
      <div className={ui.pointGrid}>{totals.map(([key,name])=><div style={{"--tone":tone(key==='other'?'personal':key)}} key={key}><strong>{name}</strong>
        <span style={{color:tone(key==='other'?'personal':key)}}>{signed(sum(entries.filter(e=>(catalog.get(e.code)?.lane||'other')===key),'points'))} pts</span></div>)}</div>
    </Card>
    <Reviews reviews={reviews}/>
    <Card><CardHeader title="Posiciones por temporada y bimestre"/>
      {periods.map(w=><div className={s.item} key={w.start+w.label}><strong>{w.label}</strong><small>{w.start} — {w.end}</small>
        <span>{rank(w)?'#'+rank(w)+' · '+fmt(w.rows[rank(w)-1].puntos)+' pts':'—'}</span></div>)}
    </Card>
    <Card><CardHeader title="Movimientos" subtitle="Puntos obtenidos y penalizaciones"/>
      {!entries.length && <small>Sin movimientos en el periodo.</small>}
      {entries.slice(0,limit).map((entry,i)=><div key={i} className={s.item}>
        <small>{entry.day}</small>{catalog.get(entry.code)?.name || pointNames[entry.kind] || entry.kind}
        <strong style={{color:entry.points<0?'var(--danger)':'var(--ok)'}}>{signed(entry.points)}</strong></div>)}
      {entries.length>limit && <button onClick={()=>setLimit(limit+20)}>Más movimientos</button>}
    </Card>
    <Card><CardHeader title="Retos, premios y castigos"/>
      {[...profile.rewards,...profile.challenges].filter(r=>inRange(r.day,range)).sort((a,b)=>b.day.localeCompare(a.day))
        .map((row,i)=><div key={i} className={s.item}><small>{row.day}</small>{row.title||row.label}
          <small>{row.kind==='reward'?'Premio':row.kind==='consequence'?'Castigo':'Reto'}</small></div>)}
      {![...profile.rewards,...profile.challenges].some(r=>inRange(r.day,range)) && <small>Sin resultados en el periodo.</small>}
    </Card>
  </>
}

function Dashboard({user,profileView,onScreen,profile,windows,reviews,settings:config,goals,refresh}) {
  const [tab,setTab]=useState(profileView?'stats':'summary')
  const [selected,setSelected]=useState(profileView?.key || 'pasos')
  const [range,setRange]=useState(()=>profileView?.range || periods(profile,windows)[2])
  const daily=dailyItems(config)
  const items=[...daily,...goals.map(g=>({...g,key:g.id,lane:'personal'}))]
  const settings=profile.settings || {alias:profile.display_name,avatar:'star',private:false,training:true,meals:true,pins:[],metrics:['pasos','ejercicio','agua','sueño']}
  const season=windows.find(w=>w.annual && inRange(profile.today,w))
  const rank=season?.rows.findIndex(r=>r.usuario===profile.display_name)??-1
  const days=profile.days.filter(d=>inRange(d.day,range))
  const end=profile.today<range.end?profile.today:range.end
  const previous=profile.days.filter(d=>d.day<range.start && d.day>=offset(range.start,-Math.max(0,span(range.start,end))))
  function open(key) {
    setSelected(key)
    setTab(health.some(h=>h[0]===key)?'health':'stats')
  }
  const props={user,profile,macros:config.macros,items,settings,windows,reviews,range,days,previous,selected,setSelected,onScreen,open}
  return <div className={s.page+' '+ui.page}>
    <div className={ui.head}>
      <div className={ui.avatar}><Icon name={settings.avatar} size={26}/></div>
      <div><h2>{settings.alias}</h2><small>{season?.label} · {streak(profile.days,profile.today).current} días con registro</small></div>
      <strong>{rank>=0?'#'+(rank+1)+' · '+fmt(season.rows[rank].puntos)+' pts':'—'}</strong>
    </div>
    <div className={ui.tabs}>{Object.entries(profile.role==='admin' && import.meta.env.MODE==='fitquest'?{...tabs,admin:['Administración','settings']}:tabs).map(([key,[name,icon]])=>
      <button key={key} aria-pressed={tab===key} onClick={()=>setTab(key)}><Icon name={icon} size={15}/>{name}</button>)}</div>
    {tab==='admin' && <Administration user={user}/>}
    {tab!=='admin' && tab!=='settings' && <Period {...{profile,windows,range}} onChange={setRange}/>}
    {tab==='summary' && <Overview {...props}/>}
    {tab==='stats' && <Stats {...props}/>}
    {tab==='health' && <Health key={range.start+range.end} {...props}/>}
    {tab==='points' && <Points {...props}/>}
    {tab==='settings' && <Settings {...props} refresh={refresh}/>}
  </div>
}

export function Profile(props) {
  return <WithProgress user={props.user}>{data=><Dashboard {...props} {...data}/>}</WithProgress>
}
