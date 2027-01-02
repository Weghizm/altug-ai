import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import './reloadOnUpdate'
import App from './App.jsx'
import { loadLanguage, savedLanguage } from './i18nRuntime'

const render = (lang) => createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App initialLang={lang} />
  </StrictMode>,
)

const lang = savedLanguage()
// Sözlük indirilemezse site Türkçe açılır.
loadLanguage(lang).then(() => render(lang), () => render('tr'))
