import { useMemo, useState } from 'react'
import { Card, CardHeader } from '../components/ui/Card'
import { ProgressBar } from '../components/ui/ProgressBar'
import { Ring } from '../components/ui/Ring'
import { Sparkline } from '../components/ui/Sparkline'
import { Avatar } from '../components/ui/Avatar'
import { AlertRow } from '../components/ui/AlertRow'
import { Icon } from '../components/ui/Icon'
import { Hard75Strip } from '../components/Hard75'
import { useRanking, usePoints, useLatest, useRetos, useKpi, useCheckpoints } from '../hooks/useApi'
import { useHard75 } from '../hooks/useHard75'
import { LANES, HABIT_LANE, MEASUREMENT_HABITS, USERS, DAY_LABELS, getWeekRange, TODAY, CHALLENGE_START, CHALLENGE_END, TOTAL_WEEKS, DEFAULT_LANE_GOALS, currentWeekNumber, currentDayNumber } from '../lib/constants'
import USER_PROFILES from '../config/userProfiles.json'
import styles from './Inicio.module.css'

const { start: WEEK_START, end: WEEK_END } = getWeekRange()

// ─── Week pace ──────────────────────────────────────────────────────────────
function daysElapsedInWeek(weekStart) {
  return Math.max(1, Math.min(7, Math.floor((new Date(TODAY) - new Date(weekStart)) / 86_400_000) + 1))
}

// ─── Checkpoints ────────────────────────────────────────────────────────────
function getNextCheckpoint(checkpoints, week) {
  return checkpoints.find((cp) => cp.semana > week && cp.peso_meta != null) || null
}

// ─── Compliance tiers ─────────────────────────────────────────────────────────
const COMPLIANCE_TIERS = [
  { min: 85, label: 'Extraordinario', color: 'var(--accent)',                                          icon: 'crown' },
  { min: 70, label: 'Bueno',          color: 'var(--ok)',                                               icon: 'check-circle' },
  { min: 45, label: 'Regular',        color: 'var(--warn)',                                             icon: 'circle-dot' },
  { min: 30, label: 'Malo',           color: 'color-mix(in srgb, var(--warn) 35%, var(--danger))',      icon: 'trending-down' },
  { min: 15, label: 'Muy malo',       color: 'var(--danger)',                                           icon: 'alert-triangle' },
  { min: 0,  label: 'Deprimente',     color: 'color-mix(in srgb, var(--danger) 55%, var(--text-3))',    icon: 'x' },
]
function getComplianceTier(pct) {
  return COMPLIANCE_TIERS.find((t) => pct >= t.min) ?? COMPLIANCE_TIERS[COMPLIANCE_TIERS.length - 1]
}

// ─── Timeline ─────────────────────────────────────────────────────────────────
function ChallengeTimeline({ checkpoints, pesoActual, season }) {
  const start = season?.start ?? CHALLENGE_START
  const end = season?.end ?? CHALLENGE_END
  const day = season ? 1 + (Date.parse(TODAY)-Date.parse(start))/86400000 : currentDayNumber()
  const week = season ? Math.ceil(day/7) : currentWeekNumber()
  const totalDays = season ? 1 + (Date.parse(end)-Date.parse(start))/86400000 : TOTAL_WEEKS * 7
  const weeks = Math.ceil(totalDays / 7)
  const pct       = Math.max(0,Math.min(100, (day / totalDays) * 100))

  const nextCpIdx = checkpoints.findIndex((cp) => cp.semana > week && cp.peso_meta != null)

  const fmt = (iso) =>
    new Date(iso+'T12:00:00').toLocaleDateString('es-MX', { day: 'numeric', month: 'short' })

  return (
    <Card>
      <div className={styles.tlHeader}>
        <div>
          <p className={styles.tlMeta}>{season?.label ?? 'Reto 2026'} · {weeks} semanas</p>
          <div className={styles.tlDates}>
            <span className={`${styles.tlDate} display`}>{fmt(start)}</span>
            <Icon name="arrow-right" size={13} color="var(--text-3)" />
            <span className={`${styles.tlDate} display`}>{fmt(end)}</span>
          </div>
        </div>
        <div className={styles.tlPct}>
          <span className={`${styles.tlPctNum} mono`}>{Math.round(pct)}<span className={styles.tlPctSign}>%</span></span>
          <span className={styles.tlPctLabel}>{day<1?'Por comenzar':day>totalDays?'Finalizado':`día ${day} de ${totalDays}`}</span>
        </div>
      </div>

      <div className={styles.tlTrackWrap}>
        {/* Track */}
        <div className={styles.tlTrack} />
        {/* Fill */}
        <div className={styles.tlFill} style={{ width: `${pct}%` }} />
        {/* Current week bubble */}
        <div className={styles.tlCurrent} style={{ left: `${pct}%` }}>
          <div className={styles.tlTooltip}>
            {day<1?'INICIO':day>totalDays?'FIN':`HOY · D${day}`}
            <div className={styles.tlTooltipArrow} />
          </div>
        </div>

        {/* Checkpoint markers */}
        {checkpoints.map((cp, i) => {
          const cpPct = cp.position ?? (cp.semana / weeks) * 100
          const done  = cp.day ? cp.day <= TODAY : cp.semana <= week
          const isNext = i === nextCpIdx
          const delta  = isNext && pesoActual != null && cp.peso_meta != null
            ? (pesoActual - cp.peso_meta)
            : null
          return (
            <div key={i} className={styles.tlCp} style={{ left: `${cpPct}%` }}>
              <p className={`${styles.tlCpDate} mono`}>
                {cp.fecha} · S{cp.semana}
                {cp.peso_meta != null && (
                  <span>
                    {' · '}{cp.peso_meta} kg
                    {delta !== null && (
                      <span className={delta <= 0 ? styles.tlCpPesoOk : styles.tlCpPesoPend}>
                        {delta <= 0 ? ' ✓' : ` −${delta.toFixed(1)}`}
                      </span>
                    )}
                  </span>
                )}
                <div className={styles.tlTooltipArrow} />
              </p>
              <div className={`${styles.tlCpDot} ${done ? styles.tlCpDone : ''}`}>
                <Icon name={cp.icono} size={11} color={done ? 'var(--accent)' : 'var(--text-3)'} />
              </div>
              <div className={styles.tlCpLabel}>
                <p className={`${styles.tlCpTitle} ${done ? styles.tlCpTitleDone : ''}`}>{cp.corto}</p>
              </div>
            </div>
          )
        })}
      </div>
    </Card>
  )
}

// ─── Weekly goal pace ─────────────────────────────────────────────────────────
function getWeekPace(weekPoints, weekStart, laneGoals) {
  const weeklyGoal  = LANES.reduce((s, l) => s + (laneGoals[l.id] ?? 0) * 7, 0)
  const pct         = weeklyGoal > 0 ? (weekPoints / weeklyGoal) * 100 : 0
  const dayOfWeek   = daysElapsedInWeek(weekStart)
  const expectedPct = (dayOfWeek / 7) * 100
  const color = pct >= 80 ? 'var(--ok)' : pct >= 50 ? 'var(--warn)' : 'var(--danger)'
  const paceText = pct >= expectedPct ? 'Vas en ritmo' : 'Acelera el ritmo'
  return { pct, color, paceText }
}

// ─── KPI Cards ────────────────────────────────────────────────────────────────
function KpiCards({ kpi, streak, weekPoints, checkpoints, laneGoals }) {
  const week      = currentWeekNumber()
  const nextCp    = getNextCheckpoint(checkpoints, week)
  const pesoActual = kpi?.peso ?? null
  const delta     = nextCp && pesoActual != null ? pesoActual - nextCp.peso_meta : null
  const pesoSub   = delta === null
    ? 'tendencia'
    : delta <= 0
      ? `meta S${nextCp.semana} en camino ✓`
      : `faltan ${delta.toFixed(1)}kg · S${nextCp.semana}`

  const { pct: metaPct, color: metaColor, paceText } = getWeekPace(weekPoints, WEEK_START, laneGoals)

  return (
    <div className="grid-4">
      {/* Peso */}
      <Card>
        <div className={styles.kpiTop}>
          <span className={styles.kpiLabel}>Peso actual</span>
          <Icon name="scale" size={15} color="var(--lane-fisico)" />
        </div>
        <div className={styles.kpiVal}>
          <span className={`${styles.kpiNum} mono`}>{kpi?.peso ?? '—'}</span>
          <span className={styles.kpiUnit}>kg</span>
        </div>
        <div className={styles.kpiBottom}>
          <Sparkline
            data={kpi?.peso_historia ?? []}
            width={90} height={24}
            color="var(--lane-fisico)"
          />
          <span className={styles.kpiSub} style={delta !== null && delta > 0 ? { color: 'var(--warn)' } : undefined}>{pesoSub}</span>
        </div>
      </Card>

      {/* Meta semanal */}
      <Card>
        <div className={styles.kpiTop}>
          <span className={styles.kpiLabel}>Meta semanal</span>
          <Icon name="target" size={15} color={metaColor} />
        </div>
        <div className={styles.kpiVal}>
          <span className={`${styles.kpiNum} mono`} style={{ color: metaColor }}>{Math.round(metaPct)}</span>
          <span className={styles.kpiUnit}>%</span>
        </div>
        <div className={styles.kpiBottom} style={{ flexDirection: 'column', alignItems: 'stretch', gap: 6 }}>
          <div className={styles.metaTrack}>
            <div className={styles.metaMarker} />
            <div className={styles.metaFill} style={{ width: `${Math.min(100, metaPct)}%`, background: metaColor }} />
          </div>
          <span className={styles.kpiSub} style={{ color: metaColor }}>{paceText}</span>
        </div>
      </Card>

      {/* Racha */}
      <Card>
        <div className={styles.kpiTop}>
          <span className={styles.kpiLabel}>Racha de registro</span>
          <Icon name="flame" size={15} color="var(--lane-habitos)" />
        </div>
        <div className={styles.kpiVal}>
          <span className={`${styles.kpiNum} mono`}>{streak}</span>
          <span className={styles.kpiUnit}>días</span>
        </div>
        <div className={styles.streakBars}>
          {Array.from({ length: 14 }).map((_, i) => (
            <div
              key={i}
              className={styles.streakBar}
              style={{
                background: i < streak ? 'var(--lane-habitos)' : 'var(--surface-3)',
                opacity:    i < streak ? 0.4 + (i / Math.max(streak, 1)) * 0.6 : 1,
              }}
            />
          ))}
        </div>
      </Card>

      {/* Pasos */}
      <Card>
        <div className={styles.kpiTop}>
          <span className={styles.kpiLabel}>Pasos hoy</span>
          <Icon name="footprints" size={15} color="var(--lane-fisico)" />
        </div>
        <div className={styles.kpiVal}>
          <span className={`${styles.kpiNum} mono`}>{kpi?.pasos?.toLocaleString() ?? '—'}</span>
        </div>
        <div className={styles.kpiBottom} style={{ flexDirection: 'column', alignItems: 'stretch', gap: 6 }}>
          <ProgressBar value={kpi?.pasos ?? 0} max={10000} color="var(--lane-fisico)" />
          <span className={styles.kpiSub}>
            {kpi?.pasos != null
              ? kpi.pasos >= 10000
                ? `${Math.round((kpi.pasos / 10000) * 100)}% · meta alcanzada`
                : `${Math.round((kpi.pasos / 10000) * 100)}% · faltan ${(10000 - kpi.pasos).toLocaleString()}`
              : 'sin registro hoy'}
          </span>
        </div>
      </Card>
    </div>
  )
}

// ─── Week Glance ──────────────────────────────────────────────────────────────
function WeekGlance({ latest, user, onScreen }) {
  const [selected,setSelected] = useState(null)
  const days = useMemo(() => {
    const userRows = (Array.isArray(latest) ? latest : []).filter((r) => r.Usuario === user)
    const today = TODAY

    return DAY_LABELS.map((label, i) => {
      const d = new Date(WEEK_START+"T12:00:00Z")
      d.setUTCDate(d.getUTCDate() + i)
      const dateStr = d.toISOString().split('T')[0]
      const dayRows = userRows.filter((r) => String(r.Fecha) === dateStr)

      const lanesDone = {}
      for (const r of dayRows) {
        const hab = (r.Hábito || r.Habito || '').toLowerCase()
        if (MEASUREMENT_HABITS.has(hab)) continue
        const lane = HABIT_LANE[hab]
        if (lane) lanesDone[lane] = true
      }

      return {
        label,
        date: d.toLocaleDateString('es-MX', { day: 'numeric', month: 'short' }),
        dateStr, dayRows,
        today: dateStr === today,
        future: dateStr > today,
        lanes: lanesDone,
      }
    })
  }, [latest, user])

  return (
    <Card>
      <CardHeader title="Semana en un vistazo" subtitle={`${WEEK_START} – ${WEEK_END}`} />
      <div className={styles.weekGrid}>
        {days.map((day, i) => {
          const total = Object.keys(day.lanes).length
          return (
            <div
              key={i} role={onScreen ? 'button' : undefined} tabIndex={onScreen && !day.future ? 0 : undefined}
              aria-disabled={onScreen && day.future || undefined} aria-pressed={onScreen ? selected===i : undefined}
              onClick={() => {if (onScreen && !day.future) setSelected(selected===i ? null : i)}}
              onKeyDown={e=>{if (onScreen && ['Enter',' '].includes(e.key)) {e.preventDefault(); e.currentTarget.click()}}}
              className={`${styles.weekDay} ${day.today ? styles.weekDayToday : ''} ${day.future ? styles.weekDayFuture : ''}`}
            >
              {day.today && <span className={`${styles.weekHoy} mono`}>HOY</span>}
              <span className={`${styles.weekDayLabel} display`}>{day.label}</span>
              <span className={`${styles.weekDayDate} mono`}>{day.date}</span>
              <div className={styles.weekLanes}>
                {LANES.map((lane) => (
                  <div
                    key={lane.id}
                    className={styles.weekLaneBar}
                    style={{
                      background: day.lanes[lane.id] ? lane.color : 'var(--surface-3)',
                      opacity: day.future ? 0.25 : 1,
                    }}
                  />
                ))}
              </div>
              <span className={`${styles.weekCount} mono`}>{day.future ? '·' : `${total}/4`}</span>
            </div>
          )
        })}
      </div>
      {selected!=null && <section className={styles.dayDetail}>
        <CardHeader title={days[selected].label+' · '+days[selected].date}
          action={<button onClick={()=>onScreen('registro',days[selected].dateStr)}><Icon name="edit" size={14}/> Editar registro</button>}/>
        <div>{days[selected].dayRows.length ? days[selected].dayRows.map((r,i)=>
          <span key={i}>{r.Hábito || r.Habito} <b className="mono">{r.Valor ?? r['Valor (L)']}</b></span>) : 'Sin registros todavía'}</div>
      </section>}
    </Card>
  )
}

// ─── Lane Summary ─────────────────────────────────────────────────────────────
function LaneSummary({ lanePoints, laneGoals }) {
  const dayOfWeek = daysElapsedInWeek(WEEK_START)
  const ranked = LANES
    .map((lane) => {
      const pts        = lanePoints[lane.id] || 0
      const dailyMax    = laneGoals[lane.id] ?? 0
      const goal        = dailyMax * 7
      const goalToDate  = dailyMax * dayOfWeek
      const pct         = goalToDate > 0 ? (pts / goalToDate) * 100 : 0
      return { lane, pts, goal, goalToDate, pct, tier: getComplianceTier(pct) }
    })
    .sort((a, b) => b.pct - a.pct)

  return (
    <Card>
      <CardHeader title="Resumen de carriles" subtitle="Tu desempeño semanal" />
      <div className={styles.laneList}>
        {ranked.map(({ lane, pts, goalToDate, pct, tier }) => (
          <div key={lane.id} className={styles.laneRow}>
            <Ring value={pts} max={goalToDate} color={lane.color} size={48} label={pts} />
            <div className={styles.laneInfo}>
              <div className={styles.laneInfoTop}>
                <div className={styles.laneName}>
                  <Icon name={lane.icon} size={14} color={lane.color} />
                  <span>{lane.label}</span>
                  <span className={styles.laneEn}>{lane.en}</span>
                </div>
                <div className={styles.laneTierWrap}>
                  <span className={`${styles.laneTierPct} mono`} style={{ color: tier.color }}>{Math.round(pct)}%</span>
                  <span
                    className={styles.laneTierBadge}
                    style={{ color: tier.color, borderColor: tier.color, background: `color-mix(in srgb, ${tier.color} 14%, transparent)` }}
                    title={tier.label}
                    aria-label={tier.label}
                  >
                    <Icon name={tier.icon} size={12} strokeWidth={2.25} />
                  </span>
                </div>
              </div>
              <p className={styles.laneDesc}>{lane.weeklyTarget}</p>
              <ProgressBar value={pts} max={goalToDate} color={lane.color} />
            </div>
          </div>
        ))}
      </div>
    </Card>
  )
}

// ─── Leaderboard ──────────────────────────────────────────────────────────────
function Leaderboard({ ranking, user, subtitle, children }) {
  const list = Array.isArray(ranking) ? ranking : []

  return (
    <Card>
      <CardHeader title={subtitle ? 'Clasificación' : 'Leaderboard'} subtitle={subtitle || 'Ranking semanal'} />
      {children}
      {list.length === 0 ? (
        <p className="text-3" style={{ textAlign: 'center', padding: '24px 0' }}>Sin datos</p>
      ) : (
        <div className={styles.lbList}>
          {list.map((entry) => {
            const globalRank = list.indexOf(entry) + 1
            const isMe       = entry.usuario === user
            const userObj    = USERS.find((u) => u.id === entry.usuario)
            const podium     = globalRank <= 3

            return (
              <div key={entry.usuario} className={`${styles.lbRow} ${isMe ? styles.lbRowMe : ''}`}>
                <span className={`${styles.lbRank} mono ${podium ? styles.lbRankPodium : ''}`}>
                  {globalRank}
                </span>
                <Avatar
                  initials={userObj?.initials ?? entry.usuario.slice(0, 2).toUpperCase()}
                  size={32}
                  accent={isMe ? 'var(--accent)' : undefined}
                />
                <div className={styles.lbName}>
                  <span>
                    {userObj?.label ?? entry.usuario}
                    {isMe && <span className={styles.lbMe}>· TÚ</span>}
                  </span>
                  <div className={styles.lbLaneBars}>
                    {LANES.map((l) => (
                      <div key={l.id} className={styles.lbLaneBar} style={{ background: l.color }} />
                    ))}
                  </div>
                </div>
                <div className={styles.lbPts}>
                  <span className={`${styles.lbPtsNum} mono`}>{Number(entry.puntos).toLocaleString()}</span>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </Card>
  )
}

// ─── Alerts ───────────────────────────────────────────────────────────────────
function buildAlerts(latest, kpi, streak, user) {
  const alerts = []
  const rows   = (Array.isArray(latest) ? latest : []).filter((r) => r.Usuario === user)

  // Steps alert
  const stepRows = rows
    .filter((r) => (r.Hábito || '').toLowerCase() === 'pasos')
    .sort((a, b) => String(b.Fecha).localeCompare(String(a.Fecha)))
    .slice(0, 3)
  const lowSteps = stepRows.filter((r) => Number(r.Valor) < 8000).length
  if (lowSteps >= 2) {
    alerts.push({
      id: 'steps', severity: 'warn', icon: 'footprints',
      title: '¡Hey! Te faltan pasos',
      body:  `Llevas ${lowSteps} días con menos de 8,000 pasos. Una caminata después de cenar y lo cierras.`,
      action: 'Ir a Registro',
    })
  }

  // Water alert
  const waterRows = rows
    .filter((r) => (r.Hábito || '').toLowerCase() === 'agua')
    .sort((a, b) => String(b.Fecha).localeCompare(String(a.Fecha)))
  if (waterRows.length > 0 && Number(waterRows[0].Valor) < 2) {
    alerts.push({
      id: 'water', severity: 'info', icon: 'droplet',
      title: 'Hidratación baja',
      body:  `Registraste ${waterRows[0].Valor}L ayer. El objetivo es ≥ 2L diarios.`,
      action: 'Registrar agua',
    })
  }

  // Streak celebration
  if (streak >= 7) {
    alerts.push({
      id: 'streak', severity: 'ok', icon: 'flame',
      title: `¡Racha de ${streak} días!`,
      body:  'Tus hábitos van sólidos. Sigue así.',
      action: 'Ver logros',
    })
  }

  return alerts
}

// ─── Main screen ──────────────────────────────────────────────────────────────
const ALERT_NAV = {
  'ir a registro':  { screen: 'registro' },
  'registrar agua': { screen: 'registro' },
  'ver logros':     { screen: 'mas', tab: 'logros' },
}

export function Inicio({ user, onScreen, competition: Competition, agenda: Agenda }) {
  const { data: ranking }      = useRanking('semanal', 10)
  const { data: latest }       = useLatest(200, user)
  const { data: points }       = usePoints(user, WEEK_START, TODAY)
  const { data: retos }        = useRetos(user)
  const { data: kpi }          = useKpi(user)
  const { data: checkpoints }  = useCheckpoints(import.meta.env.MODE==='fitquest'?null:user)
  const hard75                 = useHard75(user)

  const [dismissedAlerts, setDismissedAlerts] = useState([])

  const userProfile = USER_PROFILES[user] || Object.values(USER_PROFILES)[0]
  const laneGoals   = userProfile?.laneGoals || DEFAULT_LANE_GOALS

  // Weekly points per lane
  const { lanePoints, weeklyTotal } = useMemo(() => {
    const lane = {}
    let total  = 0
    const userSeries = points?.series?.[user] || {}
    for (const [habito, entries] of Object.entries(userSeries)) {
      const code=habito.toLowerCase()
      const laneId = HABIT_LANE[code] || (Agenda && (code.startsWith('custom-') || code==='foto')?'habitos':
        Agenda && ['sesiones','sesion_exterior'].includes(code)?'fisico':Agenda && code==='sin_azucar'?'nutricion':null)
      if (!laneId) continue
      const sum = (entries || []).reduce((s, e) => s + (e.puntos || 0), 0)
      lane[laneId] = (lane[laneId] || 0) + sum
      total += sum
    }
    return { lanePoints: lane, weeklyTotal: Math.round(total) }
  }, [points, user, Agenda])

  // Streak — only days where at least one habit has Cumplido == 1
  const streak = useMemo(() => {
    if (!Array.isArray(latest)) return 0
    const userEntries = latest.filter((r) => r.Usuario === user && Number(r.Cumplido) === 1)
    const days = [...new Set(userEntries.map((r) => String(r.Fecha)))].sort().reverse()
    let count = 0
    let cur   = new Date()
    for (const d of days) {
      const diff = Math.round((cur - new Date(d)) / 86_400_000)
      if (diff > 1) break
      count++
      cur = new Date(d)
    }
    return count
  }, [latest, user])

  const alerts       = useMemo(() => buildAlerts(latest, kpi, streak, user), [latest, kpi, streak, user])
  const visibleAlerts = alerts.filter((a) => !dismissedAlerts.includes(a.id))
  const retosList    = Array.isArray(retos) ? retos : []
  const cpList       = Array.isArray(checkpoints) ? checkpoints : []

  return (
    <div className={styles.page}>
      {/* 1. Timeline */}
      {Agenda ? <Agenda user={user} onScreen={onScreen} Timeline={ChallengeTimeline}/> :
        <ChallengeTimeline checkpoints={cpList} pesoActual={kpi?.peso ?? null} />}

      {hard75.active && <Hard75Strip state={hard75.state} error={hard75.error} onClick={() => onScreen?.('mas', Competition ? 'hard75' : 'retos')} />}

      {/* 2. KPI Cards */}
      <KpiCards kpi={kpi} streak={streak} weekPoints={weeklyTotal} checkpoints={cpList} laneGoals={laneGoals} />

      {/* 3. Alerts */}
      {visibleAlerts.length > 0 && (
        <div className={styles.section}>
          <p className={styles.sectionTitle}>Alertas del coach</p>
          <div className={styles.alertsList}>
            {visibleAlerts.map((a) => (
              <AlertRow
                key={a.id}
                alert={a}
                onDismiss={(id) => setDismissedAlerts((prev) => [...prev, id])}
                onAction={(alert) => {
                  const nav = ALERT_NAV[(alert.action || '').toLowerCase()]
                  if (nav && onScreen) onScreen(nav.screen, nav.tab)
                }}
              />
            ))}
          </div>
        </div>
      )}

      {/* 4. Lane summary + Leaderboard */}
      <div className={styles.mid}>
        <LaneSummary lanePoints={lanePoints} laneGoals={laneGoals} />
        {Competition ? <Competition user={user} Board={Leaderboard} weekly={ranking} /> : <Leaderboard ranking={ranking} user={user} />}
      </div>

      {/* 5. Week glance */}
      <WeekGlance latest={latest} user={user} onScreen={Agenda && onScreen} />

      {/* 6. Active retos */}
      {retosList.length > 0 && (
        <Card>
          <CardHeader title="Retos activos" subtitle={`${retosList.length} en curso`} />
          <div className={styles.retosList}>
            {retosList.map((r, i) => (
              <div key={r.id || i} className={styles.retoRow}>
                <div className={styles.retoIcon}>
                  <Icon name={r.icono || 'target'} size={18} color="var(--accent)" />
                </div>
                <div className={styles.retoInfo}>
                  <p className={styles.retoName}>{r.nombre || r.id}</p>
                  <p className={styles.retoDesc}>{r.descripcion}</p>
                </div>
                <div className={styles.retoBadge}>
                  <span className={`${styles.retoPts} mono`}>{r.puntos} pts</span>
                  {r.dias_restantes != null && (
                    <span className={`${styles.retoDays} mono`}>{r.dias_restantes}</span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  )
}
