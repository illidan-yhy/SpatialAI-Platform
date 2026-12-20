<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as walletApi from '@/api/wallet'
import type { UserResponse, WalletResponse } from '@/types/api'

const visible = ref(false)
const loading = ref(false)
const saving = ref(false)
const user = ref<UserResponse | null>(null)
const wallet = ref<WalletResponse | null>(null)
const points = ref<number | undefined>()
const reason = ref('')
const error = ref('')

async function open(target: UserResponse) {
  if (saving.value || loading.value) return
  user.value = target
  wallet.value = null
  points.value = undefined
  reason.value = ''
  error.value = ''
  visible.value = true
  loading.value = true
  try {
    wallet.value = await walletApi.getUserWallet(target.id)
  } catch (err) {
    error.value = err instanceof Error ? err.message : '获取用户钱包失败'
  } finally {
    loading.value = false
  }
}

async function submit() {
  const target = user.value
  const amount = points.value
  const note = reason.value.trim()
  if (!target || target.is_admin || !wallet.value || saving.value) return
  if (amount === undefined || !Number.isSafeInteger(amount) || amount === 0) {
    ElMessage.warning('请输入非零整数积分，正数增加、负数扣除')
    return
  }
  if (note.length < 2 || note.length > 500) {
    ElMessage.warning('调整原因需要 2～500 个字符')
    return
  }
  if (amount < 0 && -amount > wallet.value.available_points) {
    ElMessage.warning('扣除积分不能超过当前可用积分，冻结积分不可扣除')
    return
  }
  saving.value = true
  try {
    await ElMessageBox.confirm(
      `确定为 ${target.username}（ID: ${target.id}）${amount > 0 ? '增加' : '扣除'} ${Math.abs(amount)} 积分？原因：${note}`,
      '确认积分调整', { type: 'warning', confirmButtonText: '确认调整', cancelButtonText: '取消' },
    )
    wallet.value = await walletApi.adjustUserWallet(target.id, amount, note)
    points.value = undefined
    reason.value = ''
    ElMessage.success('积分已调整')
  } catch (err) {
    if (err !== 'cancel' && err !== 'close') ElMessage.error(err instanceof Error ? err.message : '积分调整失败')
  } finally {
    saving.value = false
  }
}
defineExpose({ open })
</script>

<template>
  <el-dialog :model-value="visible" :title="`用户钱包 · ${user?.username || ''}`" width="560px" :show-close="!saving" :close-on-click-modal="!saving" :close-on-press-escape="!saving" @close="visible = false">
    <div v-loading="loading">
      <el-alert v-if="error" :title="error" type="error" :closable="false" />
      <el-descriptions v-if="wallet" :column="2" border>
        <el-descriptions-item label="可用积分">{{ wallet.available_points }}</el-descriptions-item>
        <el-descriptions-item label="冻结积分">{{ wallet.frozen_points }}</el-descriptions-item>
        <el-descriptions-item label="累计消费">{{ wallet.total_consumed_points }}</el-descriptions-item>
        <el-descriptions-item label="累计充值">{{ wallet.total_recharged_points }}</el-descriptions-item>
      </el-descriptions>
      <el-alert v-if="user?.is_admin" title="管理员不使用积分，只可查看钱包，不能调整积分。" type="info" :closable="false" class="wallet-note" />
      <el-form v-else label-position="top" class="wallet-note" :disabled="saving || loading || !wallet">
        <el-form-item label="调整积分（正数增加，负数扣除）" required><el-input-number v-model="points" :step="1" :controls="false" /></el-form-item>
        <el-form-item label="调整原因" required><el-input v-model="reason" type="textarea" maxlength="500" show-word-limit placeholder="填写充值说明或扣除原因，至少 2 个字符" /></el-form-item>
        <el-alert title="仅可调整可用积分，不能扣除冻结积分。每次调整均会记录操作人和原因。" type="info" :closable="false" />
      </el-form>
    </div>
    <template #footer>
      <el-button :disabled="saving" @click="visible = false">关闭</el-button>
      <el-button v-if="user && !user.is_admin" type="primary" :disabled="loading || !wallet" :loading="saving" @click="submit">确认调整</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.wallet-note { margin-top: 20px; }
</style>
