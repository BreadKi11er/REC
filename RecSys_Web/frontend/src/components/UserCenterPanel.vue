<template>
  <div class="user-center-shell">
    <section v-if="showProfileSection" class="surface-card block">
      <div class="section-head">
        <div>
          <div class="section-kicker">用户中心</div>
          <h3>管理个人资料与密码</h3>
        </div>
        <button class="ghost-btn small collapse-btn" @click="toggleSection('profile')">
          {{ isSectionCollapsed('profile') ? '展开' : '收起' }}
        </button>
      </div>

      <div v-show="!isSectionCollapsed('profile')">
        <template v-if="currentUser">
          <div class="summary-grid top-gap">
            <article class="summary-card">
              <span>账号</span>
              <strong>{{ currentUser.username }}</strong>
            </article>
            <article class="summary-card">
              <span>角色</span>
              <strong>{{ currentUser.role === 'admin' ? '管理员' : '普通用户' }}</strong>
            </article>
            <article class="summary-card">
              <span>审核状态</span>
              <strong>{{ reviewStatusLabel(currentUser.review_status) }}</strong>
            </article>
            <article class="summary-card">
              <span>注册时间</span>
              <strong>{{ formatTime(currentUser.created_at) }}</strong>
            </article>
          </div>

          <div class="form-grid top-gap">
            <label class="field">
              <span>显示名</span>
              <input v-model="form.display_name" type="text" maxlength="24" placeholder="用于论坛与评论展示" />
            </label>
            <label class="field span-2">
              <span>个人简介</span>
              <textarea v-model="form.bio" rows="4" maxlength="255" placeholder="介绍你的 ACG 偏好与研究方向"></textarea>
            </label>
            <label class="field">
              <span>当前密码（仅改密码时必填）</span>
              <input v-model="form.current_password" type="password" placeholder="留空则不修改密码" />
            </label>
            <label class="field">
              <span>新密码（至少 6 位）</span>
              <input v-model="form.new_password" type="password" placeholder="留空则不修改密码" />
            </label>
            <label class="field">
              <span>绑定 Steam64 ID</span>
              <input v-model="form.steam_id" type="text" maxlength="17" placeholder="17 位数字，绑定后可直接生成游戏个性推荐" />
              <div class="field-hint">不填写表示不绑定；已绑定后在个性推荐页可一键使用。</div>
            </label>
            <label class="field">
              <span>绑定 Bangumi 用户</span>
              <input v-model="form.bangumi_user" type="text" maxlength="64" placeholder="用户名或数字 ID，绑定后可直接生成动画/漫画个性推荐" />
              <div class="field-hint">可随时更新或清空，游客模式仍支持手动输入他人账号。</div>
            </label>
          </div>

          <div class="notify-panel top-gap">
            <div class="notify-title">提醒订阅</div>
            <div class="notify-grid">
              <label class="check-item"><input v-model="form.notify_mention" type="checkbox" /> @提及通知</label>
              <label class="check-item"><input v-model="form.notify_reply" type="checkbox" /> 回复与新评论提醒</label>
              <label class="check-item"><input v-model="form.notify_realtime" type="checkbox" /> 站内实时提醒</label>
              <label class="check-item"><input v-model="form.notify_email" type="checkbox" /> 邮件订阅（预留）</label>
              <label class="check-item"><input v-model="form.notify_push" type="checkbox" /> 推送订阅（预留）</label>
            </div>
          </div>

          <div class="row top-gap">
            <button class="primary-btn" :disabled="saving" @click="saveProfile">{{ saving ? '保存中...' : '保存设置' }}</button>
            <button class="ghost-btn" @click="resetForm">重置</button>
          </div>
        </template>

        <template v-else>
          <div class="empty-note top-gap">尚未登录，请先登录后管理个人资料。</div>
          <div class="row top-gap">
            <button class="primary-btn" @click="emit('auth-required')">去登录</button>
          </div>
        </template>
      </div>
    </section>

    <section v-if="currentUser && showProfileSection" class="surface-card block">
      <div class="section-head">
        <div>
          <div class="section-kicker muted">品味分析</div>
          <h3>账号种子锐评</h3>
        </div>
        <button class="ghost-btn small collapse-btn" @click="toggleSection('taste')">
          {{ isSectionCollapsed('taste') ? '展开' : '收起' }}
        </button>
      </div>

      <div v-show="!isSectionCollapsed('taste')">
        <div class="row wrap top-gap">
          <button class="primary-btn" :disabled="tasteLoading" @click="generateTasteReview(false)">
            {{ tasteLoading ? '生成中...' : '本地画像分析' }}
          </button>
          <button class="ghost-btn" :disabled="tasteLoading" @click="generateTasteReview(true)">AI 锐评（消耗额度）</button>
        </div>

        <div class="minor-text top-gap">
          数据来源：当前账号已绑定的 Steam64 与 Bangumi 种子条目；保存绑定后会在后台自动预计算个性推荐。
        </div>

        <div v-if="tasteData" class="taste-panel top-gap">
          <div class="minor-text">
            引擎：{{ tasteData.engine || 'local' }} ｜ 种子总数：{{ tasteData.seed_counts?.total || 0 }}（游戏 {{ tasteData.seed_counts?.game || 0 }} / 动画 {{ tasteData.seed_counts?.anime || 0 }} / 漫画 {{ tasteData.seed_counts?.manga || 0 }}）
          </div>
          <div class="taste-review top-gap">{{ tasteData.review_text }}</div>
        </div>
      </div>
    </section>

    <section v-if="currentUser && showFavoritesSection" class="surface-card block">
      <div class="section-head">
        <div>
          <div class="section-kicker muted">论坛收藏</div>
          <h3>我的收藏帖子</h3>
        </div>
        <div class="row wrap">
          <span class="minor-text">共 {{ favoriteTotal }} 条</span>
          <button class="ghost-btn small collapse-btn" @click="toggleSection('favorites')">
            {{ isSectionCollapsed('favorites') ? '展开' : '收起' }}
          </button>
        </div>
      </div>

      <div v-show="!isSectionCollapsed('favorites')" class="favorite-list top-gap">
        <article v-for="post in favoritePosts" :key="`fav-${post.id}`" class="favorite-item" @click="openPost(post.id)">
          <div class="favorite-main">
            <div class="favorite-title">{{ post.title }}</div>
            <div class="minor-text">
              {{ post.author?.display_name || '--' }} ｜ 👍 {{ post.like_count || 0 }} ｜ 💬 {{ post.comment_count || 0 }}
            </div>
            <div class="minor-text">收藏于 {{ formatTime(post.favorited_at || post.updated_at || post.created_at) }}</div>
          </div>
          <button class="ghost-btn small warn" @click.stop="toggleFavorite(post)">取消收藏</button>
        </article>
        <div v-if="!favoritePosts.length" class="empty-note">{{ loadingFavorites ? '收藏加载中...' : '还没有收藏帖子' }}</div>
      </div>
    </section>

    <section v-if="currentUser && showMailSection" class="surface-card block">
      <div class="section-head">
        <div>
          <div class="section-kicker muted">站内邮箱</div>
          <h3>私信与互动提醒</h3>
        </div>
        <div class="mail-head-actions">
          <span class="minor-text">未读 {{ unreadCount }}</span>
          <button class="ghost-btn small collapse-btn" @click="toggleSection('mail')">
            {{ isSectionCollapsed('mail') ? '展开' : '收起' }}
          </button>
          <button
            v-if="mailBox === 'inbox' && unreadCount > 0"
            class="ghost-btn small"
            :disabled="loadingMail || markingAllRead"
            @click="markAllRead"
          >
            {{ markingAllRead ? '处理中...' : '一键已读' }}
          </button>
        </div>
      </div>

      <div v-show="!isSectionCollapsed('mail')">
        <div class="mail-tabs top-gap">
          <button :class="['ghost-btn', { active: mailBox === 'inbox' }]" @click="switchMailBox('inbox')">收件箱</button>
          <button :class="['ghost-btn', { active: mailBox === 'sent' }]" @click="switchMailBox('sent')">发件箱</button>
        </div>

        <div class="mail-compose top-gap">
          <label class="field">
            <span>收件人用户名</span>
            <input v-model="mailForm.recipient_username" type="text" placeholder="输入用户名，例如 admin" />
          </label>
          <label class="field">
            <span>标题</span>
            <input v-model="mailForm.subject" type="text" placeholder="私信标题" />
          </label>
          <label class="field span-2">
            <span>内容</span>
            <textarea v-model="mailForm.body" rows="3" placeholder="请输入私信内容"></textarea>
          </label>
        </div>
        <div class="row top-gap">
          <button class="primary-btn" :disabled="sendingMail" @click="sendMail">{{ sendingMail ? '发送中...' : '发送私信' }}</button>
        </div>

        <div class="mail-list top-gap">
          <article v-for="item in mails" :key="`mail-${item.id}`" class="mail-item">
            <div class="mail-title-row">
              <strong>{{ item.subject || '无标题' }}</strong>
              <span :class="['mail-state', { unread: !item.is_read && mailBox === 'inbox' }]">
                {{ mailBox === 'inbox' ? (!item.is_read ? '未读' : '已读') : '已发送' }}
              </span>
            </div>
            <div class="minor-text top-gap">
              <span v-if="mailBox === 'inbox'">来自：{{ item.sender?.display_name || item.sender?.username }}</span>
              <span v-else>发给：{{ item.recipient?.display_name || item.recipient?.username }}</span>
              <span> ｜ {{ formatTime(item.created_at) }}</span>
            </div>
            <div class="mail-body top-gap">{{ item.body }}</div>
            <div v-if="mailBox === 'inbox' && !item.is_read" class="row top-gap">
              <button class="ghost-btn small" @click="markRead(item.id)">标记已读</button>
            </div>
          </article>
          <div v-if="!mails.length" class="empty-note">当前信箱暂无消息</div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, watch, ref } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const props = defineProps({
  apiBase: { type: String, required: true },
  authToken: { type: String, default: '' },
  currentUser: { type: Object, default: null },
  mode: { type: String, default: 'all' }
})

const emit = defineEmits(['auth-required', 'user-updated', 'mailbox-updated'])

const form = ref({
  display_name: '',
  bio: '',
  current_password: '',
  new_password: '',
  steam_id: '',
  bangumi_user: '',
  notify_mention: true,
  notify_reply: true,
  notify_email: false,
  notify_push: false,
  notify_realtime: true
})

const saving = ref(false)
const authHeaders = computed(() => (props.authToken ? { Authorization: `Bearer ${props.authToken}` } : {}))
const normalizedMode = computed(() => String(props.mode || 'all').toLowerCase())
const showProfileSection = computed(() => normalizedMode.value !== 'mailbox')
const showFavoritesSection = computed(() => normalizedMode.value !== 'mailbox')
const showMailSection = computed(() => normalizedMode.value !== 'profile')
const mailBox = ref('inbox')
const mails = ref([])
const unreadCount = ref(0)
const favoritePosts = ref([])
const favoriteTotal = ref(0)
const loadingFavorites = ref(false)
const sendingMail = ref(false)
const loadingMail = ref(false)
const markingAllRead = ref(false)
const tasteLoading = ref(false)
const tasteData = ref(null)
const mailForm = ref({
  recipient_username: '',
  subject: '站内私信',
  body: ''
})
const sectionCollapsed = ref({
  profile: false,
  taste: false,
  favorites: false,
  mail: false
})

function toggleSection(key) {
  const k = String(key || '').trim()
  if (!k) return
  sectionCollapsed.value = {
    ...sectionCollapsed.value,
    [k]: !Boolean(sectionCollapsed.value?.[k])
  }
}

function isSectionCollapsed(key) {
  return Boolean(sectionCollapsed.value?.[String(key || '').trim()])
}

function setUnreadCount(value) {
  const count = Number(value)
  const safeCount = Number.isFinite(count) && count >= 0 ? Math.trunc(count) : 0
  unreadCount.value = safeCount
  emit('mailbox-updated', safeCount)
}

function formatTime(value) {
  if (!value) return '--'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('zh-CN', { hour12: false })
}

function reviewStatusLabel(status) {
  const value = String(status || '').toLowerCase()
  if (value === 'approved') return '已通过'
  if (value === 'pending') return '待审核'
  if (value === 'suspended') return '已停用'
  if (value === 'deleted') return '已删除'
  return status || '--'
}

function syncForm() {
  form.value.display_name = props.currentUser?.display_name || ''
  form.value.bio = props.currentUser?.bio || ''
  form.value.steam_id = props.currentUser?.steam_id || ''
  form.value.bangumi_user = props.currentUser?.bangumi_user || ''
  form.value.notify_mention = Boolean(props.currentUser?.notify_mention ?? true)
  form.value.notify_reply = Boolean(props.currentUser?.notify_reply ?? true)
  form.value.notify_email = Boolean(props.currentUser?.notify_email ?? false)
  form.value.notify_push = Boolean(props.currentUser?.notify_push ?? false)
  form.value.notify_realtime = Boolean(props.currentUser?.notify_realtime ?? true)
  form.value.current_password = ''
  form.value.new_password = ''
}

function resetForm() {
  syncForm()
}

async function saveProfile() {
  if (!props.currentUser) {
    emit('auth-required')
    return
  }

  const payload = {
    display_name: form.value.display_name,
    bio: form.value.bio,
    steam_id: String(form.value.steam_id || '').trim(),
    bangumi_user: String(form.value.bangumi_user || '').trim(),
    notify_mention: Boolean(form.value.notify_mention),
    notify_reply: Boolean(form.value.notify_reply),
    notify_email: Boolean(form.value.notify_email),
    notify_push: Boolean(form.value.notify_push),
    notify_realtime: Boolean(form.value.notify_realtime)
  }

  const nextPassword = String(form.value.new_password || '').trim()
  if (nextPassword) {
    payload.current_password = form.value.current_password
    payload.new_password = nextPassword
  }

  saving.value = true
  try {
    const res = await axios.post(`${props.apiBase}/user/profile/update`, payload, { headers: authHeaders.value })
    const user = res.data?.user || null
    if (user) {
      emit('user-updated', user)
      syncForm()
      ElMessage.success('个人资料已更新')
    } else {
      ElMessage.error('更新失败')
    }
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '更新失败')
  } finally {
    saving.value = false
  }
}

async function loadMail() {
  if (!props.currentUser) return
  loadingMail.value = true
  try {
    const endpoint = mailBox.value === 'sent' ? '/mail/sent' : '/mail/inbox'
    const res = await axios.get(`${props.apiBase}${endpoint}`, { headers: authHeaders.value })
    mails.value = res.data?.items || []
    setUnreadCount(res.data?.unread_count || 0)
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '信箱加载失败')
  } finally {
    loadingMail.value = false
  }
}

async function loadFavorites() {
  if (!props.currentUser) return
  loadingFavorites.value = true
  try {
    const res = await axios.get(`${props.apiBase}/forum/favorites`, {
      params: { page_size: 30 },
      headers: authHeaders.value
    })
    favoritePosts.value = res.data?.items || []
    favoriteTotal.value = Number(res.data?.total || favoritePosts.value.length || 0)
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '收藏列表加载失败')
  } finally {
    loadingFavorites.value = false
  }
}

function openPost(postId) {
  const id = Number(postId || 0)
  if (!id) return
  window.location.hash = `#/forum/post/${id}`
}

async function toggleFavorite(post) {
  const id = Number(post?.id || 0)
  if (!id) return
  try {
    await axios.post(`${props.apiBase}/forum/posts/${id}/favorite`, {}, { headers: authHeaders.value })
    await loadFavorites()
    ElMessage.success('已取消收藏')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '操作失败')
  }
}

function switchMailBox(box) {
  mailBox.value = box === 'sent' ? 'sent' : 'inbox'
  loadMail()
}

async function sendMail() {
  if (!props.currentUser) {
    emit('auth-required')
    return
  }
  const recipient = String(mailForm.value.recipient_username || '').trim()
  const body = String(mailForm.value.body || '').trim()
  if (!recipient) return ElMessage.warning('请先填写收件人用户名')
  if (!body) return ElMessage.warning('请输入私信内容')

  sendingMail.value = true
  try {
    await axios.post(
      `${props.apiBase}/mail/send`,
      {
        recipient_username: recipient,
        subject: String(mailForm.value.subject || '').trim() || '站内私信',
        body
      },
      { headers: authHeaders.value }
    )
    ElMessage.success('私信发送成功')
    mailForm.value.body = ''
    if (mailBox.value === 'sent') await loadMail()
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '私信发送失败')
  } finally {
    sendingMail.value = false
  }
}

async function markRead(messageId) {
  try {
    const res = await axios.post(`${props.apiBase}/mail/${messageId}/read`, {}, { headers: authHeaders.value })
    mails.value = mails.value.map((item) =>
      Number(item?.id || 0) === Number(messageId || 0) ? { ...item, is_read: true } : item
    )
    setUnreadCount(res.data?.unread_count || 0)
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '标记失败')
  }
}

async function markAllRead() {
  if (!props.currentUser || markingAllRead.value) return
  markingAllRead.value = true
  try {
    const res = await axios.post(`${props.apiBase}/mail/read_all`, {}, { headers: authHeaders.value })
    mails.value = mails.value.map((item) => ({ ...item, is_read: true }))
    setUnreadCount(res.data?.unread_count || 0)
    ElMessage.success('已全部标记为已读')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '一键已读失败')
  } finally {
    markingAllRead.value = false
  }
}

async function generateTasteReview(useLlm = true) {
  if (!props.currentUser) {
    emit('auth-required')
    return
  }
  tasteLoading.value = true
  try {
    const res = await axios.get(`${props.apiBase}/user/taste/review`, {
      params: {
        use_llm: useLlm ? 1 : 0,
        seed_limit: 8
      },
      headers: authHeaders.value
    })
    tasteData.value = res.data || null
    ElMessage.success(useLlm ? 'AI 品味锐评已生成' : '本地画像分析已生成')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '品味分析生成失败')
  } finally {
    tasteLoading.value = false
  }
}

watch(
  () => props.currentUser,
  () => {
    syncForm()
    if (props.currentUser) {
      loadMail()
      loadFavorites()
    } else {
      mails.value = []
      setUnreadCount(0)
      favoritePosts.value = []
      favoriteTotal.value = 0
    }
  },
  { immediate: true }
)

watch(
  () => props.authToken,
  () => {
    if (props.currentUser) {
      loadMail()
      loadFavorites()
    }
  }
)
</script>

<style scoped>
.user-center-shell {
  display: grid;
  gap: 12px;
}

.surface-card {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(246, 249, 255, 0.94));
  border: 1px solid #d7e1ec;
  border-radius: 18px;
  box-shadow: 0 14px 34px rgba(67, 91, 130, 0.08);
}

.block {
  padding: 18px;
}

.section-kicker {
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #6d8fb9;
}

.section-kicker.muted {
  color: #7b8faa;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.section-head h3 {
  margin: 4px 0 0;
  color: #233a57;
}

.minor-text {
  font-size: 14px;
  color: #6d82a0;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}

.summary-card {
  padding: 12px;
  border: 1px solid #dce5f0;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.9);
}

.summary-card span {
  font-size: 12px;
  color: #7388a5;
}

.summary-card strong {
  display: block;
  margin-top: 6px;
  font-size: 18px;
  color: #233a57;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.field {
  display: grid;
  gap: 8px;
}

.field span {
  font-size: 12px;
  font-weight: 700;
  color: #6781a2;
}

.field-hint {
  font-size: 12px;
  color: #7890ad;
  line-height: 1.45;
}

.field input,
.field textarea {
  width: 100%;
  box-sizing: border-box;
  padding: 11px 14px;
  font-size: 14px;
  color: #2d4667;
  background: rgba(255, 255, 255, 0.96);
  border: 1px solid #d5e0ec;
  border-radius: 14px;
  outline: none;
}

.field input:focus,
.field textarea:focus {
  border-color: #86a7cf;
  box-shadow: 0 0 0 3px rgba(129, 161, 201, 0.14);
}

.span-2 {
  grid-column: 1 / -1;
}

.notify-panel {
  border: 1px solid #dce5f0;
  border-radius: 14px;
  background: rgba(248, 252, 255, 0.9);
  padding: 12px;
}

.notify-title {
  font-size: 13px;
  font-weight: 800;
  color: #31557d;
}

.notify-grid {
  margin-top: 10px;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px 12px;
}

.check-item {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  color: #4f6f95;
  font-size: 13px;
}

.check-item input {
  width: 15px;
  height: 15px;
}

.row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.row.wrap {
  flex-wrap: wrap;
}

.taste-panel {
  padding: 12px;
  border: 1px solid #dce5f0;
  border-radius: 14px;
  background: linear-gradient(180deg, rgba(249, 252, 255, 0.95), rgba(242, 248, 255, 0.92));
}

.taste-review {
  color: #2f4767;
  font-size: 15px;
  line-height: 1.78;
  white-space: pre-wrap;
  word-break: break-word;
}

.primary-btn,
.ghost-btn {
  border: 0;
  border-radius: 999px;
  font-weight: 700;
  font-family: inherit;
  line-height: 1;
  text-decoration: none;
  cursor: pointer;
}

.primary-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 40px;
  padding: 0 16px;
  color: #fff;
  background: linear-gradient(135deg, #6f93c2, #557caf);
}

.ghost-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 38px;
  padding: 0 14px;
  color: #56789f;
  background: #eef4fb;
}

.ghost-btn.active {
  color: #fff;
  background: linear-gradient(135deg, #7da1d0, #5a7fb0);
}

.ghost-btn.small {
  height: 32px;
  padding: 0 12px;
  font-size: 12px;
}

.collapse-btn {
  min-width: 72px;
}

.ghost-btn.warn {
  color: #ab5156;
  background: #fff3f3;
  border: 1px solid #f0d1d3;
}

.mail-tabs,
.mail-title-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.mail-head-actions {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.mail-compose {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.mail-list {
  display: grid;
  gap: 10px;
}

.favorite-list {
  display: grid;
  gap: 10px;
}

.favorite-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 12px;
  border: 1px solid #dce5f0;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.9);
  cursor: pointer;
}

.favorite-main {
  min-width: 0;
}

.favorite-title {
  color: #223a58;
  font-weight: 800;
  line-height: 1.45;
}

.mail-item {
  padding: 12px;
  border: 1px solid #dce5f0;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.9);
}

.mail-title-row {
  justify-content: space-between;
}

.mail-title-row strong {
  color: #233a57;
}

.mail-body {
  color: #526d90;
  line-height: 1.7;
  white-space: pre-wrap;
}

.mail-state {
  padding: 4px 8px;
  border-radius: 999px;
  font-size: 12px;
  background: #eef4fb;
  color: #5f7fa7;
}

.mail-state.unread {
  color: #8a5d1a;
  background: #fff5dd;
}

.empty-note {
  padding: 18px;
  text-align: center;
  color: #7588a3;
  border: 1px dashed #d2dceb;
  border-radius: 16px;
  background: rgba(250, 252, 255, 0.8);
}

.top-gap {
  margin-top: 12px;
}

@media (max-width: 980px) {
  .summary-grid,
  .form-grid,
  .mail-compose,
  .notify-grid {
    grid-template-columns: 1fr;
  }

  .row {
    flex-direction: column;
    align-items: stretch;
  }

  .favorite-item {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
