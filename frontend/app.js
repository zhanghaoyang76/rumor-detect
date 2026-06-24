const { createApp, ref, computed, onMounted, reactive } = Vue;
const { createRouter, createWebHistory } = VueRouter;
const { ElMessage, ElMessageBox } = ElementPlus;

const api = axios.create({ baseURL: '/api', timeout: 120000 });

const Login = {
  template: `
    <div class="login-page">
      <div style="z-index:10;text-align:center">
        <div class="system-title">
          <div class="title-icon">🌤</div>
          <h1>气象谣言识别系统</h1>
          <p class="subtitle">基于人工智能的气象谣言精准识别平台</p>
        </div>
        <div class="auth-card">
          <h2>用户登录</h2>
          <el-form :model="form" class="login-form">
            <el-form-item>
              <el-input v-model="form.username" placeholder="请输入账号" size="large">
                <template #prefix><el-icon><User /></el-icon></template>
              </el-input>
            </el-form-item>
            <el-form-item>
              <el-input v-model="form.password" type="password" placeholder="请输入密码" size="large" show-password @keyup.enter="handleLogin">
                <template #prefix><el-icon><Lock /></el-icon></template>
              </el-input>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" size="large" class="auth-btn" :loading="loading" @click="handleLogin">登 录</el-button>
            </el-form-item>
          </el-form>
          <div class="auth-link">还没有账号？<a @click="$router.push('/register')">立即注册</a></div>
        </div>
      </div>
      <div class="cloud cloud-1">☁️</div>
      <div class="cloud cloud-2">☁️</div>
      <div class="cloud cloud-3">⛅</div>
    </div>
  `,
  setup() {
    const form = ref({ username: '', password: '' });
    const loading = ref(false);
    const router = VueRouter.useRouter();

    const handleLogin = async () => {
      if (!form.value.username) { ElMessage.warning('请输入账号'); return; }
      if (!form.value.password) { ElMessage.warning('请输入密码'); return; }
      loading.value = true;
      try {
        const res = await api.post('/login', form.value);
        if (res.data.success) {
          localStorage.setItem('isLoggedIn', 'true');
          localStorage.setItem('username', form.value.username);
          localStorage.setItem('isAdmin', String(res.data.is_admin));
          ElMessage.success('登录成功');
          router.push(res.data.is_admin === 1 ? '/admin' : '/home');
        } else {
          ElMessage.error(res.data.message);
        }
      } catch (e) { ElMessage.error('登录失败，请检查网络连接'); }
      finally { loading.value = false; }
    };
    return { form, loading, handleLogin };
  }
};

const Register = {
  template: `
    <div class="register-page">
      <div style="z-index:10;text-align:center">
        <div class="system-title">
          <div class="title-icon">🌤</div>
          <h1>气象谣言识别系统</h1>
          <p class="subtitle">用户注册</p>
        </div>
        <div class="auth-card">
          <h2>注册新账号</h2>
          <el-form :model="form">
            <el-form-item label="用户类型">
              <el-radio-group v-model="form.is_admin">
                <el-radio :value="0" size="large">普通用户</el-radio>
                <el-radio :value="1" size="large">管理员</el-radio>
              </el-radio-group>
            </el-form-item>
            <el-form-item v-if="form.is_admin === 1">
              <el-input v-model="form.admin_code" placeholder="请输入管理员内部识别码" size="large">
                <template #prefix><el-icon><Key /></el-icon></template>
              </el-input>
            </el-form-item>
            <el-form-item>
              <el-input v-model="form.username" placeholder="请输入账号" size="large">
                <template #prefix><el-icon><User /></el-icon></template>
              </el-input>
            </el-form-item>
            <el-form-item>
              <el-input v-model="form.password" type="password" placeholder="请输入密码" size="large" show-password>
                <template #prefix><el-icon><Lock /></el-icon></template>
              </el-input>
            </el-form-item>
            <el-form-item>
              <el-input v-model="form.confirmPassword" type="password" placeholder="请确认密码" size="large" show-password @keyup.enter="handleRegister">
                <template #prefix><el-icon><Lock /></el-icon></template>
              </el-input>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" size="large" class="auth-btn" :loading="loading" @click="handleRegister">注 册</el-button>
            </el-form-item>
          </el-form>
          <div class="auth-link">已有账号？<a @click="$router.push('/')">返回登录</a></div>
        </div>
      </div>
      <div class="cloud cloud-1">☁️</div>
      <div class="cloud cloud-2">☁️</div>
      <div class="cloud cloud-3">⛅</div>
    </div>
  `,
  setup() {
    const form = ref({ username: '', password: '', confirmPassword: '', is_admin: 0, admin_code: '' });
    const loading = ref(false);
    const router = VueRouter.useRouter();

    const handleRegister = async () => {
      if (!form.value.username) { ElMessage.warning('请输入账号'); return; }
      if (!form.value.password) { ElMessage.warning('请输入密码'); return; }
      if (form.value.password !== form.value.confirmPassword) { ElMessage.warning('两次密码不一致'); return; }
      if (form.value.is_admin === 1 && !form.value.admin_code) { ElMessage.warning('请输入管理员识别码'); return; }
      loading.value = true;
      try {
        const res = await api.post('/register', form.value);
        if (res.data.success) { ElMessage.success('注册成功，请登录'); router.push('/'); }
        else { ElMessage.error(res.data.message); }
      } catch (e) { ElMessage.error('注册失败'); }
      finally { loading.value = false; }
    };
    return { form, loading, handleRegister };
  }
};

const Home = {
  template: `
    <div class="home-page">
      <header class="page-header">
        <div class="header-content">
          <div class="header-left"><span class="icon">🌤</span><h1>气象谣言识别系统</h1></div>
          <div class="header-right">
            <span class="user-info">欢迎，{{ username }}</span>
            <el-button type="danger" text style="color:#fff" @click="handleLogout">退出登录</el-button>
          </div>
        </div>
      </header>
      <main class="main-content">
        <div class="input-section">
          <h2>输入气象信息进行识别</h2>
          <p class="input-desc">请在下方输入您想要识别的气象信息，系统将为您判断是否为谣言及其类型</p>
          <el-input v-model="rumorText" type="textarea" :rows="6" placeholder="请输入想要识别的气象谣言内容..." resize="vertical" />
          <div class="action-bar">
            <div class="action-left">
              <el-upload :auto-upload="false" :show-file-list="false" accept="image/*" :on-change="handleImageUpload">
                <el-button type="success" :loading="ocrLoading">📷 上传图片识别文字</el-button>
              </el-upload>
              <el-upload :auto-upload="false" :show-file-list="false" accept="video/*" :on-change="handleVideoUpload">
                <el-button type="warning" :loading="videoLoading">🎬 上传视频识别文字</el-button>
              </el-upload>
            </div>
            <el-button type="primary" size="large" class="query-btn" :loading="predictLoading" :disabled="!rumorText.trim()" @click="handlePredict">🔍 开始识别</el-button>
          </div>
          <div class="example-section">
            <h4>输入示例：</h4>
            <div class="example-items">
              <div class="example-item text-example" @click="useTextExample1">
                <span class="example-icon">📝</span>
                <span class="example-text">人工增雨会造成长期干旱破坏大气层</span>
                <el-button size="small" type="primary" link>使用</el-button>
              </div>
              <div class="example-item text-example" @click="useTextExample2">
                <span class="example-icon">📝</span>
                <span class="example-text">海南省气象台2026年05月19日16时59分发布海上雷雨大风黄色预警信号...</span>
                <el-button size="small" type="primary" link>使用</el-button>
              </div>
              <div class="example-item image-example" @click="showExampleImage">
                <span class="example-icon">🖼️</span>
                <span class="example-text">图片示例：有文字测试图片（点击查看）</span>
                <el-button size="small" type="primary" link>查看</el-button>
              </div>
            </div>
          </div>
        </div>
        <div class="network-section">
          <div class="network-header">
            <div>
              <h2>实时网络监测</h2>
              <p class="network-desc">采集新闻热搜中的气象内容，依次进行关键词筛选、豆包官方核查和模型检测</p>
            </div>
            <el-button type="primary" size="large" class="query-btn" :loading="collectLoading" @click="startCollection">
              🌐 {{ collectLoading ? '正在采集检测' : '开始网络采集' }}
            </el-button>
          </div>
          <div class="network-status">
            <el-tag :type="monitorStatus.running ? 'warning' : 'success'">
              {{ monitorStatus.running ? '正在采集' : '采集空闲' }}
            </el-tag>
            <span>最近采集：{{ monitorStatus.last_run_at || '暂无' }}</span>
            <span v-if="monitorStatus.last_run_message">{{ monitorStatus.last_run_message }}</span>
          </div>
          <div v-loading="recordsLoading" class="network-list">
            <div v-for="item in networkRecords" :key="item.id" class="network-item" @click="openNetworkRecord(item)">
              <div class="network-item-head">
                <h3>{{ item.title || item.text }}</h3>
                <div>
                  <el-tag :type="item.category === '非谣言' ? 'success' : item.verification_status === 'failed' ? 'info' : 'danger'">
                    {{ item.category || '待检测' }}
                  </el-tag>
                </div>
              </div>
              <p class="network-summary">{{ item.summary || item.text }}</p>
              <div class="network-meta">
                <span>{{ item.publish_platform || '网络新闻' }}</span>
                <span v-if="item.publish_time">{{ item.publish_time }}</span>
                <span v-if="item.verification_status === 'official'">✅ 已找到权威原文</span>
                <span v-else-if="item.confidence">模型概率：{{ (item.confidence * 100).toFixed(1) }}%</span>
              </div>
            </div>
            <el-empty v-if="!recordsLoading && !networkRecords.length" description="暂无气象网络检测记录，点击上方按钮开始采集" />
          </div>
        </div>
        <div class="categories-section">
          <h2>谣言类型科普</h2>
          <p class="section-desc">点击下方卡片了解不同类型谣言的特征和识别方法</p>
          <div class="category-cards">
            <div v-for="cat in categories" :key="cat.category" class="category-card" :class="cat.className" @click="showDetail(cat)">
              <div class="card-icon">{{ cat.icon }}</div>
              <h3>{{ cat.category }}</h3>
              <p>{{ cat.brief }}</p>
            </div>
          </div>
        </div>
      </main>
      <footer class="page-footer">
        <a href="http://www.cma.gov.cn" target="_blank" rel="noopener noreferrer">🌐 访问中国气象局官方网站</a>
      </footer>
      <el-dialog v-model="dialogVisible" :title="dialogTitle" width="600px">
        <div v-html="dialogContent" style="line-height:2;color:#555;font-size:15px"></div>
      </el-dialog>

      <el-dialog v-model="exampleImageVisible" title="图片示例" width="700px" top="5vh">
        <div style="text-align:center;">
          <img src="/static/example-image.jpg" alt="图片示例" style="max-width:100%;max-height:70vh;object-fit:contain;" @error="exampleImgError=true" />
          <div v-if="exampleImgError" style="color:#999;padding:40px;">图片加载失败，请通过"上传图片识别文字"按钮手动选择图片</div>
        </div>
      </el-dialog>
    </div>
  `,
  setup() {
    const router = VueRouter.useRouter();
    const username = ref(localStorage.getItem('username') || '用户');
    const rumorText = ref('');
    const predictLoading = ref(false);
    const ocrLoading = ref(false);
    const dialogVisible = ref(false);
    const dialogTitle = ref('');
    const dialogContent = ref('');
    const exampleImageVisible = ref(false);
    const exampleImgError = ref(false);
    const collectLoading = ref(false);
    const recordsLoading = ref(false);
    const networkRecords = ref([]);
    const monitorStatus = ref({});

    const categories = ref([
      { category: '虚构型谣言', icon: '🎭', brief: '完全捏造的气象信息', className: 'card-fabricated' },
      { category: '夸大型谣言', icon: '📢', brief: '夸大气象现象的程度', className: 'card-exaggerated' },
      { category: '误导型谣言', icon: '🔄', brief: '错误解读气象信息', className: 'card-misleading' },
      { category: '伪科学型谣言', icon: '🔬', brief: '用伪科学解释气象', className: 'card-pseudoscience' }
    ]);

    onMounted(async () => {
      try {
        const res = await api.get('/categories');
        if (res.data.success) {
          categories.value = categories.value.map(cat => {
            const match = res.data.data.find(d => d.category === cat.category);
            return match ? { ...cat, content: match.content, title: match.title } : cat;
          });
        }
      } catch (e) { console.error(e); }
      await Promise.all([loadMonitorStatus(), loadNetworkRecords()]);
    });

    const loadMonitorStatus = async () => {
      try {
        const res = await api.get('/monitoring/status');
        if (res.data.success) monitorStatus.value = res.data.data || {};
      } catch (e) { console.error(e); }
    };

    const loadNetworkRecords = async () => {
      recordsLoading.value = true;
      try {
        const res = await api.get('/monitoring/records', { params: { page: 1, page_size: 20 } });
        if (res.data.success) networkRecords.value = res.data.data.items || [];
      } catch (e) {
        ElMessage.error('获取网络监测记录失败');
      } finally {
        recordsLoading.value = false;
      }
    };

    const startCollection = async () => {
      collectLoading.value = true;
      try {
        const res = await api.post('/monitoring/collect');
        if (res.data.success) ElMessage.success(res.data.message || '网络采集检测完成');
        else ElMessage.warning(res.data.message || '采集任务未启动');
        await Promise.all([loadMonitorStatus(), loadNetworkRecords()]);
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '网络采集失败，请检查网络连接');
      } finally {
        collectLoading.value = false;
      }
    };

    const openNetworkRecord = (item) => {
      if (item.verification_status === 'failed') {
        ElMessage.warning('该内容核查失败，请稍后重新采集');
        return;
      }
      if (item.verification_status === 'official' || item.category === '非谣言') {
        localStorage.setItem('notRumorInfo', JSON.stringify({
          text: item.text,
          publish_time: item.official_publish_time || item.publish_time || '',
          platform: item.official_platform || item.publish_platform || '',
          url: item.official_url || item.publish_url || ''
        }));
        router.push('/not-rumor');
        return;
      }
      localStorage.setItem('predictResult', JSON.stringify({
        ...item,
        text: item.text || item.summary || item.title,
        official_info: null,
        record_source: 'network'
      }));
      router.push('/result');
    };

    const handlePredict = async () => {
      if (!rumorText.value.trim()) { ElMessage.warning('请输入要识别的气象信息'); return; }
      predictLoading.value = true;
      try {
        const verifyRes = await api.post('/verify-official', { text: rumorText.value });
        if (verifyRes.data.success && verifyRes.data.found) {
          localStorage.setItem('notRumorInfo', JSON.stringify({
            text: rumorText.value,
            publish_time: verifyRes.data.publish_time || '',
            platform: verifyRes.data.platform || '',
            url: verifyRes.data.url || ''
          }));
          router.push('/not-rumor');
          return;
        }

        const res = await api.post('/predict', { text: rumorText.value });
        if (res.data.success) {
          localStorage.setItem('predictResult', JSON.stringify({
            text: rumorText.value, category: res.data.category,
            confidence: res.data.confidence, risk_level: res.data.risk_level,
            all_confidences: res.data.all_confidences, official_info: null
          }));
          router.push('/result');
        } else { ElMessage.error('识别失败'); }
      } catch (e) { ElMessage.error('识别失败，请检查网络连接'); }
      finally { predictLoading.value = false; }
    };

    const handleImageUpload = async (file) => {
      ocrLoading.value = true;
      try {
        const formData = new FormData();
        formData.append('file', file.raw);
        const res = await api.post('/ocr', formData, { headers: { 'Content-Type': 'multipart/form-data' }, timeout: 60000 });
        if (res.data.success && res.data.text) { rumorText.value = res.data.text; ElMessage.success('文字识别成功'); }
        else { ElMessage.warning('未能识别到文字'); }
      } catch (e) { ElMessage.error('OCR识别失败'); }
      finally { ocrLoading.value = false; }
    };

    const videoLoading = ref(false);
    const handleVideoUpload = async (file) => {
      videoLoading.value = true;
      try {
        const formData = new FormData();
        formData.append('file', file.raw);
        const res = await api.post('/video-ocr', formData, { headers: { 'Content-Type': 'multipart/form-data' }, timeout: 300000 });
        if (res.data.success && res.data.text) { rumorText.value = res.data.text; ElMessage.success('视频文字识别成功'); }
        else { ElMessage.warning('未能从视频中识别到文字'); }
      } catch (e) { ElMessage.error('视频OCR识别失败'); }
      finally { videoLoading.value = false; }
    };

    const useTextExample1 = () => { rumorText.value = '人工增雨会造成长期干旱破坏大气层'; };
    const useTextExample2 = () => {
      rumorText.value = '海南省气象台2026年05月19日16时59分发布海上雷雨大风黄色预警信号：受对流云团影响，本岛西部海面19日17时到21时可能出现雷雨大风天气，风力达7～9级并伴有强雷电，建议有关单位和人员做好防范工作。';
    };
    const showExampleImage = () => { exampleImgError.value = false; exampleImageVisible.value = true; };

    const showDetail = async (cat) => {
      dialogTitle.value = cat.title || cat.category + '谣言';
      if (cat.content) { dialogContent.value = cat.content.replace(/\n/g, '<br>'); }
      else {
        try {
          const res = await api.get('/categories/' + cat.category);
          if (res.data.success && res.data.data && res.data.data.length > 0)
            dialogContent.value = res.data.data[0].content.replace(/\n/g, '<br>');
          else dialogContent.value = '暂无详细内容';
        } catch (e) { dialogContent.value = '获取内容失败'; }
      }
      dialogVisible.value = true;
    };

    const handleLogout = () => {
      localStorage.removeItem('isLoggedIn'); localStorage.removeItem('username'); localStorage.removeItem('isAdmin');
      router.push('/');
    };

    return {
      username, rumorText, predictLoading, ocrLoading, videoLoading, categories,
      dialogVisible, dialogTitle, dialogContent, exampleImageVisible, exampleImgError,
      collectLoading, recordsLoading, networkRecords, monitorStatus,
      handlePredict, handleImageUpload, handleVideoUpload, useTextExample1,
      useTextExample2, showExampleImage, showDetail, startCollection,
      openNetworkRecord, handleLogout
    };
  }
};

const Result = {
  template: `
    <div class="result-page">
      <header class="page-header">
        <div class="header-content">
          <div class="header-left"><span class="icon">🌤</span><h1>气象谣言识别系统</h1></div>
          <el-button type="primary" text style="color:#fff" @click="$router.push('/home')">← 返回主页</el-button>
        </div>
      </header>
      <main class="main-content">
        <div class="result-card">
          <div class="rumor-text-section">
            <h3>📝 识别内容</h3>
            <div class="rumor-text-box">{{ result.text }}</div>
          </div>

          <div class="result-section">
            <h3>🔍 识别结果</h3>
            <div class="result-main">
              <div class="category-badge" :class="badgeClass">{{ result.category }}</div>
              <div class="risk-badge" :class="riskBadgeClass">{{ result.risk_level || '低风险' }}</div>
              <div class="confidence-display">
                <span class="confidence-label">置信度</span>
                <el-progress :percentage="confPercent" :color="confColor" :stroke-width="20" :text-inside="true" style="width:300px" />
                <span class="confidence-value">{{ ((result.confidence || 0) * 100).toFixed(1) }}%</span>
              </div>
            </div>
            <div class="all-confidences" v-if="result.all_confidences">
              <h4>各类别概率分布</h4>
              <div class="confidence-bars">
                <div v-for="(value, key) in result.all_confidences" :key="key" class="confidence-bar-item">
                  <span class="bar-label">{{ key }}</span>
                  <div class="bar-track"><div class="bar-fill" :style="{ width: (value * 100) + '%', background: barColors[key] || '#409eff' }"></div></div>
                  <span class="bar-value">{{ (value * 100).toFixed(1) }}%</span>
                </div>
              </div>
            </div>
          </div>

          <div class="spread-section">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
              <h3 style="margin-bottom:0;">🌐 传播范围分析</h3>
              <el-button
                type="primary"
                :loading="spreadLoading"
                :disabled="!!spreadRange"
                @click="generateSpread"
              >{{ spreadRange ? '已生成' : '生成传播分析' }}</el-button>
            </div>
            <div v-if="spreadLoading" class="strategy-loading"><el-icon class="is-loading"><Loading /></el-icon><span>正在分析传播范围，请稍候...</span></div>
            <div v-else-if="spreadRange" class="spread-content" v-html="formattedSpread"></div>
            <div v-else class="strategy-loading"><span>点击“生成传播分析”后按需生成，不会自动调用。</span></div>
          </div>

          <div class="strategy-section">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
              <h3 style="margin-bottom:0;">💡 治理策略</h3>
              <el-button
                type="primary"
                :loading="strategyLoading"
                :disabled="!!strategy"
                @click="generateStrategy"
              >{{ strategy ? '已生成' : '生成治理策略' }}</el-button>
            </div>
            <div v-if="strategyLoading" class="strategy-loading"><el-icon class="is-loading"><Loading /></el-icon><span>正在生成治理策略，请稍候...</span></div>
            <div v-else-if="strategy" class="strategy-content" v-html="formattedStrategy"></div>
            <div v-else class="strategy-loading"><span>点击“生成治理策略”后按需生成，不会自动调用。</span></div>
          </div>

          <div class="action-footer">
            <el-button type="success" size="large" :loading="downloadLoading" @click="handleDownload">📥 下载策略文档(Word)</el-button>
            <a href="javascript:void(0)" class="process-link" @click="showProcessDialog">🔍 识别过程</a>
          </div>
        </div>
      </main>

      <el-dialog v-model="processDialogVisible" title="识别过程" width="700px" top="5vh">
        <div class="process-image-container">
          <img src="/static/process-flow.png" alt="系统业务流程图" style="width:100%;max-height:75vh;object-fit:contain;" @error="handleImageError" />
        </div>
      </el-dialog>
    </div>
  `,
  setup() {
    const router = VueRouter.useRouter();
    const result = ref(JSON.parse(localStorage.getItem('predictResult') || '{}'));
    const strategyLoading = ref(false);
    const strategy = ref('');
    const spreadLoading = ref(false);
    const spreadRange = ref('');
    const downloadLoading = ref(false);
    const processDialogVisible = ref(false);
    const imageError = ref(false);

    const isNotRumor = computed(() => result.value.category === '非谣言');

    const badgeMap = { '非谣言': 'badge-safe', '虚构型谣言': 'badge-fabricated', '夸大型谣言': 'badge-exaggerated', '误导型谣言': 'badge-misleading', '伪科学型谣言': 'badge-pseudoscience' };
    const badgeClass = computed(() => badgeMap[result.value.category] || 'badge-safe');
    const riskBadgeClass = computed(() => {
      const level = result.value.risk_level || '低风险';
      if (level === '高风险') return 'risk-high';
      if (level === '中风险') return 'risk-medium';
      return 'risk-low';
    });
    const confPercent = computed(() => Math.round((result.value.confidence || 0) * 100));
    const confColor = computed(() => { const c = result.value.confidence || 0; return c >= 0.8 ? '#67c23a' : c >= 0.6 ? '#e6a23c' : '#f56c6c'; });
    const barColors = { '非谣言': '#67c23a', '虚构型谣言': '#e74c3c', '夸大型谣言': '#f39c12', '误导型谣言': '#3498db', '伪科学型谣言': '#9b59b6' };
    const formattedStrategy = computed(() => strategy.value.replace(/\n/g, '<br>'));
    const formattedSpread = computed(() => spreadRange.value.replace(/\n/g, '<br>'));

    const showProcessDialog = () => { processDialogVisible.value = true; };
    const handleImageError = () => { imageError.value = true; };

    const generateSpread = async () => {
      if (spreadRange.value || spreadLoading.value) return;
      spreadLoading.value = true;
      try {
        const spreadRes = await api.post('/spread-range', { text: result.value.text });
        if (spreadRes.data.success && spreadRes.data.spread_range) {
          spreadRange.value = spreadRes.data.spread_range;
          ElMessage.success('传播范围分析已生成');
        } else {
          ElMessage.error(spreadRes.data.message || '传播范围分析生成失败：未返回有效内容');
        }
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '传播范围分析生成失败');
      } finally {
        spreadLoading.value = false;
      }
    };

    const generateStrategy = async () => {
      if (strategy.value || strategyLoading.value) return;
      strategyLoading.value = true;
      try {
        const res = await api.post('/strategy', {
          rumor_type: result.value.category,
          rumor_text: result.value.text,
          confidence: result.value.confidence
        });
        if (res.data.success && res.data.strategy) {
          strategy.value = res.data.strategy;
          ElMessage.success('治理策略已生成');
        } else {
          ElMessage.error(res.data.message || '治理策略生成失败：未返回有效内容');
        }
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '治理策略生成失败');
      } finally {
        strategyLoading.value = false;
      }
    };

    const handleDownload = async () => {
      if (!strategy.value) {
        ElMessage.warning('请先点击“生成治理策略”');
        return;
      }
      downloadLoading.value = true;
      try {
        const res = await api.post('/download-strategy', {
          rumor_text: result.value.text,
          rumor_type: result.value.category,
          confidence: result.value.confidence,
          risk_level: result.value.risk_level || '低风险',
          strategy: strategy.value,
          spread_range: spreadRange.value,
          official_info: result.value.official_info || null
        }, { responseType: 'blob' });

        const url = window.URL.createObjectURL(new Blob([res.data]));
        const link = document.createElement('a');
        link.href = url;
        link.setAttribute('download', '气象谣言防控策略报告.docx');
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(url);
        ElMessage.success('文档下载成功');
      } catch (e) { ElMessage.error('文档下载失败'); }
      finally { downloadLoading.value = false; }
    };

    const saveRecord = async () => {
      try {
        await api.post('/save-record', {
          text: result.value.text,
          category: result.value.category,
          confidence: result.value.confidence,
          risk_level: result.value.risk_level || '低风险',
          strategy: strategy.value,
          spread_range: spreadRange.value,
          publish_platform: result.value.official_info?.platform || '',
          publish_time: result.value.official_info?.publish_time || '',
          publish_url: result.value.official_info?.url || ''
        });
      } catch (e) { console.error('保存记录失败', e); }
    };

    onMounted(async () => {
      if (!result.value.text) { ElMessage.warning('未找到识别结果'); router.push('/home'); return; }
      saveRecord();
    });

    return {
      result, strategyLoading, strategy, spreadLoading, spreadRange,
      downloadLoading, isNotRumor, badgeClass, riskBadgeClass, confPercent,
      confColor, barColors, formattedStrategy, formattedSpread,
      processDialogVisible, imageError, showProcessDialog, handleImageError,
      generateSpread, generateStrategy, handleDownload
    };
  }
};

const NotRumor = {
  template: `
    <div class="not-rumor-page">
      <header class="page-header">
        <div class="header-content">
          <div class="header-left"><span class="icon">🌤</span><h1>气象谣言识别系统</h1></div>
          <el-button type="primary" text style="color:#fff" @click="$router.push('/home')">← 返回主页</el-button>
        </div>
      </header>
      <main class="main-content">
        <div class="not-rumor-card">
          <div class="not-rumor-icon">✅</div>
          <div class="not-rumor-title">该内容为官方发布信息，非谣言</div>
          <div class="not-rumor-text-box">{{ info.text }}</div>
          <div class="not-rumor-info">
            <div class="not-rumor-info-item" v-if="info.publish_time">
              <span class="not-rumor-info-label">发布时间：</span>
              <span>{{ info.publish_time }}</span>
            </div>
            <div class="not-rumor-info-item" v-if="info.platform">
              <span class="not-rumor-info-label">发布平台：</span>
              <span>{{ info.platform }}</span>
            </div>
            <div class="not-rumor-info-item" v-if="info.url">
              <span class="not-rumor-info-label">官方网址：</span>
              <a :href="info.url" target="_blank" class="not-rumor-link">{{ info.url }}</a>
            </div>
          </div>
        </div>
      </main>
    </div>
  `,
  setup() {
    const router = VueRouter.useRouter();
    const info = ref(JSON.parse(localStorage.getItem('notRumorInfo') || '{}'));
    const saveRecord = async () => {
      try {
        await api.post('/save-record', {
          text: info.value.text,
          category: '非谣言',
          confidence: 1.0,
          risk_level: '非谣言',
          strategy: '',
          spread_range: '',
          publish_platform: info.value.platform || '',
          publish_time: info.value.publish_time || '',
          publish_url: info.value.url || ''
        });
      } catch (e) { console.error('保存记录失败', e); }
    };
    onMounted(() => {
      if (!info.value.text) { ElMessage.warning('未找到识别结果'); router.push('/home'); return; }
      saveRecord();
    });
    return { info };
  }
};

const Admin = {
  template: `
    <div class="admin-page">
      <header class="page-header">
        <div class="header-content">
          <div class="header-left"><span class="icon">🌤</span><h1>气象谣言识别系统 - 管理后台</h1></div>
          <div class="header-right">
            <span class="user-info">管理员：{{ username }}</span>
            <el-button type="danger" text style="color:#fff" @click="handleLogout">退出登录</el-button>
          </div>
        </div>
      </header>
      <div class="admin-body">
        <aside class="sidebar">
          <div class="sidebar-menu">
            <div class="menu-item" :class="{ active: activeMenu === 'users' }" @click="activeMenu='users'">👤 用户管理</div>
            <div class="menu-item" :class="{ active: activeMenu === 'science' }" @click="activeMenu='science'">📄 科普内容管理</div>
            <div class="menu-item" :class="{ active: activeMenu === 'records' }" @click="activeMenu='records'">📋 识别记录</div>
          </div>
        </aside>
        <main class="content-area">
          <div v-if="activeMenu === 'users'" class="user-management">
            <div class="section-header"><h2>用户管理</h2></div>
            <el-table :data="users" stripe border style="width:100%">
              <el-table-column prop="id" label="ID" width="80" />
              <el-table-column prop="username" label="账号" width="180" />
              <el-table-column prop="password" label="密码" width="180" />
              <el-table-column label="身份" width="120">
                <template #default="scope"><el-tag :type="scope.row.is_admin===1?'danger':'info'">{{ scope.row.is_admin===1?'管理员':'普通用户' }}</el-tag></template>
              </el-table-column>
              <el-table-column label="操作" min-width="200">
                <template #default="scope">
                  <el-button size="small" type="primary" @click="editUser(scope.row)">编辑</el-button>
                  <el-button size="small" type="danger" @click="delUser(scope.row)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
          <div v-if="activeMenu === 'science'" class="science-management">
            <div class="section-header"><h2>科普内容管理</h2><el-button type="primary" @click="addScience">新增内容</el-button></div>
            <el-table :data="scienceList" stripe border style="width:100%">
              <el-table-column prop="id" label="ID" width="80" />
              <el-table-column prop="title" label="标题" width="200" />
              <el-table-column label="类别" width="120">
                <template #default="scope"><el-tag :type="catTagType(scope.row.category)">{{ scope.row.category }}</el-tag></template>
              </el-table-column>
              <el-table-column prop="content" label="内容" show-overflow-tooltip />
              <el-table-column label="操作" width="180">
                <template #default="scope">
                  <el-button size="small" type="primary" @click="editScience(scope.row)">编辑</el-button>
                  <el-button size="small" type="danger" @click="delScience(scope.row)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
          <div v-if="activeMenu === 'records'" class="records-management">
            <div class="section-header">
              <h2>识别记录</h2>
              <div style="display:flex;align-items:center;gap:12px;">
                <span style="color:#999;font-size:13px;">已选择 {{ selectedRecords.length }} 条</span>
                <el-button
                  type="danger"
                  :disabled="selectedRecords.length === 0"
                  :loading="batchDeleting"
                  @click="batchDeleteRecords"
                >批量删除</el-button>
              </div>
            </div>
            <el-table
              ref="recordsTable"
              :data="records"
              stripe
              border
              style="width:100%"
              max-height="600"
              @selection-change="handleRecordSelection"
            >
              <el-table-column type="selection" width="48" />
              <el-table-column prop="id" label="ID" width="60" />
              <el-table-column prop="content" label="识别内容" width="200" show-overflow-tooltip />
              <el-table-column label="是否谣言" width="90">
                <template #default="scope"><el-tag :type="scope.row.is_rumor===1?'danger':'success'">{{ scope.row.is_rumor===1?'谣言':'非谣言' }}</el-tag></template>
              </el-table-column>
              <el-table-column prop="rumor_type" label="谣言类型" width="110" />
              <el-table-column label="置信度" width="80">
                <template #default="scope">{{ (scope.row.confidence * 100).toFixed(1) }}%</template>
              </el-table-column>
              <el-table-column label="风险等级" width="90">
                <template #default="scope"><el-tag :type="scope.row.risk_level==='高风险'?'danger':scope.row.risk_level==='中风险'?'warning':'success'">{{ scope.row.risk_level }}</el-tag></template>
              </el-table-column>
              <el-table-column prop="publish_platform" label="发布平台" width="120" show-overflow-tooltip />
              <el-table-column prop="publish_time" label="发布时间" width="110" />
              <el-table-column prop="created_at" label="识别时间" width="160" />
              <el-table-column label="操作" width="140">
                <template #default="scope">
                  <el-button size="small" type="primary" @click="viewRecord(scope.row)">详情</el-button>
                  <el-button size="small" type="danger" @click="delRecord(scope.row)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </main>
      </div>

      <el-dialog v-model="userDlg" :title="userDlgTitle" width="450px">
        <el-form :model="userForm" label-width="80px">
          <el-form-item label="账号"><el-input v-model="userForm.username" /></el-form-item>
          <el-form-item label="密码"><el-input v-model="userForm.password" /></el-form-item>
          <el-form-item label="身份"><el-select v-model="userForm.is_admin" style="width:100%"><el-option label="普通用户" :value="0" /><el-option label="管理员" :value="1" /></el-select></el-form-item>
        </el-form>
        <template #footer><el-button @click="userDlg=false">取消</el-button><el-button type="primary" @click="saveUser">保存</el-button></template>
      </el-dialog>

      <el-dialog v-model="sciDlg" :title="sciDlgTitle" width="600px">
        <el-form :model="sciForm" label-width="80px">
          <el-form-item label="标题"><el-input v-model="sciForm.title" /></el-form-item>
          <el-form-item label="类别"><el-select v-model="sciForm.category" style="width:100%"><el-option label="虚构型谣言" value="虚构型谣言" /><el-option label="夸大型谣言" value="夸大型谣言" /><el-option label="误导型谣言" value="误导型谣言" /><el-option label="伪科学型谣言" value="伪科学型谣言" /></el-select></el-form-item>
          <el-form-item label="内容"><el-input v-model="sciForm.content" type="textarea" :rows="8" /></el-form-item>
        </el-form>
        <template #footer><el-button @click="sciDlg=false">取消</el-button><el-button type="primary" @click="saveScience">保存</el-button></template>
      </el-dialog>

      <el-dialog v-model="recordDlg" title="识别记录详情" width="650px">
        <div v-if="recordDetail" class="record-detail">
          <div class="record-detail-item"><span class="rd-label">识别内容：</span><span>{{ recordDetail.content }}</span></div>
          <div class="record-detail-item"><span class="rd-label">是否谣言：</span><el-tag :type="recordDetail.is_rumor===1?'danger':'success'">{{ recordDetail.is_rumor===1?'谣言':'非谣言' }}</el-tag></div>
          <div class="record-detail-item"><span class="rd-label">谣言类型：</span><span>{{ recordDetail.rumor_type || '-' }}</span></div>
          <div class="record-detail-item"><span class="rd-label">置信度：</span><span>{{ (recordDetail.confidence * 100).toFixed(1) }}%</span></div>
          <div class="record-detail-item"><span class="rd-label">风险等级：</span><el-tag :type="recordDetail.risk_level==='高风险'?'danger':recordDetail.risk_level==='中风险'?'warning':'success'">{{ recordDetail.risk_level }}</el-tag></div>
          <div class="record-detail-item" v-if="recordDetail.publish_platform"><span class="rd-label">发布平台：</span><span>{{ recordDetail.publish_platform }}</span></div>
          <div class="record-detail-item" v-if="recordDetail.publish_time"><span class="rd-label">发布时间：</span><span>{{ recordDetail.publish_time }}</span></div>
          <div class="record-detail-item" v-if="recordDetail.publish_url"><span class="rd-label">官方网址：</span><a :href="recordDetail.publish_url" target="_blank" style="color:#667eea;word-break:break-all;">{{ recordDetail.publish_url }}</a></div>
          <div class="record-detail-item" v-if="recordDetail.strategy"><span class="rd-label">防控策略：</span><div style="margin-top:6px;background:#f8f9fa;padding:12px;border-radius:8px;line-height:1.8;font-size:13px;white-space:pre-wrap;">{{ recordDetail.strategy }}</div></div>
          <div class="record-detail-item" v-if="recordDetail.spread_range"><span class="rd-label">传播范围：</span><div style="margin-top:6px;background:#fff8e6;padding:12px;border-radius:8px;line-height:1.8;font-size:13px;white-space:pre-wrap;">{{ recordDetail.spread_range }}</div></div>
          <div class="record-detail-item"><span class="rd-label">识别时间：</span><span>{{ recordDetail.created_at }}</span></div>
        </div>
        <template #footer><el-button @click="recordDlg=false">关闭</el-button></template>
      </el-dialog>
    </div>
  `,
  setup() {
    const router = VueRouter.useRouter();
    const username = ref(localStorage.getItem('username') || '管理员');
    const activeMenu = ref('users');
    const users = ref([]);
    const scienceList = ref([]);
    const records = ref([]);
    const recordsTable = ref(null);
    const selectedRecords = ref([]);
    const batchDeleting = ref(false);
    const recordDlg = ref(false);
    const recordDetail = ref(null);

    const userDlg = ref(false);
    const userDlgTitle = ref('编辑用户');
    const userForm = ref({ id: 0, username: '', password: '', is_admin: 0 });

    const sciDlg = ref(false);
    const sciDlgTitle = ref('编辑科普内容');
    const sciForm = ref({ id: 0, title: '', content: '', category: '' });
    const isSciEdit = ref(false);

    const catTagType = (c) => ({ '虚构型谣言': 'danger', '夸大型谣言': 'warning', '误导型谣言': '', '伪科学型谣言': 'success' }[c] || 'info');

    const loadUsers = async () => { try { const r = await api.get('/admin/users'); if (r.data.success) users.value = r.data.data; } catch (e) { ElMessage.error('获取用户列表失败'); } };
    const loadScience = async () => { try { const r = await api.get('/admin/science'); if (r.data.success) scienceList.value = r.data.data; } catch (e) { ElMessage.error('获取科普内容失败'); } };

    const editUser = (row) => { userDlgTitle.value = '编辑用户'; userForm.value = { ...row }; userDlg.value = true; };
    const saveUser = async () => {
      try {
        const r = await api.put('/admin/users/' + userForm.value.id, { username: userForm.value.username, password: userForm.value.password, is_admin: userForm.value.is_admin });
        if (r.data.success) { ElMessage.success('修改成功'); userDlg.value = false; loadUsers(); }
        else ElMessage.error('修改失败');
      } catch (e) { ElMessage.error('修改失败'); }
    };
    const delUser = async (row) => {
      try { await ElMessageBox.confirm('确定删除用户 "' + row.username + '"？', '确认', { type: 'warning' }); const r = await api.delete('/admin/users/' + row.id); if (r.data.success) { ElMessage.success('删除成功'); loadUsers(); } } catch (e) { if (e !== 'cancel') ElMessage.error('删除失败'); }
    };

    const addScience = () => { sciDlgTitle.value = '新增科普内容'; sciForm.value = { id: 0, title: '', content: '', category: '' }; isSciEdit.value = false; sciDlg.value = true; };
    const editScience = (row) => { sciDlgTitle.value = '编辑科普内容'; sciForm.value = { ...row }; isSciEdit.value = true; sciDlg.value = true; };
    const saveScience = async () => {
      try {
        let r;
        if (isSciEdit.value) r = await api.put('/admin/science/' + sciForm.value.id, { title: sciForm.value.title, content: sciForm.value.content, category: sciForm.value.category });
        else r = await api.post('/admin/science', { title: sciForm.value.title, content: sciForm.value.content, category: sciForm.value.category });
        if (r.data.success) { ElMessage.success(isSciEdit.value ? '修改成功' : '添加成功'); sciDlg.value = false; loadScience(); }
      } catch (e) { ElMessage.error('保存失败'); }
    };
    const delScience = async (row) => {
      try { await ElMessageBox.confirm('确定删除 "' + row.title + '"？', '确认', { type: 'warning' }); const r = await api.delete('/admin/science/' + row.id); if (r.data.success) { ElMessage.success('删除成功'); loadScience(); } } catch (e) { if (e !== 'cancel') ElMessage.error('删除失败'); }
    };

    const loadRecords = async () => {
      try {
        const r = await api.get('/admin/records');
        if (r.data.success) {
          records.value = r.data.data;
          selectedRecords.value = [];
          if (recordsTable.value) recordsTable.value.clearSelection();
        }
      } catch (e) { ElMessage.error('获取识别记录失败'); }
    };
    const handleRecordSelection = (rows) => { selectedRecords.value = rows; };
    const viewRecord = (row) => { recordDetail.value = { ...row }; recordDlg.value = true; };
    const delRecord = async (row) => {
      try { await ElMessageBox.confirm('确定删除该识别记录？', '确认', { type: 'warning' }); const r = await api.delete('/admin/records/' + row.id); if (r.data.success) { ElMessage.success('删除成功'); loadRecords(); } } catch (e) { if (e !== 'cancel') ElMessage.error('删除失败'); }
    };
    const batchDeleteRecords = async () => {
      const ids = selectedRecords.value.map(row => row.id);
      if (!ids.length) { ElMessage.warning('请先选择要删除的记录'); return; }
      try {
        await ElMessageBox.confirm(
          '确定删除选中的 ' + ids.length + ' 条识别记录？',
          '批量删除确认',
          { type: 'warning' }
        );
        batchDeleting.value = true;
        const r = await api.post('/admin/records/batch-delete', { ids });
        if (r.data.success) {
          ElMessage.success(r.data.message || '批量删除成功');
          await loadRecords();
        }
      } catch (e) {
        if (e !== 'cancel') ElMessage.error(e.response?.data?.detail || '批量删除失败');
      } finally {
        batchDeleting.value = false;
      }
    };

    const handleLogout = () => { localStorage.removeItem('isLoggedIn'); localStorage.removeItem('username'); localStorage.removeItem('isAdmin'); router.push('/'); };

    onMounted(() => { loadUsers(); loadScience(); loadRecords(); });

    return {
      username, activeMenu, users, scienceList, records, recordsTable,
      selectedRecords, batchDeleting, recordDlg, recordDetail, userDlg,
      userDlgTitle, userForm, sciDlg, sciDlgTitle, sciForm, catTagType,
      editUser, saveUser, delUser, addScience, editScience, saveScience,
      delScience, loadRecords, handleRecordSelection, viewRecord, delRecord,
      batchDeleteRecords, handleLogout
    };
  }
};

const routes = [
  { path: '/', name: 'Login', component: Login },
  { path: '/register', name: 'Register', component: Register },
  { path: '/home', name: 'Home', component: Home, meta: { requiresAuth: true } },
  { path: '/result', name: 'Result', component: Result, meta: { requiresAuth: true } },
  { path: '/not-rumor', name: 'NotRumor', component: NotRumor, meta: { requiresAuth: true } },
  { path: '/admin', name: 'Admin', component: Admin, meta: { requiresAuth: true, requiresAdmin: true } }
];

const router = createRouter({ history: createWebHistory(), routes });

router.beforeEach((to, from, next) => {
  const isLoggedIn = localStorage.getItem('isLoggedIn');
  const isAdmin = localStorage.getItem('isAdmin');
  if (to.meta.requiresAuth && !isLoggedIn) next('/');
  else if (to.meta.requiresAdmin && isAdmin !== '1') next('/home');
  else next();
});

const app = createApp({});
app.use(router);
app.use(ElementPlus);
for (const [key, component] of Object.entries(ElementPlusIconsVue)) { app.component(key, component); }
app.mount('#app');
