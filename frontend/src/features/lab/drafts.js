// El navegador nunca persiste las mediciones en disco.
export const drafts = new Map()
if (typeof window !== 'undefined') {
  window.addEventListener('beforeunload', (event) => {
    if (!drafts.size) return
    event.preventDefault()
    event.returnValue = true
  })
}

export function changeDraft(snapshot, prior, code, value) {
  const changes = { ...prior?.changes, [code]: value }
  const previous=snapshot.values[code] ?? (['extra','overrides','custom','body'].includes(code)?{}:null)
  if (JSON.stringify(previous) === JSON.stringify(value)) delete changes[code]
  const keys = Object.keys(changes)
  if (!keys.length) return null
  const original = Object.fromEntries(keys.map(k=>[k, snapshot.values[k] ?? null]))
  return { version: snapshot.version, changes, original }
}

// Solo se pueden recuperar campos independientes que nadie ha cambiado en el servidor.
export function recoverDraft(snapshot, draft) {
  const independent = ['pasos','agua','peso','cintura','mood','alimentacion','sin_azucar','siesta']
  const keys = Object.keys(draft.changes)
  if (!keys.every(k => independent.includes(k) && draft.original[k] === (snapshot.values[k] ?? null))) return null
  return { ...draft, version:snapshot.version }
}

export function localDay(now = new Date()) {
  return new Intl.DateTimeFormat('sv-SE', { timeZone: 'America/Mexico_City' }).format(now)
}
