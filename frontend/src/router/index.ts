import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/login/LoginView.vue'),
      meta: { title: '登录', requiresAuth: false },
    },
    {
      path: '/',
      component: () => import('@/layouts/MainLayout.vue'),
      meta: { requiresAuth: true },
      redirect: '/process',
      children: [
        // 后端暂未提供工作台统计、趋势、服务状态接口，先停用 mock 工作台路由。
        // {
        //   path: 'dashboard',
        //   name: 'dashboard',
        //   component: () => import('@/views/dashboard/DashboardView.vue'),
        //   meta: { title: '工作台' },
        // },
        {
          path: 'process',
          name: 'process',
          component: () => import('@/views/process/ProcessView.vue'),
          meta: { title: '空间组学分析' },
        },
        {
          path: 'tasks',
          name: 'tasks',
          component: () => import('@/views/tasks/TasksView.vue'),
          meta: { title: '任务中心' },
        },
        {
          path: 'history',
          name: 'history',
          component: () => import('@/views/history/HistoryView.vue'),
          meta: { title: '历史记录' },
        },
        {
          path: 'users',
          name: 'users',
          component: () => import('@/views/users/UsersView.vue'),
          meta: { title: '用户管理', adminOnly: true },
        },
        {
          path: 'wallet',
          name: 'wallet',
          component: () => import('@/views/wallet/WalletView.vue'),
          meta: { title: '我的钱包' },
        },
        {
          path: 'admin/uploads',
          name: 'admin-uploads',
          component: () => import('@/views/admin/AdminUploadsView.vue'),
          meta: { title: '上传管理', adminOnly: true },
        },
        {
          path: 'admin/tasks',
          name: 'admin-tasks',
          component: () => import('@/views/admin/AdminTasksView.vue'),
          meta: { title: '任务监控', adminOnly: true },
        },
        // Worker 启停、模型运维和系统设置当前没有对前端开放 HTTP 接口。
        // {
        //   path: 'models',
        //   name: 'models',
        //   component: () => import('@/views/models/ModelsView.vue'),
        //   meta: { title: '模型服务' },
        // },
        // {
        //   path: 'settings',
        //   name: 'settings',
        //   component: () => import('@/views/settings/SettingsView.vue'),
        //   meta: { title: '系统设置' },
        // },
        // Agent、知识库和工作流后端尚未实现，保留页面文件但不注册路由。
      ],
    },
  ],
})

router.beforeEach(async (to) => {
  const token = localStorage.getItem('access_token')
  const requiresAuth = to.matched.some((r) => r.meta.requiresAuth !== false)

  if (to.path === '/login' && token) {
    return '/process'
  }
  if (requiresAuth && !token) return '/login'

  if (to.matched.some((r) => r.meta.adminOnly)) {
    const auth = useAuthStore()
    if (!auth.currentUser) {
      try {
        await auth.fetchCurrentUser()
      } catch {
        return '/login'
      }
    }
    if (!auth.isAdmin) return '/process'
  }

  return true
})

export default router
