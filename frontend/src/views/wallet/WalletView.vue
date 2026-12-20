<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import PageHeader from '@/components/common/PageHeader.vue'
import * as walletApi from '@/api/wallet'
import { formatDateTime } from '@/utils/status'
import type { WalletResponse, WalletTransactionResponse } from '@/types/api'

const wallet = ref<WalletResponse | null>(null)
const transactions = ref<WalletTransactionResponse[]>([])
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const loading = ref(false)
const error = ref('')
const labels: Record<string, string> = {
  reserve: '冻结积分', consume: '分析结算', refund: '退回积分',
  admin_grant: '管理员增加', admin_deduct: '管理员扣除',
}
const signed = (value: number) => value > 0 ? `+${value}` : String(value)

async function refresh(targetPage = page.value) {
  if (loading.value) return
  loading.value = true
  error.value = ''
  try {
    const [balance, data] = await Promise.all([
      walletApi.getWallet(), walletApi.getTransactions(targetPage, pageSize.value),
    ])
    wallet.value = balance
    transactions.value = data.items
    page.value = data.page
    pageSize.value = data.page_size
    total.value = data.total
  } catch (err) {
    error.value = err instanceof Error ? err.message : '钱包加载失败'
    ElMessage.error(error.value)
  } finally {
    loading.value = false
  }
}
onMounted(() => refresh(1))
</script>

<template>
  <div class="page-container" v-loading="loading">
    <PageHeader title="我的钱包"  />
    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />
    <div class="app-card wallet-summary">
      <el-descriptions v-if="wallet" :column="3" border>
        <el-descriptions-item label="可用积分">{{ wallet.available_points }}</el-descriptions-item>
        <el-descriptions-item label="冻结积分">{{ wallet.frozen_points }}</el-descriptions-item>
        <el-descriptions-item label="累计消费">{{ wallet.total_consumed_points }}</el-descriptions-item>
        <el-descriptions-item label="累计充值">{{ wallet.total_recharged_points }}</el-descriptions-item>
        <el-descriptions-item label="累计赠送">{{ wallet.total_bonus_points }}</el-descriptions-item>
        <el-descriptions-item label="更新时间">{{ formatDateTime(wallet.updated_at) }}</el-descriptions-item>
      </el-descriptions>
      <p class="wallet-rules">1 元 = 10 积分。标准分析 3000 积分：创建上传时冻结，分析成功后消费；取消排队任务或最终失败后退回。</p>
      <p class="wallet-rules">上传预约默认保留 24 小时。未关联分析任务的过期上传由后端维护进程清理并退回冻结积分。</p>
    </div>
    <div class="table-container">
      <div class="wallet-toolbar"><span>积分流水</span><el-button :loading="loading" @click="refresh()">刷新</el-button></div>
      <el-table :data="transactions" row-key="transaction_id" stripe empty-text="暂无积分流水">
        <el-table-column label="类型" width="140"><template #default="{ row }">{{ labels[row.transaction_type] || row.transaction_type }}</template></el-table-column>
        <el-table-column label="可用积分变化" width="140"><template #default="{ row }">{{ signed(row.available_delta) }}</template></el-table-column>
        <el-table-column label="冻结积分变化" width="140"><template #default="{ row }">{{ signed(row.frozen_delta) }}</template></el-table-column>
        <el-table-column prop="available_after" label="变更后可用" width="130" />
        <el-table-column prop="frozen_after" label="变更后冻结" width="130" />
        <el-table-column label="时间" width="190"><template #default="{ row }">{{ formatDateTime(row.created_at) }}</template></el-table-column>
      </el-table>
      <el-pagination class="wallet-pagination" :total="total" :page-size="pageSize" :current-page="page" :disabled="loading" layout="total, prev, pager, next" @current-change="refresh" />
    </div>
  </div>
</template>

<style scoped>
.wallet-summary { padding: 20px; margin-bottom: 20px; }
.wallet-rules { color: var(--app-text-secondary); font-size: 13px; line-height: 1.7; }
.wallet-toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.wallet-pagination { justify-content: flex-end; margin-top: 16px; }
</style>
