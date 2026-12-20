<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import PageHeader from '@/components/common/PageHeader.vue'

const activeTab = ref('basic')

function handleSave() {
  ElMessage.success('配置已保存（mock）')
}
</script>

<template>
  <div class="page-container">
    <PageHeader title="系统设置" description="管理平台配置参数" />

    <div class="app-card">
      <div class="app-card__body">
        <el-tabs v-model="activeTab">
          <el-tab-pane label="基础配置" name="basic">
            <el-form label-position="left" label-width="160px" style="max-width: 600px; margin-top: 20px">
              <el-form-item label="平台名称">
                <el-input value="肿瘤切片分析预测平台" disabled />
              </el-form-item>
              <el-form-item label="文件上传大小限制">
                <el-input value="6 GB" disabled />
              </el-form-item>
              <el-form-item label="文件保存路径">
                <el-input value="/data/uploads" disabled />
              </el-form-item>
              <el-form-item label="任务保留天数">
                <el-input value="30 天" disabled />
              </el-form-item>
            </el-form>
          </el-tab-pane>

          <el-tab-pane label="上传配置" name="upload">
            <el-form label-position="left" label-width="160px" style="max-width: 600px; margin-top: 20px">
              <el-form-item label="单文件最大大小">
                <el-input value="6 GB" disabled />
              </el-form-item>
              <el-form-item label="允许格式">
                <el-input value="jpg, png, tif, tiff, bmp" disabled />
              </el-form-item>
              <el-form-item label="分片上传">
                <el-switch :model-value="true" disabled />
              </el-form-item>
            </el-form>
          </el-tab-pane>

          <el-tab-pane label="模型配置" name="model">
            <el-form label-position="left" label-width="160px" style="max-width: 600px; margin-top: 20px">
              <el-form-item label="vLLM 服务地址">
                <el-input value="http://localhost:8001/v1" disabled />
              </el-form-item>
              <el-form-item label="默认模型">
                <el-input value="image-process-model-v1" disabled />
              </el-form-item>
              <el-form-item label="请求超时时间">
                <el-input value="60 秒" disabled />
              </el-form-item>
            </el-form>
          </el-tab-pane>
        </el-tabs>

        <div style="margin-top: 24px; padding-top: 20px; border-top: 1px solid var(--app-border-light)">
          <el-button type="primary" @click="handleSave">保存设置</el-button>
          <el-button>重置</el-button>
        </div>
      </div>
    </div>
  </div>
</template>
