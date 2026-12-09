import { createRoot } from 'react-dom/client'
import Router from './Router.tsx'
import './index.css'

const root: HTMLElement = document.getElementById("root")!;

createRoot(root).render(
  <Router/>
);