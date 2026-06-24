<template>
  <div class="admin-page">
    <header class="header">
      <div class="header-content">
        <div class="header-left">
          <span class="header-icon">🌤</span>
          <h1>气象谣言识别系统 - 管理后台</h1>
        </div>
        <div class="header-right">
          <span class="user-info">管理员：{{ username }}</span>
          <el-button type="danger" text style="color:#fff" @click="handleLogout">退出登录</el-button>
        </div>
      </div>
    </header>

    <div class="admin-body">
      <aside class="sidebar">
        <div class="sidebar-menu">
          <div
            class="menu-item"
            :class="{ active: activeMenu === 'users' }"
            @click="activeMenu = 'users'"
          >
            <el-icon><User /></el-icon>
            <span>用户管理</span>
          </div>
          <div
            class="menu-item"
            :class="{ active: activeMenu === 'science' }"
            @click="activeMenu = 'science'"
          >
            <el-icon><Document /></el-icon>
            <span>科普内容管理</span>
          </div>
          <div
            class="menu-item"
            :class="{ active: activeMenu === 'monitoring' }"
            @click="activeMenu = 'monitoring'"
          >
            <span>📡</span>
            <span>网络监测</span>
          </div>
        </div>
      </aside>

      <main class="content-area">
        <div v-if="activeMenu === 'users'" class="user-management">
          <div class="section-header">
            <h2>用户管理</h2>
          </div>
          <el-table :data="users" stripe style="width: 100%" border>
            <el-table-column prop="id" label="ID" width="80" />
            <el-table-column prop="username" label="账号" width="180" />
            <el-table-column prop="password" label="密码" width="180" />
            <el-table-column label="身份" width="120">
              <template #default="scope">
                <el-tag :type="scope.row.is_admin === 1 ? 'danger' : 'info'">
                  {{ scope.row.is_admin === 1 ? '管理员' : '普通用户' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" min-width="200">
              <template #default="scope">
                <el-button size="small" type="primary" @click="editUser(scope.row)">编辑</el-button>
                <el-button size="small" type="danger" @click="deleteUser(scope.row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <div v-if="activeMenu === 'science'" class="science-management">
          <div class="section-header">
            <h2>科普内容管理</h2>
            <el-button type="primary" @click="addScience">新增内容</el-button>
          </div>
          <el-table :data="scienceList" stripe style="width: 100%" border>
            <el-table-column prop="id" label="ID" width="80" />
            <el-table-column prop="title" label="标题" width="200" />
            <el-table-column prop="category" label="类别" width="120">
              <template #default="scope">
                <el-tag :type="getCategoryTagType(scope.row.category)">
                  {{ scope.row.category }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="content" label="内容" show-overflow-tooltip />
            <el-table-column label="操作" width="180">
              <template #default="scope">
                <el-button size="small" type="primary" @click="editScience(scope.row)">编辑</el-button>
                <el-button size="small" type="danger" @click="deleteScience(scope.row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
        <div v-if="activeMenu === 'monitoring'" class="monitoring-management">
          <MonitoringSettings />
          <KeywordManager />
        </div>
      </main>
    </div>

    <el-dialog v-model="userDialogVisible" :title="userDialogTitle" width="450px">
      <el-form :model="userForm" label-width="80px">
        <el-form-item label="账号">
          <el-input v-model="userForm.username" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="userForm.password" />
        </el-form-item>
        <el-form-item label="身份">
          <el-select v-model="userForm.is_admin" style="width: 100%">
            <el-option label="普通用户" :value="0" />
            <el-option label="管理员" :value="1" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="userDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveUser">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="scienceDialogVisible" :title="scienceDialogTitle" width="600px">
      <el-form :model="scienceForm" label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="scienceForm.title" />
        </el-form-item>
        <el-form-item label="类别">
          <el-select v-model="scienceForm.category" style="width: 100%">
            <el-option label="虚构型" value="虚构型" />
            <el-option label="夸大型" value="夸大型" />
            <el-option label="误导型" value="误导型" />
            <el-option label="伪科学型" value="伪科学型" />
          </el-select>
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="scienceForm.content" type="textarea" :rows="8" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="scienceDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveScience">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { User, Document } from '@element-plus/icons-vue'
import MonitoringSettings from '../components/monitoring/MonitoringSettings.vue'
import KeywordManager from '../components/monitoring/KeywordManager.vue'
import {
  getUsersApi, updateUserApi, deleteUserApi,
  getScienceListApi, addScienceApi, updateScienceApi, deleteScienceApi
} from '../api'

const router = useRouter()
const username = ref(localStorage.getItem('username') || '管理员')
const activeMenu = ref('users')

const users = ref([])
const userDialogVisible = ref(false)
const userDialogTitle = ref('编辑用户')
const userForm = ref({ id: 0, username: '', password: '', is_admin: 0 })

const scienceList = ref([])
const scienceDialogVisible = ref(false)
const scienceDialogTitle = ref('编辑科普内容')
const scienceForm = ref({ id: 0, title: '', content: '', category: '' })
const isScienceEdit = ref(false)

const getCategoryTagType = (category) => {
  const map = { '虚构型': 'danger', '夸大型': 'warning', '误导型': '', '伪科学型': 'success' }
  return map[category] || 'info'
}

const loadUsers = async () => {
  try {
    const res = await getUsersApi()
    if (res.data.success) {
      users.value = res.data.data
    }
  } catch (e) {
    ElMessage.error('获取用户列表失败')
  }
}

const loadScience = async () => {
  try {
    const res = await getScienceListApi()
    if (res.data.success) {
      scienceList.value = res.data.data
    }
  } catch (e) {
    ElMessage.error('获取科普内容失败')
  }
}

const editUser = (row) => {
  userDialogTitle.value = '编辑用户'
  userForm.value = { ...row }
  userDialogVisible.value = true
}

const saveUser = async () => {
  try {
    const res = await updateUserApi(userForm.value.id, {
      username: userForm.value.username,
      password: userForm.value.password,
      is_admin: userForm.value.is_admin
    })
    if (res.data.success) {
      ElMessage.success('修改成功')
      userDialogVisible.value = false
      loadUsers()
    } else {
      ElMessage.error('修改失败')
    }
  } catch (e) {
    ElMessage.error('修改失败')
  }
}

const deleteUser = async (row) => {
  try {
    await ElMessageBox.confirm(`确定要删除用户 "${row.username}" 吗？`, '确认删除', {
      type: 'warning'
    })
    const res = await deleteUserApi(row.id)
    if (res.data.success) {
      ElMessage.success('删除成功')
      loadUsers()
    }
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const addScience = () => {
  scienceDialogTitle.value = '新增科普内容'
  scienceForm.value = { id: 0, title: '', content: '', category: '' }
  isScienceEdit.value = false
  scienceDialogVisible.value = true
}

const editScience = (row) => {
  scienceDialogTitle.value = '编辑科普内容'
  scienceForm.value = { ...row }
  isScienceEdit.value = true
  scienceDialogVisible.value = true
}

const saveScience = async () => {
  try {
    if (isScienceEdit.value) {
      const res = await updateScienceApi(scienceForm.value.id, {
        title: scienceForm.value.title,
        content: scienceForm.value.content,
        category: scienceForm.value.category
      })
      if (res.data.success) {
        ElMessage.success('修改成功')
      }
    } else {
      const res = await addScienceApi({
        title: scienceForm.value.title,
        content: scienceForm.value.content,
        category: scienceForm.value.category
      })
      if (res.data.success) {
        ElMessage.success('添加成功')
      }
    }
    scienceDialogVisible.value = false
    loadScience()
  } catch (e) {
    ElMessage.error('保存失败')
  }
}

const deleteScience = async (row) => {
  try {
    await ElMessageBox.confirm(`确定要删除 "${row.title}" 吗？`, '确认删除', {
      type: 'warning'
    })
    const res = await deleteScienceApi(row.id)
    if (res.data.success) {
      ElMessage.success('删除成功')
      loadScience()
    }
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const handleLogout = () => {
  localStorage.removeItem('isLoggedIn')
  localStorage.removeItem('username')
  localStorage.removeItem('isAdmin')
  router.push('/')
}

onMounted(() => {
  loadUsers()
  loadScience()
})
</script>

<style scoped>
.admin-page {
  min-height: 100vh;
  background: #f0f4f8;
  display: flex;
  flex-direction: column;
}

.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  padding: 0 30px;
  height: 64px;
  display: flex;
  align-items: center;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.15);
}

.header-content {
  width: 100%;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-icon {
  font-size: 28px;
}

.header-left h1 {
  font-size: 20px;
  font-weight: 600;
  letter-spacing: 2px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.user-info {
  font-size: 14px;
  opacity: 0.9;
}

.admin-body {
  flex: 1;
  display: flex;
}

.sidebar {
  width: 220px;
  background: #fff;
  box-shadow: 2px 0 12px rgba(0, 0, 0, 0.05);
  padding-top: 20px;
}

.sidebar-menu {
  display: flex;
  flex-direction: column;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 16px 24px;
  cursor: pointer;
  color: #666;
  font-size: 15px;
  transition: all 0.3s;
  border-left: 3px solid transparent;
}

.menu-item:hover {
  background: #f5f7fa;
  color: #667eea;
}

.menu-item.active {
  background: linear-gradient(90deg, rgba(102, 126, 234, 0.1), transparent);
  color: #667eea;
  border-left-color: #667eea;
  font-weight: 600;
}

.content-area {
  flex: 1;
  padding: 24px;
  overflow: auto;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-header h2 {
  font-size: 20px;
  color: #333;
}

.user-management,
.science-management {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.monitoring-management {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 20px;
}

@media (max-width: 900px) {
  .monitoring-management {
    grid-template-columns: 1fr;
  }
}
</style>
