import { createApp } from 'vue'
import './style.css'
import App from './App.vue'
import Home from './Home.vue'
import Login from './Login.vue'
import BumbleVue from '@cjdevstudios/bumblevue/config';
import Aura from '@cjdevstudios/bumbleuix-themes/aura';
import '@cjdevstudios/bumbleicons/bumbleicons.css';
import { createWebHistory, createRouter } from 'vue-router'

const routes = [
    { path: '/', component: Home },
    { path: '/login', component: Login },
]

export const router = createRouter({
    history: createWebHistory(),
    routes,
})

const app = createApp(App);
app.use(BumbleVue, {
    theme: {
        preset: Aura
    }
});
app.use(router);
app.mount('#app')
