import test from 'node:test'
import assert from 'node:assert/strict'
import { addDays, computeHard75, evalDay, mergeDay } from '../frontend/src/lib/hard75.js'

const inicio = '2026-10-01'
const cfg = { inicio, graciaHora: 12, aguaMin: 3, calorias: 10, proteina: 5, lecturaMin: 10 }
const done = { sesiones: 2, sesion_exterior: 1, agua: 3, foto: 1, calorias: 10,
  proteina: 5, sin_azucar: 1, lectura: 10 }
const date = n => addDays(inicio, n)
const state = (days, n, hour = 12) => computeHard75({ days, today: date(n), cfg, hour })

test('límites, exterior y ausencia de verificación de duración', () => {
  assert.ok(Object.values(evalDay(done, cfg)).every(Boolean))
  assert.equal(evalDay({...done, sesion_exterior: 0}, cfg).sesiones, false)
  assert.equal(evalDay({...done, calorias: 11}, cfg).dieta, false)
  assert.equal(mergeDay(done, {agua: 1}).agua, 3)
})

test('gracia, reinicio y corrección histórica', () => {
  const days = { [inicio]: done, [date(2)]: done }
  assert.equal(state(days, 2, 11).ayer.status, 'pending')
  const after = state(days, 2)
  assert.equal(after.ayer, null)
  assert.equal(after.dia, 1)
  assert.equal(after.intentos, 2)
  const fixed = state({...days, [date(1)]: done}, 2)
  assert.equal(fixed.dia, 3)
  assert.equal(fixed.intentos, 1)
})

test('75 días completos y conservación al terminar', () => {
  const days = Object.fromEntries(Array.from({length: 75}, (_, i) => [date(i), done]))
  assert.equal(state(days, 73).completado, false)
  assert.equal(state(days, 74).completado, true)
  assert.equal(state(days, 76).mejor, 75)
  assert.equal(state(days, 76).dia, 75)
})
