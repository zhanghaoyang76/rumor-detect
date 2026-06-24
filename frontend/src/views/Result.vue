<template>
  <div class="page">
    <header class="header">
      <div class="header-left"><span>🌤</span><h1>气象谣言识别系统</h1></div>
      <el-button text class="back" @click="router.push('/home')">← 返回主页</el-button>
    </header>
    <main>
      <section class="card">
        <div class="section">
          <h3>📝 识别内容</h3>
          <div class="text-box">{{ result.text }}</div>
          <div v-if="result.record_source === 'network'" class="source">
            <span>来源：{{ result.publish_platform }}</span>
            <span v-if="result.publish_time">发布时间：{{ result.publish_time }}</span>
            <a v-if="result.publish_url" :href="result.publish_url" target="_blank">查看原文</a>
          </div>
        </div>
        <div class="section">
          <h3>🔍 识别结果</h3>
          <div class="result-main">
            <span class="badge" :class="categoryClass">{{ result.category }}</span>
            <span class="risk">{{ result.risk_level || '低风险' }}</span>
            <el-progress :percentage="confidencePercent" :stroke-width="20" :text-inside="true" class="progress" />
            <strong>{{ ((result.confidence || 0) * 100).toFixed(1) }}%</strong>
          </div>
          <div class="bars">
            <div v-for="(value,key) in result.all_confidences || {}" :key="key" class="bar-row">
              <span>{{ key }}</span>
              <div class="track"><div class="fill" :style="{width:(value*100)+'%',background:getBarColor(key)}"></div></div>
              <strong>{{ (value*100).toFixed(1) }}%</strong>
            </div>
          </div>
        </div>
        <div>
          <h3>💡 治理策略</h3>
          <div v-if="strategyLoading" class="loading"><el-icon class="is-loading"><Loading /></el-icon>正在生成治理策略...</div>
          <div v-else class="strategy" v-html="formattedStrategy"></div>
        </div>
      </section>
    </main>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'
import { strategyApi } from '../api'

const router = useRouter()
const result = ref(JSON.parse(localStorage.getItem('predictResult') || '{}'))
const strategy = ref('')
const strategyLoading = ref(true)
const categoryClass = computed(() => ({
  非谣言:'safe',虚构型谣言:'fabricated',夸大型谣言:'exaggerated',
  误导型谣言:'misleading',伪科学型谣言:'pseudoscience'
}[result.value.category] || 'safe'))
const confidencePercent = computed(() => Math.round((result.value.confidence || 0) * 100))
const formattedStrategy = computed(() => strategy.value.replace(/\n/g, '<br>'))
const getBarColor = key => ({
  非谣言:'#67c23a',虚构型谣言:'#e74c3c',夸大型谣言:'#f39c12',
  误导型谣言:'#3498db',伪科学型谣言:'#9b59b6'
}[key] || '#409eff')

onMounted(async () => {
  if (!result.value.text) {
    ElMessage.warning('未找到识别结果')
    return router.push('/home')
  }
  try {
    const res = await strategyApi({
      rumor_type: result.value.category,
      rumor_text: result.value.text,
      confidence: result.value.confidence
    })
    strategy.value = res.data.strategy || '暂无治理策略'
  } catch {
    strategy.value = '治理策略生成失败'
  } finally {
    strategyLoading.value = false
  }
})
</script>

<style scoped>
.page{min-height:100vh;background:#f0f4f8}.header{height:64px;padding:0 30px;display:flex;align-items:center;justify-content:space-between;color:#fff;background:linear-gradient(135deg,#667eea,#764ba2)}.header-left{display:flex;gap:12px;align-items:center}.header h1{font-size:22px}.back{color:#fff}main{max-width:900px;margin:0 auto;padding:30px 20px}.card{background:#fff;border-radius:16px;padding:32px;box-shadow:0 4px 20px rgba(0,0,0,.06)}.section{padding-bottom:24px;margin-bottom:28px;border-bottom:1px solid #eee}h3{color:#333;margin-bottom:16px}.text-box,.strategy{background:#f8f9fa;border-left:4px solid #667eea;border-radius:10px;padding:20px;line-height:1.8;color:#555}.source{display:flex;gap:14px;flex-wrap:wrap;margin-top:12px;color:#666;font-size:13px}.source a{color:#667eea}.result-main{display:flex;gap:18px;align-items:center;flex-wrap:wrap}.badge,.risk{padding:9px 22px;border-radius:22px;color:#fff;font-weight:600}.safe{background:#67c23a}.fabricated{background:#e74c3c}.exaggerated{background:#f39c12}.misleading{background:#3498db}.pseudoscience{background:#9b59b6}.risk{background:#e6a23c}.progress{width:300px}.bars{margin-top:20px}.bar-row{display:flex;align-items:center;gap:12px;margin-top:10px}.bar-row>span{width:90px;text-align:right;color:#666;font-size:13px}.track{flex:1;height:16px;background:#eee;border-radius:8px;overflow:hidden}.fill{height:100%;border-radius:8px}.bar-row>strong{width:55px}.loading{padding:20px;color:#999}.strategy{border-left-color:#764ba2}
</style>
