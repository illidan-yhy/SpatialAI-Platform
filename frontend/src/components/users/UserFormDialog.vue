<script setup lang="ts">
import { computed, nextTick, reactive, ref } from 'vue'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { useUsersStore } from '@/stores/users'
import * as usersApi from '@/api/users'
import type { UserResponse } from '@/types/api'

const store = useUsersStore()
const visible = ref(false)
const detailLoading = ref(false)
const formRef = ref<FormInstance>()
const editingId = ref<number | null>(null)
const isEdit = computed(() => editingId.value !== null)

const form = reactive({ username: '', nickname: '', email: '', avatar: '', isAdmin: false, password: '', confirmPassword: '', isActive: true })

const rules = computed<FormRules>(() => ({
  username: isEdit.value ? [] : [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '用户名长度应为 3~50 字符', trigger: 'blur' },
  ],
  nickname: [{ max: 100, message: '昵称最多 100 字符', trigger: 'blur' }],
  email: [{ type: 'email', message: '请输入有效邮箱地址', trigger: 'blur' }],
  password: isEdit.value ? [] : [
    { required: true, message: '请输入初始密码', trigger: 'blur' },
    { min: 6, max: 72, message: '密码长度应为 6~72 字符', trigger: 'blur' },
  ],
  confirmPassword: isEdit.value ? [] : [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: (_rule, value: string, callback) => value === form.password ? callback() : callback(new Error('两次输入的密码不一致')), trigger: 'blur' },
  ],
}))

function assignUser(user?: UserResponse) {
  editingId.value = user?.id ?? null
  form.username = user?.username ?? ''
  form.nickname = user?.nickname ?? ''
  form.email = user?.email ?? ''
  form.avatar = user?.avatar ?? ''
  form.isAdmin = user?.is_admin ?? false
  form.password = ''
  form.confirmPassword = ''
  form.isActive = user?.is_active ?? true
  nextTick(() => formRef.value?.clearValidate())
}

async function open(user?: UserResponse) {
  assignUser(user)
  visible.value = true
  if (!user) return
  detailLoading.value = true
  try {
    assignUser(await usersApi.getUser(user.id))
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '获取用户详情失败')
  } finally {
    detailLoading.value = false
  }
}

function close() {
  if (!store.loading && !detailLoading.value) visible.value = false
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  try {
    if (editingId.value !== null) {
      await store.updateUser(editingId.value, { nickname: form.nickname || null, email: form.email || null, avatar: form.avatar || null, is_active: form.isActive, is_admin: form.isAdmin })
      ElMessage.success('用户信息更新成功')
    } else {
      await store.createUser({ username: form.username, password: form.password, nickname: form.nickname || null, email: form.email || null, avatar: form.avatar || null, is_active: form.isActive, is_admin: form.isAdmin })
      ElMessage.success('创建用户成功')
    }
    visible.value = false
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : isEdit.value ? '更新用户失败' : '创建用户失败')
  }
}

defineExpose({ open })
</script>

<template>
  <el-dialog :model-value="visible" :title="isEdit ? '用户详情与编辑' : '创建用户'" width="520px" @close="close">
    <el-form ref="formRef" v-loading="detailLoading" :model="form" :rules="rules" label-position="top" size="large">
      <el-form-item label="用户名" prop="username"><el-input v-model="form.username" :disabled="isEdit" placeholder="请输入用户名（3~50 字符）" /></el-form-item>
      <el-form-item label="昵称" prop="nickname"><el-input v-model="form.nickname" placeholder="请输入昵称" /></el-form-item>
      <el-form-item label="邮箱" prop="email"><el-input v-model="form.email" placeholder="name@example.com" /></el-form-item>
      <el-form-item label="头像 URL" prop="avatar"><el-input v-model="form.avatar" placeholder="可选，输入头像 URL" /></el-form-item>
      <template v-if="!isEdit">
        <el-form-item label="初始密码" prop="password"><el-input v-model="form.password" type="password" maxlength="72" show-password /></el-form-item>
        <el-form-item label="确认密码" prop="confirmPassword"><el-input v-model="form.confirmPassword" type="password" maxlength="72" show-password /></el-form-item>
      </template>
      <el-form-item label="角色"><el-radio-group v-model="form.isAdmin"><el-radio :value="false">普通用户</el-radio><el-radio :value="true">管理员</el-radio></el-radio-group></el-form-item>
      <el-form-item label="状态"><el-radio-group v-model="form.isActive"><el-radio :value="true">启用</el-radio><el-radio :value="false">禁用</el-radio></el-radio-group></el-form-item>
    </el-form>
    <template #footer><el-button @click="close">取消</el-button><el-button type="primary" :loading="store.loading" @click="handleSubmit">{{ isEdit ? '保存修改' : '创建' }}</el-button></template>
  </el-dialog>
</template>
