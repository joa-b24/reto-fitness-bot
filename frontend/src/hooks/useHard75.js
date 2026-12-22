import { useMemo } from 'react'
import useSWR from 'swr'
import { fetcher } from '../lib/api'
import { computeHard75 } from '../lib/hard75'
import USER_PROFILES from '../config/userProfiles.json'

export const HARD75_KEY_PREFIX = '/api/hard75'

// Returns { active: false } for users who are not doing the sub-challenge.
export function useHard75(user = '') {
  const profile = USER_PROFILES[user]
  const lab = ['local','supabase','production'].includes(document.documentElement.dataset.lab)
  const fallback = profile?.hard75
  const { data, error } = useSWR(
    user && (lab || fallback?.activo) ?
      HARD75_KEY_PREFIX+'?user='+encodeURIComponent(user)+'&start='+(fallback?.inicio || '') : null,
    fetcher, {refreshInterval:60_000,dedupingInterval:30000,revalidateOnFocus:false}
  )
  const h = data?.config ?? fallback
  const active = !!h?.activo
  const cfg = useMemo(() => active ? {
    inicio: h.inicio,
    aguaMin: h.aguaMin ?? 3.8,
    lecturaMin: h.lecturaMin ?? 20,
    graciaHora: h.graciaHora ?? 12,
    calorias: h.calorias ?? profile?.macroTargets?.calorias,
    proteina: h.proteina ?? profile?.macroTargets?.proteina,
  } : null, [active,h,profile])

  const state = useMemo(
    () => (active && data?.days ? computeHard75({ days: data.days, today: data.today, hour: data.hour, cfg }) : null),
    [active, data, cfg]
  )

  return { active, cfg, config:data?.config, days: data?.days || {}, state, error: active && !state ? error : null }
}
