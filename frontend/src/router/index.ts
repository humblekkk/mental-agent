import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/userStore'
import LoginView from '../views/LoginView.vue'
import ChatView from '../views/ChatView.vue'
import MemoryView from '../views/MemoryView.vue'
import GrowthView from '../views/GrowthView.vue'
import SettingsView from '../views/SettingsView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/login' },
    { path: '/login', component: LoginView, meta: { guest: true } },
    { path: '/chat', component: ChatView, meta: { requiresAuth: true } },
    { path: '/memory', component: MemoryView, meta: { requiresAuth: true } },
    { path: '/growth', component: GrowthView, meta: { requiresAuth: true } },
    { path: '/settings', component: SettingsView, meta: { requiresAuth: true } },
    {
      path: '/:pathMatch(.*)*',
      name: 'NotFound',
      component: () => import('../views/NotFoundView.vue'),
    },
  ],
})

router.beforeEach((to, _from) => {
  const userStore = useUserStore()

  // Init session from localStorage on first navigation
  if (!userStore.isLoggedIn) {
    userStore.initFromStorage()
  }

  // Allow guest routes (login)
  if (to.meta.guest) {
    return true
  }

  // Protected routes require auth
  if (to.meta.requiresAuth && !userStore.isLoggedIn) {
    return '/login'
  }

  return true
})

export default router
