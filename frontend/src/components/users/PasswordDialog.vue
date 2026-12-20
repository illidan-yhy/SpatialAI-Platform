<script setup lang="ts">
import { computed, nextTick, reactive, ref } from 'vue'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import * as usersApi from '@/api/users'
import type { UserResponse } from '@/types/api'

type DialogMode = 'self' | 'reset'

const emit = defineEmits<{
  success: []
}>()

const visible = ref(false)
const loading = ref(false)
const mode = ref<DialogMode>('self')
const targetUser = ref<UserResponse | null>(null)
const formRef = ref<FormInstance>()

const form = reactive({
  currentPassword: '',
  newPassword: '',
  confirmPassword: '',
})

const title = computed(() =>
  mode.value === 'self'
    ? '修改我的密码'
    : `重置 ${targetUser.value?.nickname || targetUser.value?.username || '用户'} 的密码`,
)

const rules = computed<FormRules>(() => ({
  currentPassword:
    mode.value === 'self'
      ? [{ required: true, message: '请输入当前密码', trigger: 'blur' }]
      : [],
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, max: 72, message: '新密码长度应为 6~72 字符', trigger: 'blur' },
    {
      validator: (_rule, value: string, callback) => {
        if (mode.value === 'self' && value === form.currentPassword) {
          callback(new Error('新密码不能与当前密码相同'))
        } else {
          callback()
        }
      },
      trigger: 'blur',
    },
  ],
  confirmPassword: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    {
      validator: (_rule, value: string, callback) => {
        if (value !== form.newPassword) {
          callback(new Error('两次输入的新密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur',
    },
  ],
}))

function resetForm() {
  form.currentPassword = ''
  form.newPassword = ''
  form.confirmPassword = ''
  nextTick(() => formRef.value?.clearValidate())
}

function openSelf() {
  mode.value = 'self'
  targetUser.value = null
  resetForm()
  visible.value = true
}

function openReset(user: UserResponse) {
  if (user.is_admin) {
    ElMessage.warning('后端不允许重置其他管理员的密码')
    return
  }
  mode.value = 'reset'
  targetUser.value = user
  resetForm()
  visible.value = true
}

function close() {
  if (loading.value) return
  visible.value = false
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    if (mode.value === 'self') {
      await usersApi.changeOwnPassword(form.currentPassword, form.newPassword)
      ElMessage.success('密码修改成功')
    } else if (targetUser.value) {
      await usersApi.resetUserPassword(targetUser.value.id, form.newPassword)
      ElMessage.success('普通用户密码重置成功')
    }
    visible.value = false
    emit('success')
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '密码操作失败')
  } finally {
    loading.value = false
  }
}

defineExpose({ openSelf, openReset })
</script>

<template>
  <el-dialog
    :model-value="visible"
    :title="title"
    width="460px"
    :close-on-click-modal="!loading"
    @close="close"
  >
    <el-alert
      v-if="mode === 'reset'"
      title="该操作仅适用于普通用户，提交后原密码立即失效。"
      type="warning"
      :closable="false"
      show-icon
      class="password-alert"
    />

    <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
      <el-form-item v-if="mode === 'self'" label="当前密码" prop="currentPassword">
        <el-input
          v-model="form.currentPassword"
          type="password"
          maxlength="72"
          show-password
          autocomplete="current-password"
        />
      </el-form-item>
      <el-form-item label="新密码" prop="newPassword">
        <el-input
          v-model="form.newPassword"
          type="password"
          maxlength="72"
          show-password
          autocomplete="new-password"
          placeholder="请输入 6~72 字符"
        />
      </el-form-item>
      <el-form-item label="确认新密码" prop="confirmPassword">
        <el-input
          v-model="form.confirmPassword"
          type="password"
          maxlength="72"
          show-password
          autocomplete="new-password"
        />
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button :disabled="loading" @click="close">取消</el-button>
      <el-button type="primary" :loading="loading" @click="handleSubmit">
        {{ mode === 'self' ? '修改密码' : '确认重置' }}
      </el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.password-alert {
  margin-bottom: 18px;
}
</style>
