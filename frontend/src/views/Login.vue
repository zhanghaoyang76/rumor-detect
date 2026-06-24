<template>
  <div class="login-page">
    <div class="login-container">
      <div class="system-title">
        <div class="title-icon">🌤</div>
        <h1>气象谣言识别系统</h1>
        <p class="subtitle">基于人工智能的气象谣言精准识别平台</p>
      </div>
      <div class="login-card">
        <h2>用户登录</h2>
        <el-form :model="form" @submit.prevent="handleLogin" class="login-form">
          <el-form-item>
            <el-input
              v-model="form.username"
              placeholder="请输入账号"
              prefix-icon="User"
              size="large"
            />
          </el-form-item>
          <el-form-item>
            <el-input
              v-model="form.password"
              type="password"
              placeholder="请输入密码"
              prefix-icon="Lock"
              size="large"
              show-password
              @keyup.enter="handleLogin"
            />
          </el-form-item>
          <el-form-item>
            <el-button
              type="primary"
              size="large"
              class="login-btn"
              :loading="loading"
              @click="handleLogin"
            >
              登 录
            </el-button>
          </el-form-item>
        </el-form>
        <div class="register-link">
          还没有账号？<router-link to="/register">立即注册</router-link>
        </div>
      </div>
    </div>
    <div class="bg-decoration">
      <div class="cloud cloud-1">☁️</div>
      <div class="cloud cloud-2">☁️</div>
      <div class="cloud cloud-3">⛅</div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { loginApi } from '../api'

const router = useRouter()
const loading = ref(false)
const form = ref({
  username: '',
  password: ''
})

const handleLogin = async () => {
  if (!form.value.username) {
    ElMessage.warning('请输入账号')
    return
  }
  if (!form.value.password) {
    ElMessage.warning('请输入密码')
    return
  }

  loading.value = true
  try {
    const res = await loginApi({
      username: form.value.username,
      password: form.value.password
    })
    if (res.data.success) {
      localStorage.setItem('isLoggedIn', 'true')
      localStorage.setItem('username', form.value.username)
      localStorage.setItem('isAdmin', res.data.is_admin.toString())
      ElMessage.success('登录成功')
      if (res.data.is_admin === 1) {
        router.push('/admin')
      } else {
        router.push('/home')
      }
    } else {
      ElMessage.error(res.data.message)
    }
  } catch (e) {
    ElMessage.error('登录失败，请检查网络连接')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  position: relative;
  overflow: hidden;
}

.login-container {
  z-index: 10;
  text-align: center;
}

.system-title {
  margin-bottom: 30px;
}

.title-icon {
  font-size: 60px;
  margin-bottom: 10px;
}

.system-title h1 {
  color: #fff;
  font-size: 36px;
  font-weight: 700;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.2);
  letter-spacing: 4px;
}

.subtitle {
  color: rgba(255, 255, 255, 0.85);
  font-size: 16px;
  margin-top: 8px;
  letter-spacing: 2px;
}

.login-card {
  background: rgba(255, 255, 255, 0.95);
  border-radius: 16px;
  padding: 40px 36px;
  width: 420px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
  backdrop-filter: blur(10px);
}

.login-card h2 {
  font-size: 22px;
  color: #333;
  margin-bottom: 28px;
  font-weight: 600;
}

.login-form .el-form-item {
  margin-bottom: 22px;
}

.login-btn {
  width: 100%;
  height: 46px;
  font-size: 16px;
  letter-spacing: 8px;
  border-radius: 8px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
}

.login-btn:hover {
  opacity: 0.9;
}

.register-link {
  margin-top: 16px;
  color: #999;
  font-size: 14px;
}

.register-link a {
  color: #667eea;
  text-decoration: none;
  font-weight: 500;
}

.register-link a:hover {
  text-decoration: underline;
}

.bg-decoration {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

.cloud {
  position: absolute;
  font-size: 80px;
  opacity: 0.15;
}

.cloud-1 {
  top: 8%;
  left: 10%;
  animation: float 8s ease-in-out infinite;
}

.cloud-2 {
  top: 20%;
  right: 15%;
  animation: float 10s ease-in-out infinite reverse;
}

.cloud-3 {
  bottom: 15%;
  left: 20%;
  animation: float 12s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-20px); }
}
</style>
