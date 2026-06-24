<template>
  <div class="page">
    <header class="header">
      <div class="header-left"><span>🌤</span><h1>气象谣言识别系统</h1></div>
      <el-button text class="back" @click="router.push('/home')">← 返回主页</el-button>
    </header>
    <main>
      <section class="card">
        <div class="icon">✅</div>
        <h2>该内容为官方发布信息，非谣言</h2>
        <div class="text">{{ info.text }}</div>
        <div class="official">
          <p v-if="info.publish_time"><strong>发布时间：</strong>{{ info.publish_time }}</p>
          <p v-if="info.platform"><strong>发布平台：</strong>{{ info.platform }}</p>
          <p v-if="info.url"><strong>官方网址：</strong><a :href="info.url" target="_blank">{{ info.url }}</a></p>
        </div>
      </section>
    </main>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

const router = useRouter()
const info = ref(JSON.parse(localStorage.getItem('notRumorInfo') || '{}'))
onMounted(() => {
  if (!info.value.text) {
    ElMessage.warning('未找到官方核查结果')
    router.push('/home')
  }
})
</script>

<style scoped>
.page { min-height:100vh; background:#f0f4f8; }
.header { height:64px; padding:0 30px; display:flex; align-items:center; justify-content:space-between; color:#fff; background:linear-gradient(135deg,#667eea,#764ba2); }
.header-left { display:flex; align-items:center; gap:12px; }
.header-left h1 { font-size:22px; }
.back { color:#fff; }
main { max-width:960px; margin:0 auto; padding:48px 20px; }
.card { background:#fff; border-radius:16px; padding:50px 40px; box-shadow:0 4px 20px rgba(0,0,0,.06); text-align:center; }
.icon { font-size:80px; }
h2 { color:#55bd32; font-size:30px; margin:22px 0 30px; }
.text { text-align:left; background:#f8f9fa; border-left:4px solid #67c23a; border-radius:10px; padding:20px; line-height:1.8; color:#555; }
.official { margin-top:28px; text-align:left; background:#eff9e9; border:1px solid #b9e3a7; border-radius:12px; padding:24px; color:#555; }
.official p + p { margin-top:14px; }
.official strong { display:inline-block; min-width:90px; color:#333; }
.official a { color:#667eea; word-break:break-all; }
</style>
