<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import * as authApi from '@/api/auth'
import { UserFilled, Lock, Refresh } from '@element-plus/icons-vue'

const router = useRouter()
const auth = useAuthStore()

const formRef = ref()
const loading = ref(false)
const captchaLoading = ref(false)
const captchaId = ref('')
const captchaImage = ref('')
const form = reactive({
  username: '',
  password: '',
  captchaCode: '',
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
  captchaCode: [
    { required: true, message: '请输入验证码', trigger: 'blur' },
    { pattern: /^\d{4}$/, message: '验证码为 4 位数字', trigger: 'blur' },
  ],
}

async function refreshCaptcha() {
  captchaLoading.value = true
  try {
    const captcha = await authApi.getCaptcha()
    captchaId.value = captcha.captcha_id
    captchaImage.value = captcha.image_base64
    form.captchaCode = ''
  } catch (err) {
    captchaId.value = ''
    captchaImage.value = ''
    ElMessage.error(err instanceof Error ? err.message : '验证码加载失败')
  } finally {
    captchaLoading.value = false
  }
}

async function handleLogin() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    await auth.login(form.username, form.password, captchaId.value, form.captchaCode)
    router.push('/process')
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '登录失败')
    // 验证码首次登录尝试后即失效，无论登录是否成功都应重新获取。
    await refreshCaptcha()
  } finally {
    loading.value = false
  }
}

onMounted(refreshCaptcha)
</script>

<template>
  <div class="login-page">
    <div class="login-container">
      <div class="login-left">
        <div class="login-left__content">
          <div class="login-left__logo">SpatialAI</div>
          <h1 class="login-left__title">空间组学分析平台</h1>
    
          <p class="login-left__subtitle">公开演示版 · 仅使用模拟数据</p>
          <div class="login-left__features">
            <!-- <div class="feature-item">
              <el-icon color="#2563eb" :size="18"><UploadFilled /></el-icon>
              <span>大文件图像上传</span>
            </div>
            <div class="feature-item">
              <el-icon color="#2563eb" :size="18"><MagicStick /></el-icon>
              <span>AI 模型自动处理</span>
            </div>
            <div class="feature-item">
              <el-icon color="#2563eb" :size="18"><List /></el-icon>
              <span>任务进度跟踪</span>
            </div>
            <div class="feature-item">
              <el-icon color="#2563eb" :size="18"><Clock /></el-icon>
              <span>历史结果管理</span>
            </div> -->
          </div>
        </div>
      </div>
      <div class="login-right">
        <div class="login-card">
          <h2 class="login-card__title">登录系统</h2>
          <!-- <p class="login-card__desc">请输入管理员分配的账号和密码</p> -->
          <el-form
            ref="formRef"
            :model="form"
            :rules="rules"
            size="large"
            class="login-form"
            @keyup.enter="handleLogin"
          >
            <el-form-item prop="username">
              <el-input
                v-model="form.username"
                placeholder="用户名"
                :prefix-icon="UserFilled"
              />
            </el-form-item>
            <el-form-item prop="password">
              <el-input
                v-model="form.password"
                type="password"
                placeholder="密码"
                :prefix-icon="Lock"
                show-password
              />
            </el-form-item>
            <el-form-item prop="captchaCode">
              <div class="captcha-row">
                <el-input
                  v-model="form.captchaCode"
                  maxlength="4"
                  inputmode="numeric"
                  placeholder="4 位验证码"
                />
                <button
                  type="button"
                  class="captcha-image"
                  :disabled="captchaLoading"
                  title="点击刷新验证码"
                  @click="refreshCaptcha"
                >
                  <img v-if="captchaImage" :src="captchaImage" alt="登录验证码" />
                  <el-icon v-else :class="{ 'is-loading': captchaLoading }"><Refresh /></el-icon>
                </button>
              </div>
            </el-form-item>
            <el-form-item>
              <el-button
                type="primary"
                size="large"
                :loading="loading"
                class="login-btn"
                @click="handleLogin"
              >
                {{ loading ? '登录中...' : '登录' }}
              </el-button>
            </el-form-item>
          </el-form>
          <!-- <p class="login-card__footer">
            暂不开放自主注册，如需账号请联系系统管理员
          </p> -->
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #f0f4ff 0%, #e8ecf8 100%);
}

.login-container {
  display: flex;
  width: 900px;
  height: 560px;
  background: var(--app-card-bg);
  border-radius: var(--app-radius-xl);
  box-shadow: var(--app-shadow-lg);
  overflow: hidden;
}

.login-left {
  flex: 1;
  background: linear-gradient(135deg, var(--app-primary) 0%, #3958be 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48px;
  color: white;
}

.login-left__content {
  max-width: 320px;
   display: flex;
  flex-direction: column;
  align-items: center;

  text-align: center;
}

.login-left__logo {
  font-size: 36px;
  font-weight: 800;
  letter-spacing: 3px;
  margin-bottom: 24px;
  opacity: 0.9;
}

.login-left__title {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 8px;
  line-height: 1.3;
}

.login-left__subtitle {
  font-size: 14px;
  opacity: 0.8;
  margin-bottom: 32px;
  line-height: 1.5;
}

.login-left__features {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
  opacity: 0.9;
}

.feature-item span {
  color: white;
}

.login-right {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48px;
}

.login-card {
  width: 100%;
  max-width: 340px;
}

.login-card__title {
  font-size: 24px;
  font-weight: 700;
  color: var(--app-text-primary);
  margin-bottom: 8px;
}

.login-card__desc {
  font-size: 13px;
  color: var(--app-text-secondary);
  margin-bottom: 32px;
}

.login-form {
  width: 100%;
}

.captcha-row {
  display: flex;
  width: 100%;
  gap: 10px;
}

.captcha-image {
  width: 120px;
  height: 40px;
  flex-shrink: 0;
  padding: 0;
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius);
  background: white;
  cursor: pointer;
  overflow: hidden;
}

.captcha-image:disabled {
  cursor: wait;
}

.captcha-image img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.login-btn {
  width: 100%;
  margin-top: 8px;
}

.login-card__footer {
  text-align: center;
  font-size: 12px;
  color: var(--app-text-tertiary);
  margin-top: 24px;
  line-height: 1.5;
}
</style>
