// Adaptación de dayTotals, getWarnings y weeklyNeeds del planificador original.
export const nutrients = { energy:'Calorías', protein:'Proteína', carbs:'Carbohidratos', fat:'Grasas' }
export const categories = {fuertes:'Comidas fuertes', ligeras:'Comidas ligeras', snacks:'Snacks', shakes:'Batidos', ensaladas:'Ensaladas'}

export function offset(date, days) {
  const value = new Date(date + 'T12:00:00Z')
  value.setUTCDate(value.getUTCDate()+days)
  return value.toISOString().slice(0,10)
}

export function weeklyNeeds({recipes,inventory,planned}) {
  const amounts = new Map()
  for (const item of planned) {
    const meal = recipes.find(recipe => recipe.id === item.recipe_id)
    for (const {id,amount} of meal?.parts || []) amounts.set(id, (amounts.get(id)||0)+amount)
  }
  return inventory.filter(item => amounts.has(item.id)).map(item => {
    const required = Number(amounts.get(item.id).toFixed(4))
    return {...item,required,missing:Math.max(0, Number((required-item.amount).toFixed(4)))}
  })
}

export function dayTotals(meals) {
  return Object.fromEntries(Object.keys(nutrients).map(key => [key,meals.reduce((total,m) => total+m.macros[key],0)]))
}

export function warnings(t, ranges) {
  const notes = []
  if (t.protein < ranges.protein[0]) notes.push('Proteína baja')
  if (t.energy < ranges.energy[0] || t.energy > ranges.energy[1]) notes.push('Calorías fuera de rango')
  if (t.fat < ranges.fat[0] || t.fat > ranges.fat[1]) notes.push('Grasas fuera de rango')
  return notes
}

// Misma selección para tarjetas, totales y vista previa antes de guardar.
export function mealPreview(menu,day,values) {
  const selected=values.slots || {}
  const cards=menu.slots.map(slot=>{
    const same=row=>row.day===day && row.slot_id===slot.id
    const planned=menu.recipes.find(r=>r.id===menu.planned.find(same)?.recipe_id)
    const saved=menu.eaten.find(same)?.snapshot
    const id=Object.hasOwn(selected,slot.id)?selected[slot.id]:saved?saved.id || 'marked':null
    const recipe=id && id!=='marked' ? (id===saved?.id?saved:menu.recipes.find(r=>r.id===id)) : null
    return {slot,planned,recipe,id,saved}
  })
  const recipes=cards.filter(c=>c.recipe).map(c=>c.recipe)
  const count=cards.filter(c=>c.id).length
  const extra=values.extra || {}
  const overrides=values.overrides || {}
  const totals=dayTotals(recipes)
  const calculated={}
  const effective={}
  for (const key of Object.keys(nutrients)) {
    calculated[key]=recipes.length || key in extra ? +(totals[key]+(extra[key]??0)).toFixed(3) : null
    effective[key]=overrides[key] ?? calculated[key]
  }
  const derived={comidas:count,calorias:effective.energy,proteina:effective.protein}
  return {cards,selected,count,extra,calculated,effective,overrides,derived}
}
