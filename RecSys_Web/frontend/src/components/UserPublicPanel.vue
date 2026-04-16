<template>
  <div class="user-public-shell">
    <section class="surface-card block">
      <div class="head-row">
        <div class="head-left">
          <button class="back-icon-btn" @click="goBack" aria-label="返回">←</button>
          <div>
            <div class="section-kicker">用户主页</div>
            <h3>{{ profile.user?.display_name || '用户' }}</h3>
            <div class="minor-text">
              @{{ profile.user?.username || '--' }} ｜ {{ profile.user?.role === 'admin' ? '管理员' : '普通用户' }}
            </div>
          </div>
        </div>

        <div class="head-actions">
          <span class="state-pill">{{ profileStateLabel }}</span>
          <button v-if="canSendMessage" class="ghost-btn" @click="sendPrivateMessage">✉ 私信</button>
          <button
            v-if="isAdminViewer && !isSelfProfile"
            class="ghost-btn warn"
            @click="handleUserModeration(isUserSuspended ? 'restore' : 'suspend')"
          >
            {{ isUserSuspended ? '解除封禁' : '封禁用户' }}
          </button>
          <button
            v-if="isAdminViewer && !isSelfProfile"
            class="ghost-btn warn"
            @click="handleUserModeration('delete')"
          >
            删除用户
          </button>
        </div>
      </div>

      <p v-if="profile.user?.bio" class="bio top-gap">{{ profile.user.bio }}</p>

      <div class="stats-grid top-gap">
        <article class="stat-card">
          <span>发帖数</span>
          <strong>{{ profile.stats?.posts || 0 }}</strong>
        </article>
        <article class="stat-card">
          <span>评论数</span>
          <strong>{{ profile.stats?.comments || 0 }}</strong>
        </article>
        <article class="stat-card">
          <span>加入时间</span>
          <strong>{{ formatTime(profile.user?.created_at) }}</strong>
        </article>
      </div>
    </section>

    <section class="surface-card block">
      <div class="section-head">
        <div class="section-kicker muted">最近帖子</div>
      </div>
      <div class="list top-gap">
        <article
          v-for="post in profile.recent_posts || []"
          :key="`post-${post.id}`"
          class="line-item post-row"
          @click="openPost(post.id)"
        >
          <div class="post-main">
            <div class="item-title">{{ post.title }}</div>
            <div class="minor-text">{{ formatTime(post.created_at) }} ｜ 👍 {{ post.like_count }} ｜ 💬 {{ post.comment_count }}</div>
          </div>
          <div v-if="isAdminViewer" class="post-actions">
            <button class="ghost-btn small warn" @click.stop="removeUserPost(post)">删除帖子</button>
          </div>
        </article>
        <div v-if="!(profile.recent_posts || []).length" class="empty-note">暂无帖子</div>
      </div>
    </section>

    <section class="surface-card block">
      <div class="section-head">
        <div class="section-kicker muted">最近评论</div>
      </div>
      <div class="list top-gap">
        <article
          v-for="comment in profile.recent_comments || []"
          :key="`comment-${comment.id}`"
          class="line-item"
          @click="openPost(comment.post_id)"
        >
          <div class="item-title">{{ comment.post_title }}</div>
          <div class="item-body">{{ comment.body }}</div>
          <div class="minor-text">{{ formatTime(comment.created_at) }}</div>
        </article>
        <div v-if="!(profile.recent_comments || []).length" class="empty-note">暂无评论</div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const props = defineProps({
  apiBase: { type: String, required: true },
  authToken: { type: String, default: '' },
  currentUser: { type: Object, default: null }
})
const emit = defineEmits(['auth-required'])

const profile = ref({ user: null, stats: {}, recent_posts: [], recent_comments: [] })
const routeUserId = ref(null)

const isAdminViewer = computed(() => props.currentUser?.role === 'admin')
const isSelfProfile = computed(() => Number(props.currentUser?.id || 0) === Number(profile.value.user?.id || 0))
const canSendMessage = computed(() => Boolean(props.currentUser?.id) && !isSelfProfile.value && Boolean(profile.value.user?.id))
const isUserSuspended = computed(() => String(profile.value.user?.review_status || '') === 'suspended')
const profileStateLabel = computed(() => {
  const user = profile.value.user || {}
  const review = String(user.review_status || '')
  if (!Boolean(user.is_active)) return '账号已禁用'
  if (review === 'suspended') return '账号已封禁'
  if (review === 'deleted') return '账号已删除'
  if (review === 'pending') return '待审核'
  return '正常'
})

function authHeaders() {
  return props.authToken ? { Authorization: `Bearer ${props.authToken}` } : {}
}

function requireAuth() {
  emit('auth-required')
}

function parseRoute() {
  const hash = String(window.location.hash || '').trim()
  const match = hash.match(/^#\/user\/(\d+)$/i)
  if (!match) {
    routeUserId.value = null
    return
  }
  const uid = Number(match[1] || 0)
  routeUserId.value = Number.isFinite(uid) && uid > 0 ? uid : null
}

function formatTime(value) {
  if (!value) return '--'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('zh-CN', { hour12: false })
}

async function loadProfile() {
  if (!routeUserId.value) return
  try {
    const res = await axios.get(`${props.apiBase}/users/${routeUserId.value}/profile`, { headers: authHeaders() })
    profile.value = res.data || { user: null, stats: {}, recent_posts: [], recent_comments: [] }
  } catch {
    ElMessage.error('用户主页加载失败')
  }
}

function openPost(postId) {
  window.location.hash = `#/forum/post/${postId}`
}

function goBack() {
  window.history.length > 1 ? window.history.back() : (window.location.hash = '#/forum')
}

async function sendPrivateMessage() {
  if (!props.currentUser || !props.authToken) return requireAuth()
  const recipientId = Number(profile.value.user?.id || 0)
  if (!recipientId) return
  let body = ''
  try {
    const res = await ElMessageBox.prompt(
      `给 ${profile.value.user?.display_name || profile.value.user?.username || '该用户'} 发送私信`,
      '发送私信',
      {
        inputType: 'textarea',
        inputPlaceholder: '请输入私信内容',
        confirmButtonText: '发送',
        cancelButtonText: '取消',
        inputValidator: (value) => (String(value || '').trim().length < 1 ? '私信内容不能为空' : true)
      }
    )
    body = String(res.value || '').trim()
  } catch {
    return
  }
  try {
    await axios.post(
      `${props.apiBase}/mail/send`,
      { recipient_id: recipientId, subject: '站内私信', body },
      { headers: authHeaders() }
    )
    ElMessage.success('私信发送成功')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '私信发送失败')
  }
}

async function handleUserModeration(action) {
  if (!isAdminViewer.value || !props.authToken) return requireAuth()
  if (isSelfProfile.value) return ElMessage.warning('请在管理员面板中处理自己的账号状态')
  const uid = Number(profile.value.user?.id || 0)
  if (!uid) return
  const map = {
    suspend: {
      title: '封禁用户',
      confirm: '确认封禁该用户吗？封禁后该账号将无法继续正常使用。',
      payload: { review_status: 'suspended', is_active: true },
      success: '用户已封禁'
    },
    restore: {
      title: '解除封禁',
      confirm: '确认解除该用户的封禁状态吗？',
      payload: { review_status: 'approved', is_active: true },
      success: '用户状态已恢复'
    },
    delete: {
      title: '删除用户',
      confirm: '确认删除该用户吗？该用户将被标记为删除状态并强制下线。',
      payload: { review_status: 'deleted', is_active: false },
      success: '用户已删除'
    }
  }
  const config = map[action]
  if (!config) return
  try {
    await ElMessageBox.confirm(config.confirm, config.title, {
      confirmButtonText: '确认',
      cancelButtonText: '取消',
      type: 'warning'
    })
  } catch {
    return
  }
  try {
    await axios.post(`${props.apiBase}/admin/users/${uid}/update`, config.payload, { headers: authHeaders() })
    if (action === 'delete') {
      ElMessage.success(config.success)
      goBack()
      return
    }
    await loadProfile()
    ElMessage.success(config.success)
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '用户状态更新失败')
  }
}

async function removeUserPost(post) {
  if (!isAdminViewer.value || !props.authToken) return requireAuth()
  const postId = Number(post?.id || 0)
  if (!postId) return
  try {
    await ElMessageBox.confirm(`确认删除帖子《${post?.title || '未命名帖子'}》吗？`, '删除帖子', {
      confirmButtonText: '确认删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
  } catch {
    return
  }
  try {
    await axios.post(`${props.apiBase}/admin/posts/${postId}/update`, { status: 'deleted' }, { headers: authHeaders() })
    await loadProfile()
    ElMessage.success('帖子已删除')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '删除帖子失败')
  }
}

function onHashChange() {
  parseRoute()
  loadProfile()
}

onMounted(() => {
  parseRoute()
  loadProfile()
  window.addEventListener('hashchange', onHashChange)
})

onBeforeUnmount(() => {
  window.removeEventListener('hashchange', onHashChange)
})
</script>

<style scoped>
.user-public-shell {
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
  padding: 16px 18px;
}

.head-row,
.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.head-left,
.head-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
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

h3 {
  margin: 0;
  color: #233a57;
}

.state-pill {
  padding: 5px 10px;
  border-radius: 999px;
  border: 1px solid #d8e3f1;
  background: #f2f7fd;
  font-size: 12px;
  font-weight: 700;
  color: #5f7fa8;
}

.ghost-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 34px;
  border: 0;
  border-radius: 12px;
  padding: 0 12px;
  color: #56789f;
  background: #eef4fb;
  font-weight: 700;
  font-family: inherit;
  line-height: 1;
  text-decoration: none;
  cursor: pointer;
}

.ghost-btn.small {
  height: 30px;
  font-size: 12px;
  padding: 0 10px;
}

.ghost-btn.warn {
  color: #ab5156;
  background: #fff3f3;
  border: 1px solid #f0d1d3;
}

.bio,
.item-body,
.minor-text {
  color: #5f7594;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.stat-card {
  padding: 12px;
  border: 1px solid #dce5f0;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.88);
}

.stat-card span {
  font-size: 12px;
  color: #7388a5;
}

.stat-card strong {
  display: block;
  margin-top: 6px;
  color: #233a57;
}

.list {
  display: grid;
}

.line-item {
  padding: 10px 0;
  border-top: 1px solid #e5edf7;
  cursor: pointer;
}

.line-item:first-child {
  border-top: 0;
  padding-top: 0;
}

.post-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.post-main {
  min-width: 0;
}

.item-title {
  font-weight: 700;
  color: #233a57;
}

.back-icon-btn {
  width: 34px;
  height: 34px;
  border: 0;
  border-radius: 10px;
  color: #4f719f;
  background: #edf4fb;
  font-size: 22px;
  line-height: 34px;
  cursor: pointer;
}

.empty-note {
  padding: 14px 0;
  color: #7588a3;
}

.top-gap {
  margin-top: 12px;
}

@media (max-width: 960px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }

  .head-row,
  .head-left,
  .post-row {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
