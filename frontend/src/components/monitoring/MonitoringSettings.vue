<template>
  <section class="card">
    <h2>采集设置</h2>
    <el-form label-width="100px">
      <el-form-item label="采集周期">
        <el-input-number v-model="form.interval_minutes" :min="5" :max="1440" />
        <span class="suffix">分钟</span>
      </el-form-item>
      <el-form-item label="定时采集">
        <el-switch v-model="enabled" />
      </el-form-item>
      <el-form-item label="启用平台">
        <el-checkbox-group v-model="form.enabled_sources">
          <el-checkbox v-for="source in sources" :key="source.value" :label="source.value">
            {{ source.label }}
          </el-checkbox>
        </el-checkbox-group>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :loading="saving" @click="save">保存设置</el-button>
      </el-form-item>
    </el-form>
  </section>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getMonitoringSettingsApi, updateMonitoringSettingsApi } from '../../api'

const saving = ref(false)
const enabled = ref(true)
const form = reactive({ interval_minutes: 30, enabled_sources: [], scheduler_enabled: 1 })
const sources = [
  { value: 'baidu', label: '百度热搜' }, { value: 'toutiao', label: '今日头条' },
  { value: 'thepaper', label: '澎湃新闻' }, { value: 'cma', label: '中国气象局' },
  { value: 'weather_cn', label: '中国天气网' }
]
const load = async () => {
  const res = await getMonitoringSettingsApi()
  Object.assign(form, res.data.data)
  enabled.value = form.scheduler_enabled === 1
}
const save = async () => {
  saving.value = true
  try {
    form.scheduler_enabled = enabled.value ? 1 : 0
    await updateMonitoringSettingsApi({
      interval_minutes: form.interval_minutes,
      enabled_sources: form.enabled_sources,
      scheduler_enabled: form.scheduler_enabled
    })
    ElMessage.success('采集设置已保存')
  } finally {
    saving.value = false
  }
}
onMounted(load)
</script>

<style scoped>
.card { background:#fff; border-radius:12px; padding:24px; box-shadow:0 2px 12px rgba(0,0,0,.05); }
h2 { margin-bottom:20px; color:#333; font-size:20px; }
.suffix { margin-left:8px; }
</style>
