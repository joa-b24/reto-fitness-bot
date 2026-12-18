import { readFileSync } from 'node:fs'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Las cuentas de 1.0 y las muestras locales no deben llegar al navegador.
export default defineConfig({
  publicDir: false,
  build: {outDir:'../static/release', emptyOutDir:true},
  plugins: [{
    name: 'fitquest-release',
    enforce: 'pre',
    transformIndexHtml: {
      order:'pre',
      handler(html) {
        if (!html.includes('/src/main.jsx')) throw Error('Revisar entrada de FitQuest')
        return html.replace('/src/main.jsx','/src/devAuth.jsx')
          .replace('lang="en"', 'lang="es" data-lab="production"')
          .replace('<title>frontend', '<title>FitQuest')
          .replace(/<link rel="icon".*?>/, '')
      },
    },
    load(id) {
      if (id.endsWith('/config/userProfiles.json')) return '{}'
      if (id.endsWith('/features/lab/examples.js')) return 'export const previewExamples = undefined'
      if (id.endsWith('/lib/cloudinary.js'))
        return "export const cloudinaryReady=false; export function uploadToCloudinary(){throw Error('Carga no disponible')}"
      if (id.endsWith('/lib/constants.js')) {
        const file = readFileSync(id,'utf8')
        const start = file.indexOf('export const DEFAULT_LANE_GOALS')
        if (start < 0) throw Error('Revisar constantes compartidas')
        const today = "new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Mexico_City'})"
        return 'export const USERS = [];\n' + file.slice(start)
          .replace("new Date().toISOString().split('T')[0]", today+'.format(new Date())')
          .replace("const d = new Date(date)", "const d = new Date("+today+".format(date)+'T12:00:00')")
      }
    },
  }, react()],
})
