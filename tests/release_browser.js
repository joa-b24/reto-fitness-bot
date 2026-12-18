// Solo se inyecta en una copia temporal del cliente durante la prueba.
async function smoke() {
  const pause = () => new Promise(resolve=>setTimeout(resolve,100))
  const body = document.body
  const button = text => [...document.querySelectorAll('button')].find(el=>el.innerText.trim()===text && el.offsetWidth)
  const wait = async (name,check) => {
    body.dataset.step=name
    for(let i=0;i<90;i++) {
      if(check()) return
      await pause()
    }
    throw Error(name)
  }
  await wait('login',()=>document.querySelector('[name=account]'))
  document.querySelector('[name=account]').value='alias1'
  document.querySelector('[name=password]').value='fixture'
  button('Entrar').click()
  for(const label of ['Inicio','Registro','Visión','Plan','Nutrición','Objetivos','Perfil','Más']) {
    await wait(label,()=>button(label))
    button(label).click()
    for(let i=0;i<12;i++) await pause()
    if(!body.innerText || /fictici|ensayo|fitquest-dev|Laboratorio local|demo1|Google Sheet|Ejemplo fijo|Cuenta de prueba/i.test(body.innerText))
      throw Error('Revisar interfaz')
  }
  body.dataset.step='RELEASE_PASS'
}
window.addEventListener('load',smoke)
