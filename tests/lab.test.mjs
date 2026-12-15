import test from 'node:test'
import {rollingWeek,compareLabs,nextDayActivity} from '../frontend/src/features/profile/analysis.js'
import assert from 'node:assert/strict'
import { mealPreview, weeklyNeeds, dayTotals, warnings, offset } from '../frontend/src/features/nutrition/planner.js'
import { changeDraft, recoverDraft, localDay } from '../frontend/src/features/lab/drafts.js'

test('Agrupa compras, mantiene suficiencia y resuelve semana vacía',()=>{
  const inventory = [{id:'a',amount:50},{id:'b',amount:5}]
  const recipes = [{id:'m',parts:[{id:'a',amount:30},{id:'b',amount:1}]}]
  assert.deepEqual(weeklyNeeds({inventory,recipes,planned:[]}),[])
  const planned = [{recipe_id:'m'},{recipe_id:'m'}]
  const rows = weeklyNeeds({inventory,recipes,planned})
  assert.deepEqual(rows.map(r=>[r.required,r.missing]),[[60,10],[2,0]])
  assert.equal(inventory[0].amount,50)
})

test('Totales por receta redondeada y advertencias originales',()=>{
  const meal = {macros:{energy:260,protein:23,carbs:30,fat:3}}
  const t = dayTotals([meal,meal])
  assert.deepEqual(t,{energy:520,protein:46,carbs:60,fat:6})
  assert.equal(warnings(t,{energy:[520,600],protein:[50,55],fat:[7,9]}).length,2)
  assert.equal(offset('2026-12-28',7),'2027-01-04')
})

test('Cambios parciales separan cero, ausencia, descarte y versión',()=>{
  const row = {values:{pasos:12},version:'original'}
  const draft = changeDraft(row,null,'pasos',0)
  const more = changeDraft(row,draft,'agua',1)
  assert.equal(more.version,'original')
  assert.deepEqual(more.changes,{pasos:0,agua:1})
  assert.deepEqual(changeDraft(row,null,'pasos',null).changes,{pasos:null})
  assert.equal(changeDraft(row,draft,'pasos',12),null)
  assert.equal(row.values.pasos,12)
  assert.match(localDay(),/^\d{4}-\d{2}-\d{2}$/)
})

test('Vista previa de consumo conserva la receta histórica y diferencia cero de ausencia',()=>{
  const day='2026-01-01'
  const snapshot={id:'a',macros:{energy:10,protein:1,carbs:0,fat:0}}
  const menu={slots:[{id:'1'},{id:'2'}],planned:[],eaten:[{day,slot_id:'1',snapshot}],
    recipes:[{...snapshot,macros:{...snapshot.macros,energy:12}}]}
  assert.deepEqual(mealPreview(menu,day,{slots:{2:'marked'},extra:{energy:5}}).derived,
    {comidas:2,calorias:15,proteina:1})
  assert.deepEqual(mealPreview(menu,day,{slots:{1:null},extra:{protein:0}}).derived,
    {comidas:0,calorias:null,proteina:0})
})

test('Corregir un total respeta un cero, los extras y el resto del cálculo',()=>{
  const recipe={id:'a',macros:{energy:300,protein:20,carbs:18,fat:12}}
  const menu={slots:[{id:'1'}],recipes:[recipe],planned:[],eaten:[]}
  const input={slots:{1:'a'},extra:{energy:30,protein:2},overrides:{energy:0}}
  const preview=mealPreview(menu,'2026-01-01',input)
  assert.deepEqual(preview.derived,{comidas:1,calorias:0,proteina:22})
  assert.equal(preview.calculated.energy,330)
  assert.equal(mealPreview(menu,'2026-01-01',{...input,overrides:{}}).derived.calorias,330)
})

test('Restaurar los totales automáticos retira la corrección del borrador',()=>{
  const snapshot={values:{},version:null}
  const draft=changeDraft(snapshot,null,'overrides',{energy:100})
  assert.equal(changeDraft(snapshot,draft,'overrides',{}),null)
})

test('Perfil calcula la media por fecha, incluye cero y omite huecos',()=>{
  const rows=[{day:'2026-12-01',value:8},{day:'2026-12-07',value:0},{day:'2026-12-08',value:6}]
  assert.deepEqual(rollingWeek(rows).map(x=>x.value),[8,4,3])
  assert.equal(rows[2].value,6)
})
test('Perfil compara solo mediciones de fechas distintas con nombre y unidad compatibles',()=>{
  const data=['g','kg','g'].map((unit,i)=>({day:'2026-12-0'+(i+1),details:{labs:[{name:'Test',unit,value:i}]}}))
  const rows=compareLabs(data)
  assert.equal(rows[1].prior,undefined)
  assert.deepEqual(rows[2].prior,{day:'2026-12-01',value:0})
})
test('Descanso y movimiento se unen solo en días consecutivos',()=>{
  const sleep=[{day:'2026-12-31',value:7},{day:'2027-01-01',value:8}]
  const work=[{day:'2027-01-01',value:40},{day:'2027-01-03',value:30}]
  assert.deepEqual(nextDayActivity(sleep,work),[{day:'2027-01-01',sleep:7,minutes:40}])
})

test('Un borrador solo se recupera si los campos independientes siguen intactos',()=>{
  const initial = {values:{pasos:150},version:'a'}
  const next = {values:{pasos:150,agua:2},version:'b'}
  const draft = changeDraft(initial,null,'pasos',200)
  assert.deepEqual(recoverDraft(next,draft),{...draft,version:'b'})
  assert.equal(recoverDraft({...next,values:{pasos:300}},draft),null)
  assert.equal(recoverDraft(next,changeDraft(initial,draft,'agua',1)),null)
  assert.equal(recoverDraft(next,changeDraft(initial,null,'slots',{cena:'marked'})),null)
  assert.equal(draft.version,'a')
})

test('Fecha de Registro en el límite de medianoche de México',()=>{
  assert.equal(localDay(new Date('2027-01-01T05:59:59Z')),'2026-12-31')
  assert.equal(localDay(new Date('2027-01-01T06:00:00Z')),'2027-01-01')
})
