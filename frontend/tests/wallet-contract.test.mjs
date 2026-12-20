// No server calls: execute the actual TypeScript scripts with mocked API dependencies.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { test } from 'node:test'
import ts from 'typescript'
import * as vue from 'vue'

const require = createRequire(import.meta.url)
function loadSource(path, dependencies = {}, expose = '') {
  const source = readFileSync(new URL(`../${path}`, import.meta.url), 'utf8')
  const script = path.endsWith('.vue') ? source.match(/<script setup lang="ts">([\s\S]*?)<\/script>/)[1] : source
  const code = ts.transpileModule(`${script}\n${expose}`, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText
  const module = { exports: {} }
  new Function('require', 'module', 'exports', 'defineExpose', code)(
    id => dependencies[id] ?? (id === 'vue' ? {
      ...vue, onMounted() {}, onUnmounted() {}, watch() {},
    } : id.startsWith('@/') || id === '@element-plus/icons-vue' ? {} : require(id)),
    module, module.exports, () => {},
  )
  return module.exports
}

const balance = { available_points: 5000, frozen_points: 0 }
const page = items => ({ items, total: items.length, page: 1, page_size: 1 })
function processHarness({ admin = false, available = 5000, uploadStatus, taskStatus, fail = false, confirm = true } = {}) {
  const calls = []
  const auth = vue.reactive({ currentUser: { id: 2 }, isAdmin: admin })
  const uploadStore = vue.reactive({
    activeUpload: null, isUploading: false, isPaused: false, revision: 0,
    clear() {}, startNew: (...args) => calls.push(['start', ...args]),
  })
  const component = loadSource('src/views/process/ProcessView.vue', {
    '@/stores/auth': { useAuthStore: () => auth },
    '@/stores/uploads': { useUploadsStore: () => uploadStore },
    '@/api/wallet': { getWallet: async () => {
      calls.push(['wallet'])
      if (fail) throw new Error('offline')
      return { ...balance, available_points: available }
    } },
    '@/api/uploads': { getUploads: async params => {
      calls.push(['uploads', params])
      return page(params.status === uploadStatus ? [{ upload_id: 'upl_pending', original_filename: 'a.tif' }] : [])
    } },
    '@/api/tasks': { getTasks: async params => {
      calls.push(['tasks', params])
      return page(params.status === taskStatus ? [{ task_id: 'task_pending' }] : [])
    } },
    'element-plus': {
      ElMessage: { warning() {}, error() {}, success() {} },
      ElMessageBox: { confirm: async () => { calls.push(['confirm']); if (!confirm) throw 'cancel' } },
    },
  }, 'export { refreshEligibility, uploadBlockReason, processNewFile, pendingTask, canSubmit, taskPhase, form };')
  return { component, calls, auth, uploadStore }
}

test('402 object and validation errors render meaningful messages', () => {
  const { formatApiDetail } = loadSource('src/utils/apiError.ts')
  assert.equal(formatApiDetail({ message: '积分不足', required_points: 3000, available_points: 2500, shortfall: 500 }),
    '积分不足：需要 3000 积分，可用 2500 积分，还差 500 积分')
  assert.equal(formatApiDetail([{ msg: '原因太短' }, { msg: '积分不能为0' }]), '原因太短；积分不能为0')
  assert.equal(formatApiDetail('积分冻结已过期'), '积分冻结已过期')
})

test('wallet API uses all four documented routes and signed adjustments', async () => {
  const calls = []
  const api = loadSource('src/api/wallet.ts', { './request': { request: async (...args) => calls.push(args) } })
  await api.getWallet()
  await api.getTransactions(2, 20)
  await api.getUserWallet(7)
  await api.adjustUserWallet(7, -500, '人工冲正')
  assert.deepEqual(calls.map(c => c[0]), ['/wallet', '/wallet/transactions?page=2&page_size=20', '/admin/users/7/wallet', '/admin/users/7/wallet/adjust'])
  assert.deepEqual(JSON.parse(calls[3][1].body), { points: -500, reason: '人工冲正' })
  assert.equal(calls[3][1].method, 'POST')
})

test('every active upload status blocks a new upload independently of list pagination', async () => {
  for (const uploadStatus of ['created', 'uploading', 'paused']) {
    const { component, calls } = processHarness({ uploadStatus })
    await component.processNewFile({ name: 'new.tif', type: 'image/tiff', size: 10 })
    assert.match(component.uploadBlockReason.value, /请先完成或取消上传/)
    assert.equal(calls.some(c => c[0] === 'start'), false)
    assert.deepEqual(calls.filter(c => c[0] === 'uploads').map(c => c[1].status), ['created', 'uploading', 'paused'])
  }
})

test('insufficient points and unavailable wallet block new reservations', async () => {
  for (const options of [{ available: 2999 }, { fail: true }]) {
    const { component, calls } = processHarness(options)
    await component.processNewFile({ name: 'new.tif', type: 'image/tiff', size: 10 })
    assert.equal(calls.some(c => c[0] === 'start'), false)
    assert.ok(component.uploadBlockReason.value)
  }
})

test('3000-point boundary requires confirmation; cancellation creates no upload', async () => {
  for (const confirm of [true, false]) {
    const { component, calls } = processHarness({ available: 3000, confirm })
    await component.processNewFile({ name: 'new.tif', type: 'image/tiff', size: 10 })
    assert.equal(calls.some(c => c[0] === 'confirm'), true)
    assert.equal(calls.some(c => c[0] === 'start'), confirm)
  }
})

test('queued/running tasks disable submit even when not shown on the current page', async () => {
  for (const taskStatus of ['queued', 'running']) {
    const { component, uploadStore } = processHarness({ taskStatus })
    uploadStore.activeUpload = { phase: 'complete', uploadId: 'upl_ready' }
    component.form.diseaseCode = 'lung_cancer'
    await component.refreshEligibility()
    assert.equal(component.pendingTask.value.task_id, 'task_pending')
    assert.equal(component.canSubmit.value, false)
  }
})

test('admin bypasses wallet and server concurrency checks without freezing points', async () => {
  const { component, calls, auth } = processHarness({ admin: true, available: 0 })
  await component.processNewFile({ name: 'new.tif', type: 'image/tiff', size: 10 })
  assert.deepEqual(calls.map(c => c[0]), ['start'])
  auth.isAdmin = false
  await component.refreshEligibility()
  assert.match(component.uploadBlockReason.value, /积分不足/)
})

test('admin wallet dialog validates adjustments and blocks admin targets', async () => {
  const writes = []
  const dialog = loadSource('src/components/users/WalletDialog.vue', {
    '@/api/wallet': {
      getUserWallet: async () => ({ ...balance }),
      adjustUserWallet: async (...args) => { writes.push(args); return { ...balance } },
    },
    'element-plus': { ElMessage: { warning() {}, success() {}, error() {} }, ElMessageBox: { confirm: async () => {} } },
  }, 'export { open, submit, points, reason };')
  await dialog.open({ id: 7, username: 'test', is_admin: false })
  for (const amount of [0, 1.5, -5001, undefined]) {
    dialog.points.value = amount
    dialog.reason.value = '测试调整'
    await dialog.submit()
  }
  dialog.points.value = 1000
  dialog.reason.value = ' '
  await dialog.submit()
  assert.equal(writes.length, 0)
  dialog.reason.value = '  线下充值  '
  await dialog.submit()
  assert.deepEqual(writes[0], [7, 1000, '线下充值'])
  await dialog.open({ id: 1, username: 'admin', is_admin: true })
  dialog.points.value = 1000
  dialog.reason.value = '测试调整'
  await dialog.submit()
  assert.equal(writes.length, 1)
})
