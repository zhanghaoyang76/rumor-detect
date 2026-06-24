<template>
  <div class="register-page">
    <div class="register-container">
      <div class="system-title">
        <div class="title-icon">🌤</div>
        <h1>气象谣言识别系统</h1>
        <p class="subtitle">用户注册</p>
      </div>
      <div class="register-card">
        <h2>注册新账号</h2>
        <el-form :model="form" @submit.prevent="handleRegister" class="register-form">
          <el-form-item label="用户类型">
            <el-radio-group v-model="form.is_admin" class="role-radio">
              <el-radio :value="0" size="large">普通用户</el-radio>
              <el-radio :value="1" size="large">管理员</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item v-if="form.is_admin === 1">
            <el-input
              v-model="form.admin_code"
              placeholder="请输入管理员内部识别码"
              prefix-icon="Key"
              size="large"
            />
          </el-form-item>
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
            />
          </el-form-item>
          <el-form-item>
            <el-input
              v-model="form.confirmPassword"
              type="password"
              placeholder="请确认密码"
              prefix-icon="Lock"
              size="large"
              show-password
              @keyup.enter="handleRegister"
            />
          </el-form-item>
          <el-form-item>
            <el-button
              type="primary"
              size="large"
              class="register-btn"
              :loading="loading"
              @click="handleRegister"
            >
              注 册
            </el-button>
          </el-form-item>
        </el-form>
        <div class="login-link">
          已有账号？<router-link to="/">返回登录</router-link>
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
import { registerApi } from '../api'

const router = useRouter()
const loading = ref(false)
const form = ref({
  username: '',
  password: '',
  confirmPassword: '',
  is_admin: 0,
  admin_code: ''
})

const handleRegister = async () => {
  if (!form.value.username) {
    ElMessage.warning('请输入账号')
    return
  }
  if (!form.value.password) {
    ElMessage.warning('请输入密码')
    return
  }
  if (form.value.password !== form.value.confirmPassword) {
    ElMessage.warning('两次输入的密码不一致')
    return
  }
  if (form.value.is_admin === 1 && !form.value.admin_code) {
    ElMessage.warning('请输入管理员内部识别码')
    return
  }

  loading.value = true
  try {
    const res = await registerApi({
      username: form.value.username,
      password: form.value.password,
      is_admin: form.value.is_admin,
      admin_code: form.value.admin_code
    })
    if (res.data.success) {
      ElMessage.success('注册成功，请登录')
      router.push('/')
    } else {
      ElMessage.error(res.data.message)
    }
  } catch (e) {
    ElMessage.error('注册失败，请检查网络连接')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.register-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  position: relative;
  overflow: hidden;
}

.register-container {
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

.register-card {
  background: rgba(255, 255, 255, 0.95);
  border-radius: 16px;
  padding: 40px 36px;
  width: 420px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
}

.register-card h2 {
  font-size: 22px;
  color: #333;
  margin-bottom: 24px;
  font-weight: 600;
}

.register-form .el-form-item {
  margin-bottom: 18px;
}

.role-radio {
  width: 100%;
}

.register-btn {
  width: 100%;
  height: 46px;
  font-size: 16px;
  letter-spacing: 8px;
  border-radius: 8px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
}

.register-btn:hover {
  opacity: 0.9;
}

.login-link {
  margin-top: 16px;
  color: #999;
  font-size: 14px;
}

.login-link a {
  color: #667eea;
  text-decoration: none;
  font-weight: 500;
}

.login-link a:hover {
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
