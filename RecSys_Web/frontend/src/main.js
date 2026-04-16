import { createApp } from 'vue'
import './style.css'
import App from './App.vue'
import ElementPlus, { ElMessage, ElMessageBox } from 'element-plus'
import 'element-plus/dist/index.css'
import { uiLang, translateUiText } from './ui_i18n'

function tr(text) {
  if (typeof text !== 'string') return text
  return translateUiText(text, uiLang.value, { allowFragments: true })
}

function normalizeBoxOptions(options) {
  if (!options || typeof options !== 'object') return options
  const next = { ...options }
  if (typeof next.confirmButtonText === 'string') next.confirmButtonText = tr(next.confirmButtonText)
  if (typeof next.cancelButtonText === 'string') next.cancelButtonText = tr(next.cancelButtonText)
  if (typeof next.inputPlaceholder === 'string') next.inputPlaceholder = tr(next.inputPlaceholder)
  if (typeof next.inputErrorMessage === 'string') next.inputErrorMessage = tr(next.inputErrorMessage)
  return next
}

function patchElMessage() {
  for (const level of ['success', 'warning', 'info', 'error']) {
    const raw = ElMessage[level]
    if (typeof raw !== 'function') continue
    ElMessage[level] = function patchedElMessage(payload, ...rest) {
      if (typeof payload === 'string') {
        return raw.call(this, tr(payload), ...rest)
      }
      if (payload && typeof payload === 'object') {
        const next = { ...payload }
        if (typeof next.message === 'string') next.message = tr(next.message)
        return raw.call(this, next, ...rest)
      }
      return raw.call(this, payload, ...rest)
    }
  }
}

function patchElMessageBox() {
  for (const fnName of ['confirm', 'alert', 'prompt']) {
    const raw = ElMessageBox[fnName]
    if (typeof raw !== 'function') continue
    ElMessageBox[fnName] = function patchedMessageBox(message, title, options = {}, ...rest) {
      return raw.call(this, tr(message), tr(title), normalizeBoxOptions(options), ...rest)
    }
  }
}

patchElMessage()
patchElMessageBox()

const app = createApp(App)
app.use(ElementPlus)
app.mount('#app')
