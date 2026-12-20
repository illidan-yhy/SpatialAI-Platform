<script setup lang="ts">
import { computed, onMounted, ref, type Component } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { menuGroups } from '@/config/menu'
import PasswordDialog from '@/components/users/PasswordDialog.vue'
import GlobalUploadStatus from '@/components/uploads/GlobalUploadStatus.vue'
import * as healthApi from '@/api/health'
import type { HealthResponse } from '@/types/api'
import {
  DataBoard,
  PictureFilled,
  List,
  Clock,
  UserFilled,
  Monitor,
  Setting,
  MagicStick,
  Reading,
  Connection,
} from '@element-plus/icons-vue'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const passwordDialogRef = ref<InstanceType<typeof PasswordDialog>>()
const health = ref<HealthResponse | null>(null)
const healthChecked = ref(false)

const iconMap: Record<string, Component> = {
  DataBoard,
  PictureFilled,
  List,
  Clock,
  UserFilled,
  Monitor,
  Setting,
  MagicStick,
  Reading,
  Connection,
}

const handleLogout = () => {
  auth.logout()
  router.push('/login')
}

function openChangePassword() {
  passwordDialogRef.value?.openSelf()
}

const visibleMenuGroups = computed(() =>
  menuGroups
    .map((group) => ({
      ...group,
      items: group.items.filter((item) => !item.adminOnly || auth.isAdmin),
    }))
    .filter((group) => group.items.length > 0),
)

function navigateTo(path: string, comingSoon?: boolean) {
  if (comingSoon) return
  router.push(path)
}

onMounted(async () => {
  // 刷新页面时 token 仍在本地，需要重新获取用户信息和管理员权限。
  if (auth.isAuthenticated && !auth.currentUser) {
    try {
      await auth.fetchCurrentUser()
    } catch {
      // 401 由统一请求层清理 token 并跳转登录页；其他错误保留当前页面供重试。
    }
  }
  try {
    health.value = await healthApi.getHealth()
  } catch {
    health.value = null
  } finally {
    healthChecked.value = true
  }
})
</script>

<template>
  <el-container class="main-layout">
    <el-aside width="240px" class="main-layout__aside">
      <div class="main-layout__logo">
        <span class="main-layout__logo-text">SpatialAI</span>
      </div>

      <el-menu
        :default-active="route.path"
        class="main-layout__menu"
        @select="(index: string) => navigateTo(index)"
      >
        <template v-for="group in visibleMenuGroups" :key="group.label">
          <div class="main-layout__menu-group-label">{{ group.label }}</div>
          <el-menu-item
            v-for="item in group.items"
            :key="item.path"
            :index="item.path"
            :disabled="item.comingSoon"
            :class="{ 'is-coming-soon': item.comingSoon }"
          >
            <el-icon>
              <component :is="iconMap[item.icon]" />
            </el-icon>
            <template #title>
              <span>{{ item.title }}</span>
              <el-tag
                v-if="item.comingSoon"
                size="small"
                type="info"
                effect="plain"
                class="coming-soon-tag"
              >
                即将开放
              </el-tag>
            </template>
          </el-menu-item>
        </template>
      </el-menu>
    </el-aside>

    <el-container class="main-layout__main">
      <el-header class="main-layout__header">
        <div class="main-layout__header-left">
          <span class="main-layout__platform-name">肿瘤切片分析预测平台</span>
        </div>

        <div class="main-layout__header-right">
          <el-tooltip :content="health ? `${health.app_name} ${health.version}` : '无法连接后端健康检查'">
            <div v-if="healthChecked" class="model-status" :class="{ 'model-status--offline': !health }">
              <span class="model-status__dot"></span>
              <span class="model-status__text">{{ health ? 'API 正常' : 'API 异常' }}</span>
            </div>
          </el-tooltip>

          <el-dropdown trigger="click">
            <div class="user-info">
              <el-icon :size="20"><UserFilled /></el-icon>
              <span class="user-info__name">{{ auth.displayName }}</span>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item v-if="auth.isAdmin" @click="openChangePassword">
                  修改我的密码
                </el-dropdown-item>
                <el-dropdown-item divided @click="handleLogout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main class="main-layout__content">
        <router-view />
      </el-main>

      <PasswordDialog ref="passwordDialogRef" />
      <GlobalUploadStatus />
    </el-container>
  </el-container>
</template>

<style scoped>
.main-layout {
  height: 100%;
}

.main-layout__aside {
  background: var(--app-card-bg);
  border-right: 1px solid var(--app-border);
  display: flex;
  flex-direction: column;
  overflow-y: auto;
}

.main-layout__logo {
  height: var(--app-header-height);
  display: flex;
  align-items: center;
  justify-content: center;
  border-bottom: 1px solid var(--app-border);
  flex-shrink: 0;
}

.main-layout__logo-text {
  font-size: 22px;
  font-weight: 800;
  color: var(--app-primary);
  letter-spacing: 2px;
}

.main-layout__menu {
  flex: 1;
  border-right: none;
  padding: 8px 0;
}

.main-layout__menu-group-label {
  padding: 12px 20px 6px;
  font-size: 11px;
  font-weight: 600;
  color: var(--app-text-tertiary);
  text-transform: uppercase;
  letter-spacing: 1px;
}

.main-layout__menu .el-menu-item {
  margin: 2px 8px;
  border-radius: var(--app-radius);
  width: auto;
}

.main-layout__menu .el-menu-item.is-coming-soon {
  opacity: 0.6;
  cursor: not-allowed;
}

.coming-soon-tag {
  margin-left: auto;
  font-size: 10px;
  transform: scale(0.85);
}

.main-layout__main {
  display: flex;
  flex-direction: column;
}

.main-layout__header {
  height: var(--app-header-height);
  background: var(--app-card-bg);
  border-bottom: 1px solid var(--app-border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  flex-shrink: 0;
}

.main-layout__header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.main-layout__platform-name {
  font-size: 16px;
  font-weight: 600;
  color: var(--app-text-primary);
}

.main-layout__header-right {
  display: flex;
  align-items: center;
  gap: 24px;
}

.model-status {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 12px;
  background: #f0fdf4;
  border-radius: 20px;
}

.model-status__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--app-success);
}

.model-status__text {
  font-size: 12px;
  color: var(--app-success);
  font-weight: 500;
}

.model-status--offline { background: #fef2f2; }
.model-status--offline .model-status__dot { background: var(--app-danger); }
.model-status--offline .model-status__text { color: var(--app-danger); }

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: var(--app-radius);
  transition: background 0.2s;
}

.user-info:hover {
  background: var(--app-border-light);
}

.user-info__name {
  font-size: 14px;
  color: var(--app-text-primary);
}

.main-layout__content {
  background: var(--app-bg);
  padding: 0;
  overflow-y: auto;
}
</style>
