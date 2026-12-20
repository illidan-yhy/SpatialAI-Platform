<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useUsersStore } from '@/stores/users'
import PageHeader from '@/components/common/PageHeader.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import UserFormDialog from '@/components/users/UserFormDialog.vue'
import PasswordDialog from '@/components/users/PasswordDialog.vue'
import WalletDialog from '@/components/users/WalletDialog.vue'
import type { UserResponse } from '@/types/api'
import { formatDateTime } from '@/utils/status'

const store = useUsersStore()
const dialogRef = ref<InstanceType<typeof UserFormDialog>>()
const passwordDialogRef = ref<InstanceType<typeof PasswordDialog>>()
const walletDialogRef = ref<InstanceType<typeof WalletDialog>>()
const keyword = ref('')
const activeFilter = ref<boolean | ''>('')
const adminFilter = ref<boolean | ''>('')

function openCreateDialog() {
  dialogRef.value?.open()
}

function openEditDialog(row: UserResponse) {
  dialogRef.value?.open(row)
}

function openResetPassword(row: UserResponse) {
  passwordDialogRef.value?.openReset(row)
}

async function handleSearch() {
  await store.fetchUsers({
    keyword: keyword.value || undefined,
    is_active: activeFilter.value === '' ? undefined : activeFilter.value,
    is_admin: adminFilter.value === '' ? undefined : adminFilter.value,
    page: 1,
  })
}

async function handleToggleActive(row: { id: number; is_active: boolean }) {
  try {
    await store.toggleActive(row as never)
    ElMessage.success(row.is_active ? '已禁用该用户' : '已启用该用户')
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '操作失败')
  }
}

async function handleToggleAdmin(row: { id: number; is_admin: boolean }) {
  try {
    await store.toggleAdmin(row as never)
    ElMessage.success(row.is_admin ? '已取消管理员权限' : '已授予管理员权限')
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '操作失败')
  }
}

onMounted(() => {
  store.fetchUsers()
})
</script>

<template>
  <div class="page-container">
    <PageHeader title="用户管理" description="管理系统账号，用户不支持自主注册" />

    <div class="table-container">
      <div class="table-toolbar">
        <div class="table-toolbar__left">
          <el-input
            v-model="keyword"
            placeholder="搜索用户名/昵称"
            clearable
            style="width: 220px"
            @keyup.enter="handleSearch"
            @clear="handleSearch"
          />
          <el-button @click="handleSearch">搜索</el-button>
          <el-select v-model="activeFilter" placeholder="账号状态" clearable style="width: 120px" @change="handleSearch">
            <el-option label="启用" :value="true" />
            <el-option label="禁用" :value="false" />
          </el-select>
          <el-select v-model="adminFilter" placeholder="用户角色" clearable style="width: 130px" @change="handleSearch">
            <el-option label="管理员" :value="true" />
            <el-option label="普通用户" :value="false" />
          </el-select>
        </div>
        <div class="table-toolbar__right">
          <el-button type="primary" @click="openCreateDialog">创建用户</el-button>
        </div>
      </div>

      <el-table :data="store.users" v-loading="store.loading" stripe style="width: 100%">
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="username" label="用户名" width="120" />
        <el-table-column prop="nickname" label="姓名" min-width="120">
          <template #default="{ row }">{{ row.nickname || '-' }}</template>
        </el-table-column>
        <el-table-column prop="email" label="邮箱" min-width="180">
          <template #default="{ row }">{{ row.email || '-' }}</template>
        </el-table-column>
        <el-table-column label="角色" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_admin ? 'danger' : 'info'" size="small" effect="light" round>
              {{ row.is_admin ? '管理员' : '普通用户' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <StatusTag :status="row.is_active ? 'enabled' : 'disabled'" />
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="190">
          <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="410" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="openEditDialog(row)">详情/编辑</el-button>
            <el-button type="primary" link size="small" @click="walletDialogRef?.open(row)">钱包积分</el-button>
            <el-button
              v-if="!row.is_admin"
              type="danger"
              link
              size="small"
              @click="openResetPassword(row)"
            >
              重置密码
            </el-button>
            <el-button
              type="primary"
              link
              size="small"
              :disabled="row.username === 'admin'"
              @click="handleToggleActive(row)"
            >
              {{ row.is_active ? '禁用' : '启用' }}
            </el-button>
            <el-button
              type="warning"
              link
              size="small"
              :disabled="row.username === 'admin'"
              @click="handleToggleAdmin(row)"
            >
              {{ row.is_admin ? '取消管理员' : '设为管理员' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="table-footer">
        <el-pagination
          :total="store.total"
          :page-size="store.pageSize"
          :current-page="store.page"
          layout="total, prev, pager, next"
          small
          @current-change="(p: number) => store.fetchUsers({ page: p, keyword: keyword || undefined, is_active: activeFilter === '' ? undefined : activeFilter, is_admin: adminFilter === '' ? undefined : adminFilter })"
        />
      </div>
    </div>

    <UserFormDialog ref="dialogRef" />
    <WalletDialog ref="walletDialogRef" />
    <PasswordDialog ref="passwordDialogRef" @success="store.fetchUsers()" />
  </div>
</template>

<style scoped>
.table-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.table-toolbar__left {
  display: flex;
  gap: 8px;
}

.table-footer {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--app-border-light);
}
</style>
