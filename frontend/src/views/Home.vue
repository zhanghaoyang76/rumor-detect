<template>
  <div class="home-page">
    <header class="header">
      <div class="header-content">
        <div class="header-left"><span class="header-icon">🌤</span><h1>气象谣言识别系统</h1></div>
        <div class="header-right">
          <span class="user-info">欢迎，{{ username }}</span>
          <el-button type="danger" text class="logout" @click="handleLogout">退出登录</el-button>
        </div>
      </div>
    </header>

    <main class="main-content">
      <el-tabs v-model="activeTab" class="home-tabs">
        <el-tab-pane label="手动检测" name="manual">
          <section class="input-section">
            <h2>输入气象信息进行识别</h2>
            <p class="desc">支持文字输入与图片 OCR，系统会优先联网核查官方发布，再进行模型分类。</p>
            <el-input v-model="rumorText" type="textarea" :rows="6" placeholder="请输入气象信息..." />
            <div class="action-bar">
              <el-upload :auto-upload="false" :show-file-list="false" accept="image/*" :on-change="handleImageUpload">
                <el-button type="success" :loading="ocrLoading"><el-icon><Upload /></el-icon>上传图片识别文字</el-button>
              </el-upload>
              <el-button type="primary" size="large" class="query-btn" :loading="predictLoading" :disabled="!rumorText.trim()" @click="handlePredict">
                <el-icon><Search /></el-icon>开始识别
              </el-button>
            </div>
          </section>

          <section class="categories-section">
            <h2>谣言类型科普</h2>
            <p class="desc">点击卡片了解不同类型谣言的特征和识别方法</p>
            <div class="category-cards">
              <div v-for="cat in categories" :key="cat.category" class="category-card" :class="cat.className" @click="showCategoryDetail(cat)">
                <div class="card-icon">{{ cat.icon }}</div>
                <h3>{{ cat.category }}</h3>
                <p>{{ cat.brief }}</p>
              </div>
            </div>
          </section>
        </el-tab-pane>
        <el-tab-pane label="网络监测" name="monitoring">
          <MonitoringPanel />
        </el-tab-pane>
      </el-tabs>
    </main>

    <footer class="footer">
      <a href="http://www.cma.gov.cn" target="_blank" rel="noopener noreferrer">🌐 访问中国气象局官方网站</a>
    </footer>
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="600px">
      <div class="dialog-content" v-html="dialogContent"></div>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Search, Upload } from '@element-plus/icons-vue'
import MonitoringPanel from '../components/monitoring/MonitoringPanel.vue'
import {
  getCategoriesApi, getCategoryDetailApi, ocrApi,
  predictApi, verifyOfficialApi
} from '../api'

const router = useRouter()
const activeTab = ref('manual')
const username = ref(localStorage.getItem('username') || '用户')
const rumorText = ref('')
const predictLoading = ref(false)
const ocrLoading = ref(false)
const dialogVisible = ref(false)
const dialogTitle = ref('')
const dialogContent = ref('')
const categories = ref([
  { category: '虚构型谣言', icon: '🎭', brief: '完全捏造的气象信息', className: 'card-fabricated' },
  { category: '夸大型谣言', icon: '📢', brief: '夸大气象现象的程度', className: 'card-exaggerated' },
  { category: '误导型谣言', icon: '🔄', brief: '错误解读气象信息', className: 'card-misleading' },
  { category: '伪科学型谣言', icon: '🔬', brief: '用伪科学解释气象', className: 'card-pseudoscience' }
])

onMounted(async () => {
  try {
    const res = await getCategoriesApi()
    categories.value = categories.value.map(cat => {
      const match = res.data.data?.find(item => item.category === cat.category)
      return match ? { ...cat, ...match } : cat
    })
  } catch (error) {
    console.error('获取科普内容失败', error)
  }
})

const handlePredict = async () => {
  if (!rumorText.value.trim()) return
  predictLoading.value = true
  try {
    const verifyRes = await verifyOfficialApi({ text: rumorText.value })
    if (verifyRes.data.success && verifyRes.data.found) {
      localStorage.setItem('notRumorInfo', JSON.stringify({
        text: rumorText.value,
        publish_time: verifyRes.data.publish_time || '',
        platform: verifyRes.data.platform || '',
        url: verifyRes.data.url || ''
      }))
      return router.push('/not-rumor')
    }
    if (verifyRes.data.verification_error) {
      ElMessage.error('官方联网核查失败，请稍后重试')
      return
    }
    const res = await predictApi({ text: rumorText.value })
    localStorage.setItem('predictResult', JSON.stringify({
      text: rumorText.value,
      category: res.data.category,
      confidence: res.data.confidence,
      risk_level: res.data.risk_level,
      all_confidences: res.data.all_confidences
    }))
    router.push('/result')
  } catch {
    ElMessage.error('识别失败，请检查服务连接')
  } finally {
    predictLoading.value = false
  }
}
const handleImageUpload = async (file) => {
  ocrLoading.value = true
  try {
    const formData = new FormData()
    formData.append('file', file.raw)
    const res = await ocrApi(formData)
    if (res.data.success && res.data.text) rumorText.value = res.data.text
    else ElMessage.warning('未能识别到文字')
  } finally {
    ocrLoading.value = false
  }
}
const showCategoryDetail = async (cat) => {
  dialogTitle.value = cat.title || cat.category
  if (cat.content) dialogContent.value = cat.content.replace(/\n/g, '<br>')
  else {
    const res = await getCategoryDetailApi(cat.category)
    dialogContent.value = res.data.data?.[0]?.content?.replace(/\n/g, '<br>') || '暂无内容'
  }
  dialogVisible.value = true
}
const handleLogout = () => {
  localStorage.clear()
  router.push('/')
}
</script>

<style scoped>
.home-page { min-height:100vh; background:#f0f4f8; display:flex; flex-direction:column; }
.header { height:64px; padding:0 30px; display:flex; align-items:center; color:#fff; background:linear-gradient(135deg,#667eea,#764ba2); box-shadow:0 2px 12px rgba(0,0,0,.15); }
.header-content { width:100%; display:flex; align-items:center; justify-content:space-between; }
.header-left,.header-right { display:flex; align-items:center; gap:12px; }
.header-icon { font-size:28px; }
.header h1 { font-size:22px; letter-spacing:2px; }
.user-info { font-size:14px; opacity:.9; }
.logout { color:#fff; }
.main-content { flex:1; width:100%; max-width:960px; margin:0 auto; padding:30px 20px; }
.home-tabs :deep(.el-tabs__header) { background:#fff; border-radius:12px; padding:0 20px; box-shadow:0 2px 12px rgba(0,0,0,.05); }
.input-section { background:#fff; border-radius:16px; padding:32px; box-shadow:0 4px 20px rgba(0,0,0,.06); margin-bottom:30px; }
h2 { color:#333; font-size:20px; margin-bottom:8px; }
.desc { color:#999; font-size:14px; margin-bottom:20px; }
.action-bar { display:flex; align-items:center; justify-content:space-between; margin-top:16px; }
.query-btn { height:44px; padding:0 32px; border:0; border-radius:8px; background:linear-gradient(135deg,#667eea,#764ba2); }
.category-cards { display:grid; grid-template-columns:repeat(4,1fr); gap:16px; }
.category-card { background:#fff; border:2px solid transparent; border-radius:12px; padding:24px 16px; text-align:center; cursor:pointer; box-shadow:0 2px 12px rgba(0,0,0,.05); transition:.3s; }
.category-card:hover { transform:translateY(-4px); box-shadow:0 8px 24px rgba(0,0,0,.1); }
.card-fabricated:hover{border-color:#e74c3c}.card-exaggerated:hover{border-color:#f39c12}.card-misleading:hover{border-color:#3498db}.card-pseudoscience:hover{border-color:#9b59b6}
.card-icon { font-size:40px; margin-bottom:12px; }
.category-card h3 { font-size:16px; color:#333; margin-bottom:8px; }
.category-card p { color:#999; font-size:13px; }
.footer { text-align:center; padding:20px; background:#fff; border-top:1px solid #eee; }
.footer a { color:#667eea; text-decoration:none; }
.dialog-content { line-height:2; color:#555; }
@media(max-width:768px){.category-cards{grid-template-columns:repeat(2,1fr)}.action-bar{gap:12px;flex-wrap:wrap}}
</style>
