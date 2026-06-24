<template>
  <div class="monitoring-shell">
    <section class="monitoring-card">
      <div class="toolbar">
        <div>
          <h2>实时网络监测</h2>
          <p>新闻采集 → 气象内容筛选 → 豆包官方核查 → 模型检测</p>
        </div>
        <el-button v-if="isAdmin" type="primary" :loading="collecting" @click="collectNow">
          立即采集
        </el-button>
      </div>
      <div class="status-row">
        <el-tag :type="status.running ? 'warning' : 'success'">
          {{ status.running ? '正在采集' : '采集空闲' }}
        </el-tag>
        <span>最近采集：{{ status.last_run_at || '暂无' }}</span>
        <span v-if="status.last_run_message">{{ status.last_run_message }}</span>
      </div>
    </section>

    <section class="monitoring-card">
      <div class="filters">
        <el-select v-model="filters.platform" clearable placeholder="全部平台" @change="reload">
          <el-option v-for="item in sources" :key="item" :label="item" :value="item" />
        </el-select>
        <el-select v-model="filters.category" clearable placeholder="全部分类" @change="reload">
          <el-option v-for="item in categories" :key="item" :label="item" :value="item" />
        </el-select>
        <el-select v-model="filters.keyword" clearable filterable placeholder="全部关键词" @change="reload">
          <el-option v-for="item in keywords" :key="item.id" :label="item.keyword" :value="item.keyword" />
        </el-select>
      </div>

      <div v-loading="loading" class="list">
        <article v-for="item in records" :key="item.id" class="item" @click="openRecord(item)">
          <div class="item-head">
            <h3>{{ item.title || item.text }}</h3>
            <div>
              <el-tag :type="categoryType(item.category)">{{ item.category || '待检测' }}</el-tag>
              <el-tag class="tag-gap" :type="verificationType(item.verification_status)">
                {{ verificationLabel(item.verification_status) }}
              </el-tag>
            </div>
          </div>
          <p>{{ item.summary }}</p>
          <div v-if="item.article_status === 'failed'" class="warning">
            正文获取失败，已使用标题和摘要检测
          </div>
          <div class="meta">
            <span>{{ item.publish_platform }}</span>
            <span v-if="item.publish_time">{{ item.publish_time }}</span>
            <el-tag v-for="word in item.matched_keywords || []" :key="word" size="small">{{ word }}</el-tag>
            <strong v-if="item.confidence">置信度 {{ (item.confidence * 100).toFixed(1) }}%</strong>
          </div>
        </article>
        <el-empty v-if="!loading && !records.length" description="暂无监测记录" />
      </div>

      <el-pagination
        v-if="total > pageSize"
        v-model:current-page="page"
        class="pagination"
        :page-size="pageSize"
        :total="total"
        layout="prev, pager, next"
        @current-change="loadRecords"
      />
    </section>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  collectNowApi,
  getMonitoringKeywordsApi,
  getMonitoringRecordApi,
  getMonitoringRecordsApi,
  getMonitoringStatusApi,
  retryMonitoringRecordApi
} from '../../api'

const router = useRouter()
const isAdmin = localStorage.getItem('isAdmin') === '1'
const records = ref([])
const keywords = ref([])
const status = ref({})
const loading = ref(false)
const collecting = ref(false)
const total = ref(0)
const page = ref(1)
const pageSize = 20
const filters = reactive({ platform: '', category: '', keyword: '' })
const sources = ['百度热搜', '今日头条', '澎湃新闻', '中国气象局', '中国天气网']
const categories = ['非谣言', '虚构型谣言', '夸大型谣言', '误导型谣言', '伪科学型谣言', '核查失败']

const categoryType = (value) => ({
  非谣言: 'success', 虚构型谣言: 'danger', 夸大型谣言: 'warning',
  误导型谣言: 'primary', 伪科学型谣言: 'info', 核查失败: 'danger'
}[value] || 'info')
const verificationLabel = (value) => ({
  official: '官方已核实', model: '模型检测', failed: '官方核查失败'
}[value] || '待核查')
const verificationType = (value) => ({
  official: 'success', model: 'primary', failed: 'danger'
}[value] || 'info')

const loadStatus = async () => {
  const res = await getMonitoringStatusApi()
  status.value = res.data.data || {}
}
const loadKeywords = async () => {
  const res = await getMonitoringKeywordsApi()
  keywords.value = (res.data.data || []).filter(item => item.enabled === 1)
}
const loadRecords = async () => {
  loading.value = true
  try {
    const res = await getMonitoringRecordsApi({ ...filters, page: page.value, page_size: pageSize })
    records.value = res.data.data.items || []
    total.value = res.data.data.total || 0
  } catch {
    ElMessage.error('获取网络监测记录失败')
  } finally {
    loading.value = false
  }
}
const reload = () => {
  page.value = 1
  loadRecords()
}
const collectNow = async () => {
  collecting.value = true
  try {
    const res = await collectNowApi()
    ElMessage.success(res.data.message || '采集完成')
    await Promise.all([loadStatus(), loadRecords()])
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '采集失败')
  } finally {
    collecting.value = false
  }
}
const openRecord = async (item) => {
  let detail = item
  if (typeof item.id === 'number') {
    const res = await getMonitoringRecordApi(item.id)
    detail = res.data.data
  }
  if (detail.verification_status === 'failed') {
    if (!isAdmin) return ElMessage.warning('官方核查失败，请稍后重试')
    try {
      await ElMessageBox.confirm('是否立即重新核查该记录？', '重新核查', { type: 'warning' })
      const res = await retryMonitoringRecordApi(detail.id)
      detail = res.data.data
      await loadRecords()
    } catch (error) {
      if (error !== 'cancel') ElMessage.error(error.response?.data?.detail || '重新核查失败')
      return
    }
  }
  if (detail.verification_status === 'official') {
    localStorage.setItem('notRumorInfo', JSON.stringify({
      text: detail.text,
      publish_time: detail.official_publish_time || detail.publish_time,
      platform: detail.official_platform || detail.publish_platform,
      url: detail.official_url || detail.publish_url
    }))
    return router.push('/not-rumor')
  }
  localStorage.setItem('predictResult', JSON.stringify({ ...detail, record_source: 'network' }))
  router.push('/result')
}

onMounted(() => Promise.all([loadStatus(), loadKeywords(), loadRecords()]))
</script>

<style scoped>
.monitoring-shell { display: flex; flex-direction: column; gap: 18px; }
.monitoring-card { background: #fff; border-radius: 16px; padding: 24px; box-shadow: 0 4px 20px rgba(0,0,0,.06); }
.toolbar, .status-row, .filters, .item-head, .meta { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.toolbar, .item-head { justify-content: space-between; }
.toolbar h2 { color: #333; font-size: 20px; }
.toolbar p { color: #999; font-size: 13px; margin-top: 6px; }
.list { display: flex; flex-direction: column; gap: 12px; margin-top: 18px; min-height: 120px; }
.item { border: 1px solid #ebeef5; border-radius: 12px; padding: 16px; cursor: pointer; transition: .2s; }
.item:hover { border-color: #667eea; box-shadow: 0 6px 18px rgba(102,126,234,.12); transform: translateY(-1px); }
.item h3 { color: #333; font-size: 16px; line-height: 1.6; }
.item > p { color: #777; font-size: 13px; line-height: 1.7; margin: 8px 0 12px; }
.meta { color: #999; font-size: 12px; }
.tag-gap { margin-left: 8px; }
.warning { color: #e6a23c; background: #fdf6ec; border-radius: 6px; padding: 7px 10px; margin-bottom: 12px; font-size: 12px; }
.pagination { justify-content: flex-end; margin-top: 18px; }
</style>
