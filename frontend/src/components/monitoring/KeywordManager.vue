<template>
  <section class="card">
    <h2>气象关键词</h2>
    <div class="add-row">
      <el-input v-model="newKeyword" placeholder="输入关键词" @keyup.enter="add" />
      <el-button type="primary" @click="add">新增</el-button>
    </div>
    <div class="keywords">
      <el-tag
        v-for="item in keywords"
        :key="item.id"
        :type="item.enabled ? '' : 'info'"
        closable
        @click="toggle(item)"
        @close.stop="remove(item)"
      >
        {{ item.keyword }} · {{ item.enabled ? '启用' : '停用' }}
      </el-tag>
    </div>
  </section>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  addMonitoringKeywordApi, deleteMonitoringKeywordApi,
  getMonitoringKeywordsApi, updateMonitoringKeywordApi
} from '../../api'

const keywords = ref([])
const newKeyword = ref('')
const load = async () => {
  const res = await getMonitoringKeywordsApi()
  keywords.value = res.data.data || []
}
const add = async () => {
  const value = newKeyword.value.trim()
  if (!value) return ElMessage.warning('请输入关键词')
  await addMonitoringKeywordApi({ keyword: value })
  newKeyword.value = ''
  load()
}
const toggle = async (item) => {
  await updateMonitoringKeywordApi(item.id, { keyword: item.keyword, enabled: item.enabled ? 0 : 1 })
  load()
}
const remove = async (item) => {
  await ElMessageBox.confirm(`确定删除关键词“${item.keyword}”吗？`, '确认删除', { type: 'warning' })
  await deleteMonitoringKeywordApi(item.id)
  load()
}
onMounted(load)
</script>

<style scoped>
.card { background:#fff; border-radius:12px; padding:24px; box-shadow:0 2px 12px rgba(0,0,0,.05); }
h2 { margin-bottom:20px; color:#333; font-size:20px; }
.add-row { display:flex; gap:10px; }
.keywords { display:flex; flex-wrap:wrap; gap:10px; margin-top:18px; }
.keywords :deep(.el-tag) { cursor:pointer; }
</style>
