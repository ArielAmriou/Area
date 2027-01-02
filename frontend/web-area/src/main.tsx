import { createRoot } from 'react-dom/client'
import './i18n'
import Router from './Router.tsx'
import './index.css'

const root: HTMLElement = document.getElementById("root")!;

createRoot(root).render(
  <Router/>
);