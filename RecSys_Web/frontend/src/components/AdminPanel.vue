<template>
  <div class="admin-shell">
    <section class="surface-card block">
      <div class="section-head">
        <div>
          <div class="section-kicker">管理员面板</div>
          <h3>进行社区审核与内容治理</h3>
        </div>
        <div class="row wrap">
          <button class="ghost-btn small collapse-btn" @click="toggleSection('overview')">
            {{ isSectionCollapsed('overview') ? '展开' : '收起' }}
          </button>
          <button v-if="isAdmin" class="primary-btn" :disabled="loading" @click="loadOverview">
            {{ loading ? '刷新中...' : '刷新面板' }}
          </button>
        </div>
      </div>

      <div v-show="!isSectionCollapsed('overview')">
        <template v-if="!currentUser">
          <div class="empty-note top-gap">尚未登录，请先登录管理员账号。</div>
          <div class="row top-gap">
            <button class="primary-btn" @click="emit('auth-required')">去登录</button>
          </div>
        </template>

        <template v-else-if="!isAdmin">
          <div class="empty-note top-gap">当前账号不是管理员，无法访问管理功能。</div>
        </template>

        <template v-else>
          <div class="stats-grid top-gap">
            <article class="stat-card">
              <span>活跃用户</span>
              <strong>{{ overview.stats?.users || 0 }}</strong>
            </article>
            <article class="stat-card">
              <span>禁言中用户</span>
              <strong>{{ overview.stats?.muted_users || 0 }}</strong>
            </article>
            <article class="stat-card">
              <span>帖子总数</span>
              <strong>{{ overview.stats?.posts || 0 }}</strong>
            </article>
            <article class="stat-card">
              <span>待审核帖子</span>
              <strong>{{ overview.stats?.pending_posts || 0 }}</strong>
            </article>
          </div>
        </template>
      </div>
    </section>

    <section v-if="isAdmin" class="surface-card block">
      <div class="section-head">
        <div>
          <div class="section-kicker muted">新闻刷新调度</div>
          <h4>自动定时刷新配置</h4>
        </div>
        <button class="ghost-btn small collapse-btn" @click="toggleSection('scheduler')">
          {{ isSectionCollapsed('scheduler') ? '展开' : '收起' }}
        </button>
      </div>
      <div v-show="!isSectionCollapsed('scheduler')">
        <div class="scheduler-grid top-gap">
          <label class="dataset-field">
            <span>启用自动刷新</span>
            <select v-model="refreshConfig.enabled">
              <option :value="true">启用</option>
              <option :value="false">停用</option>
            </select>
          </label>
          <label class="dataset-field">
            <span>刷新间隔（分钟）</span>
            <input v-model.number="refreshConfig.interval_minutes" type="number" min="5" max="1440" />
          </label>
          <label class="dataset-field">
            <span>每源抓取上限</span>
            <input v-model.number="refreshConfig.limit_per_source" type="number" min="1" max="50" />
          </label>
        </div>

        <div class="row wrap top-gap">
          <button class="primary-btn" :disabled="savingRefreshConfig" @click="saveRefreshConfig">
            {{ savingRefreshConfig ? '保存中...' : '保存调度配置' }}
          </button>
          <button class="ghost-btn" :disabled="runningNewsRefreshNow" @click="runNewsRefreshNow">
            {{ runningNewsRefreshNow ? '刷新中...' : '立即手动刷新一次' }}
          </button>
        </div>

        <div class="minor-text top-gap">
          最近执行：{{ refreshConfig.last_run_at || '--' }} ｜ 触发方式：{{ refreshConfig.last_trigger || '--' }} ｜ 最近结果：新增 {{ refreshConfig.last_result?.inserted || 0 }}、更新 {{ refreshConfig.last_result?.updated || 0 }}、清理 {{ refreshConfig.last_result?.deleted || 0 }}、错误 {{ refreshConfig.last_result?.error_count || 0 }}
        </div>
      </div>
    </section>

    <section v-if="isAdmin" class="surface-card block">
      <div class="section-head">
        <div>
          <div class="section-kicker muted">数据集管理</div>
          <h4>更新算法结果文件</h4>
        </div>
        <button class="ghost-btn small collapse-btn" @click="toggleSection('dataset')">
          {{ isSectionCollapsed('dataset') ? '展开' : '收起' }}
        </button>
      </div>
      <div v-show="!isSectionCollapsed('dataset')">
        <div class="row wrap top-gap">
          <button class="primary-btn" :disabled="reloadingDataset" @click="reloadDataset">
            {{ reloadingDataset ? '重载中...' : '重载内存数据' }}
          </button>
        </div>

        <div class="dataset-upload-grid top-gap">
          <label class="dataset-field">
            <span>目标文件</span>
            <select v-model="selectedDatasetKey">
              <option v-for="item in datasetItems" :key="item.key" :value="item.key">
                {{ item.label }}
              </option>
            </select>
          </label>

          <label class="dataset-field">
            <span>上传文件</span>
            <input type="file" accept=".csv,.json,.txt" @change="onDatasetFileSelected" />
          </label>
        </div>

        <div v-if="selectedDatasetMeta?.description" class="minor-text top-gap">
          文件用途：{{ selectedDatasetMeta.description }}
        </div>

        <div class="row wrap top-gap">
          <button class="ghost-btn" :disabled="uploadingDataset || !selectedDatasetKey || !selectedDatasetFile" @click="uploadDataset">
            {{ uploadingDataset ? '上传中...' : '上传并重载' }}
          </button>
        </div>

        <div class="minor-text top-gap">
          上传后会覆盖目标文件，并自动重载当前后端内存中的推荐数据。
        </div>

        <div class="list-grid top-gap">
          <article v-for="item in datasetItems" :key="`dataset-${item.key}`" class="item-card">
            <div class="item-head">
              <div class="item-title">{{ item.label }}</div>
              <span :class="['state-pill', item.exists ? 'ok' : 'warn']">{{ item.exists ? '已就绪' : '缺失' }}</span>
            </div>
            <div v-if="item.description" class="minor-text top-gap">{{ item.description }}</div>
            <div class="minor-text top-gap">{{ item.path_relative || item.path }}</div>
            <div class="minor-text top-gap">
              大小 {{ formatBytes(item.size_bytes) }} ｜ 更新时间 {{ item.updated_at || '--' }}
            </div>
          </article>
          <div v-if="!datasetItems.length" class="empty-note">暂无数据集状态</div>
        </div>
      </div>
    </section>

    <section v-if="isAdmin" class="surface-card block">
      <div class="section-head">
        <div>
          <div class="section-kicker muted">用户管理</div>
          <h4>最近账号</h4>
        </div>
        <button class="ghost-btn small collapse-btn" @click="toggleSection('users')">
          {{ isSectionCollapsed('users') ? '展开' : '收起' }}
        </button>
      </div>
      <div v-show="!isSectionCollapsed('users')" class="list-grid top-gap">
        <article v-for="user in overview.recent_users || []" :key="`u-${user.id}`" class="item-card">
          <div class="item-head">
            <div>
              <div class="item-title">{{ user.display_name }}</div>
              <div class="minor-text">@{{ user.username }}</div>
            </div>
            <span :class="['state-pill', user.role === 'admin' ? 'admin' : 'user']">{{ user.role === 'admin' ? '管理员' : '普通用户' }}</span>
          </div>

          <div class="minor-text top-gap">
            状态：{{ user.is_active ? '启用中' : '已停用' }}<span v-if="user.is_muted"> ｜ 禁言至 {{ formatMuteUntil(user.muted_until) }}</span>
          </div>

          <div class="row wrap top-gap">
            <button
              class="ghost-btn small"
              :disabled="updatingUserId === user.id || user.role === 'admin'"
              @click="updateUser(user, { role: 'admin' }, '已设为管理员')"
            >
              {{ user.role === 'admin' ? '已是管理员' : '设为管理员' }}
            </button>
            <label v-if="user.role !== 'admin'" class="inline-input">
              <span>{{ user.is_muted ? '增减' : '禁言' }}</span>
              <input
                v-model.number="userMuteDays[user.id]"
                type="number"
                min="-365"
                max="3650"
                step="1"
              />
              <span>天</span>
            </label>
            <button
              v-if="user.role !== 'admin'"
              class="ghost-btn small warn"
              :disabled="updatingUserId === user.id"
              @click="handleMuteAdjust(user)"
            >
              {{ user.is_muted ? '增减禁言 N 天' : (Number(userMuteDays[user.id] || 0) > 0 ? `禁言 ${Number(userMuteDays[user.id])} 天` : '禁言账号 N 天') }}
            </button>
            <button
              v-if="user.role !== 'admin'"
              class="ghost-btn small"
              :disabled="updatingUserId === user.id"
              @click="handleUnmuteClick(user)"
            >
              解禁言
            </button>
            <button
              v-if="user.role !== 'admin'"
              class="ghost-btn small"
              :class="{ warn: user.is_active }"
              :disabled="updatingUserId === user.id"
              @click="confirmAndUpdateUser(user, { is_active: !user.is_active }, user.is_active ? '停用账号' : '解封账号', user.is_active ? '账号已停用' : '账号已解封')"
            >
              {{ user.is_active ? '停用账号' : '解封账号' }}
            </button>
          </div>
        </article>
        <div v-if="!(overview.recent_users || []).length" class="empty-note">暂无用户数据</div>
      </div>
    </section>

    <section v-if="isAdmin" class="surface-card block">
      <div class="section-head">
        <div>
          <div class="section-kicker muted">帖子管理</div>
          <h4>最近帖子</h4>
        </div>
        <button class="ghost-btn small collapse-btn" @click="toggleSection('posts')">
          {{ isSectionCollapsed('posts') ? '展开' : '收起' }}
        </button>
      </div>
      <div v-show="!isSectionCollapsed('posts')" class="list-grid top-gap">
        <article v-for="post in overview.recent_posts || []" :key="`p-${post.id}`" class="item-card">
          <div class="item-head">
            <div>
              <div class="item-title">{{ post.title }}</div>
              <div class="minor-text">{{ post.category?.name || '--' }} ｜ {{ post.author?.display_name || '--' }}</div>
            </div>
            <div class="badge-row">
              <span v-for="badge in postBadges(post)" :key="`badge-${post.id}-${badge.label}`" :class="['state-pill', badge.tone]">
                {{ badge.label }}
              </span>
            </div>
          </div>

          <div class="minor-text top-gap">
            浏览 {{ post.view_count || 0 }} ｜ 评论 {{ post.comment_count || 0 }} ｜ 点赞 {{ post.like_count || 0 }}
          </div>

          <div v-if="post.status !== 'deleted'" class="row wrap top-gap">
            <button class="ghost-btn small" @click="jumpToPost(post.id)">打开详情</button>
            <button class="ghost-btn small" :disabled="updatingPostId === post.id" @click="updatePost(post, { pinned: !post.pinned }, post.pinned ? '已取消置顶' : '已设为置顶')">
              {{ post.pinned ? '取消置顶' : '设为置顶' }}
            </button>
            <button class="ghost-btn small" :disabled="updatingPostId === post.id" @click="updatePost(post, { featured: !post.featured }, post.featured ? '已取消精选' : '已设为精选')">
              {{ post.featured ? '取消精选' : '设为精选' }}
            </button>
            <button class="ghost-btn small" :disabled="updatingPostId === post.id" @click="confirmAndUpdatePost(post, { locked: !post.locked }, post.locked ? '解除锁帖' : '锁定帖子', post.locked ? '已解除锁帖' : '已锁定帖子')">
              {{ post.locked ? '解锁' : '锁帖' }}
            </button>
            <button
              v-if="post.status === 'pending' || post.status === 'hidden' || post.status === 'rejected'"
              class="ghost-btn small"
              :disabled="updatingPostId === post.id"
              @click="updatePost(post, { status: 'published' }, post.status === 'pending' ? '帖子已审核发布' : '帖子已发布')"
            >
              {{ post.status === 'pending' ? '通过发布' : '发布' }}
            </button>
            <button class="ghost-btn small warn" :disabled="updatingPostId === post.id" @click="confirmAndUpdatePost(post, { status: 'deleted' }, '删除帖子', '帖子已删除')">删除</button>
          </div>
          <div v-else class="minor-text top-gap">该帖子已删除，不提供进一步管理操作。</div>
        </article>
        <div v-if="!(overview.recent_posts || []).length" class="empty-note">暂无帖子数据</div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const props = defineProps({
  apiBase: { type: String, required: true },
  authToken: { type: String, default: '' },
  currentUser: { type: Object, default: null }
})

const emit = defineEmits(['auth-required'])

const overview = ref({ stats: {}, recent_users: [], recent_posts: [] })
const loading = ref(false)
const updatingUserId = ref(0)
const updatingPostId = ref(0)
const userMuteDays = ref({})
const datasetItems = ref([])
const selectedDatasetKey = ref('')
const selectedDatasetFile = ref(null)
const uploadingDataset = ref(false)
const reloadingDataset = ref(false)
const savingRefreshConfig = ref(false)
const runningNewsRefreshNow = ref(false)
const refreshConfig = ref({
  enabled: true,
  interval_minutes: 120,
  limit_per_source: 10,
  last_run_at: '',
  last_trigger: '',
  last_result: {}
})
const sectionCollapsed = ref({
  overview: false,
  scheduler: false,
  dataset: false,
  users: false,
  posts: false
})

const isAdmin = computed(() => props.currentUser?.role === 'admin')
const authHeaders = computed(() => (props.authToken ? { Authorization: `Bearer ${props.authToken}` } : {}))
const selectedDatasetMeta = computed(() => {
  const key = String(selectedDatasetKey.value || '').trim()
  return (datasetItems.value || []).find((x) => String(x?.key || '').trim() === key) || null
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

function postStatusLabel(post) {
  const status = String(post?.status || '').toLowerCase()
  if (status === 'deleted') return '被删除帖子'
  if (status === 'pending') return '待审核帖子'
  if (status === 'hidden') return '隐藏帖子'
  if (status === 'rejected') return '已驳回帖子'
  if (status === 'published' && post?.pinned) return '置顶帖子'
  if (status === 'published' && post?.featured) return '精选帖子'
  if (status === 'published') return '审核后正常帖子'
  return post?.status || '--'
}

function postBadges(post) {
  const badges = []
  const status = String(post?.status || '').toLowerCase()
  if (post?.pinned) {
    badges.push({ label: '置顶帖子', tone: 'ok' })
  }
  if (post?.featured) {
    badges.push({ label: '精选帖子', tone: 'ok' })
  }
  if (status === 'deleted') {
    badges.push({ label: '被删除帖子', tone: 'warn' })
  } else if (status === 'pending') {
    badges.push({ label: '待审核帖子', tone: 'warn' })
  } else if (status === 'hidden') {
    badges.push({ label: '隐藏帖子', tone: 'warn' })
  } else if (status === 'rejected') {
    badges.push({ label: '已驳回帖子', tone: 'warn' })
  } else if (!post?.pinned && !post?.featured) {
    badges.push({ label: postStatusLabel(post), tone: 'ok' })
  }
  return badges
}

function formatMuteUntil(value) {
  const text = String(value || '').trim()
  if (!text) return '--'
  const dt = new Date(text)
  if (!Number.isFinite(dt.getTime())) return text
  const y = dt.getFullYear()
  const m = String(dt.getMonth() + 1).padStart(2, '0')
  const d = String(dt.getDate()).padStart(2, '0')
  const hh = String(dt.getHours()).padStart(2, '0')
  const mm = String(dt.getMinutes()).padStart(2, '0')
  return `${y}-${m}-${d} ${hh}:${mm}`
}

function localizeAdminMessage(message) {
  const code = String(message || '').trim()
  if (code === 'admin_account_protected') return '管理员账号受保护，不能被禁言或停用'
  return code || '操作失败'
}

function syncUserMuteDays() {
  const next = {}
  for (const row of overview.value?.recent_users || []) {
    const existing = Number(userMuteDays.value?.[row.id])
    if (Number.isFinite(existing)) {
      next[row.id] = Math.trunc(existing)
      continue
    }
    next[row.id] = row?.is_muted ? 0 : 7
  }
  userMuteDays.value = next
}

function remainingMuteDays(user) {
  const raw = String(user?.muted_until || '').trim()
  if (!raw) return 0
  const target = new Date(raw)
  if (!Number.isFinite(target.getTime())) return 0
  const diff = target.getTime() - Date.now()
  if (diff <= 0) return 0
  return Math.max(0, Math.ceil(diff / (24 * 60 * 60 * 1000)))
}

function patchOverviewUser(updatedUser) {
  const uid = Number(updatedUser?.id || 0)
  if (!uid) return
  const rows = Array.isArray(overview.value?.recent_users) ? [...overview.value.recent_users] : []
  const idx = rows.findIndex((row) => Number(row?.id || 0) === uid)
  if (idx >= 0) {
    rows[idx] = { ...rows[idx], ...updatedUser }
  } else {
    rows.unshift(updatedUser)
  }
  overview.value = { ...(overview.value || {}), recent_users: rows }
  syncUserMuteDays()
}

function buildLocalUserPatch(user, payload) {
  const next = { ...(user || {}) }
  if (!next?.id) return null

  if (Object.prototype.hasOwnProperty.call(payload || {}, 'role')) {
    next.role = String(payload.role || next.role || 'user')
  }
  if (Object.prototype.hasOwnProperty.call(payload || {}, 'is_active')) {
    next.is_active = Boolean(payload.is_active)
  }
  if (Object.prototype.hasOwnProperty.call(payload || {}, 'mute_days')) {
    const days = Math.max(0, Number(payload?.mute_days || 0))
    if (!Number.isFinite(days) || days <= 0) {
      next.is_muted = false
      next.muted_until = ''
    } else {
      next.is_muted = true
      next.muted_until = new Date(Date.now() + days * 24 * 60 * 60 * 1000).toISOString()
    }
  }
  return next
}

async function handleUnmuteClick(user) {
  if (!user?.is_muted) {
    ElMessage.info('该用户当前未被禁言')
    return
  }
  await confirmAndUpdateUser(user, { mute_days: 0 }, '解除禁言', '已解除禁言')
}

async function handleMuteAdjust(user) {
  const uid = Number(user?.id || 0)
  if (!uid) return
  const rawDelta = Number(userMuteDays.value?.[uid] ?? 0)
  if (!Number.isFinite(rawDelta)) {
    ElMessage.warning('禁言天数格式无效')
    return
  }
  const delta = Math.trunc(rawDelta)

  if (user?.is_muted) {
    if (delta === 0) {
      ElMessage.info('请输入正数或负数来增减禁言天数')
      return
    }
    const currentDays = remainingMuteDays(user)
    const nextDays = Math.max(0, currentDays + delta)
    const actionText = delta > 0 ? `增加禁言 ${delta} 天` : `减少禁言 ${Math.abs(delta)} 天`
    const successText = nextDays > 0 ? `禁言已调整，剩余约 ${nextDays} 天` : '已解除禁言'
    await confirmAndUpdateUser(user, { mute_days: nextDays }, actionText, successText)
    return
  }

  if (delta <= 0) {
    ElMessage.warning('请填写大于 0 的禁言天数')
    return
  }
  await confirmAndUpdateUser(user, { mute_days: delta }, `禁言账号 ${delta} 天`, `已禁言 ${delta} 天`)
}

function patchOverviewPost(updatedPost) {
  const pid = Number(updatedPost?.id || 0)
  if (!pid) return
  const rows = Array.isArray(overview.value?.recent_posts) ? [...overview.value.recent_posts] : []
  const idx = rows.findIndex((row) => Number(row?.id || 0) === pid)
  if (idx >= 0) {
    rows[idx] = { ...rows[idx], ...updatedPost }
  } else {
    rows.unshift(updatedPost)
  }
  overview.value = { ...(overview.value || {}), recent_posts: rows }
}

function jumpToPost(postId) {
  window.location.hash = `#/forum/post/${postId}`
}

function formatBytes(value) {
  const n = Number(value || 0)
  if (!Number.isFinite(n) || n <= 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  let idx = 0
  let cur = n
  while (cur >= 1024 && idx < units.length - 1) {
    cur /= 1024
    idx += 1
  }
  return `${cur.toFixed(cur >= 10 || idx === 0 ? 0 : 1)} ${units[idx]}`
}

async function loadOverview() {
  if (!props.currentUser) {
    emit('auth-required')
    return
  }
  if (!isAdmin.value) return

  loading.value = true
  try {
    const res = await axios.get(`${props.apiBase}/admin/overview`, { headers: authHeaders.value })
    overview.value = res.data || { stats: {}, recent_users: [], recent_posts: [] }
    syncUserMuteDays()
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '管理员面板加载失败')
  } finally {
    loading.value = false
  }
}

async function loadRefreshConfig() {
  if (!isAdmin.value) return
  try {
    const res = await axios.get(`${props.apiBase}/admin/news/refresh-config`, { headers: authHeaders.value })
    const cfg = res.data?.config || {}
    refreshConfig.value = {
      enabled: Boolean(cfg.enabled ?? true),
      interval_minutes: Number(cfg.interval_minutes || 120),
      limit_per_source: Number(cfg.limit_per_source || 10),
      last_run_at: cfg.last_run_at || '',
      last_trigger: cfg.last_trigger || '',
      last_result: cfg.last_result || {}
    }
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '新闻刷新配置加载失败')
  }
}

async function saveRefreshConfig() {
  if (!isAdmin.value) {
    emit('auth-required')
    return
  }
  savingRefreshConfig.value = true
  try {
    const payload = {
      enabled: Boolean(refreshConfig.value.enabled),
      interval_minutes: Number(refreshConfig.value.interval_minutes || 120),
      limit_per_source: Number(refreshConfig.value.limit_per_source || 10)
    }
    const res = await axios.post(`${props.apiBase}/admin/news/refresh-config`, payload, { headers: authHeaders.value })
    const cfg = res.data?.config || {}
    refreshConfig.value = {
      enabled: Boolean(cfg.enabled ?? true),
      interval_minutes: Number(cfg.interval_minutes || 120),
      limit_per_source: Number(cfg.limit_per_source || 10),
      last_run_at: cfg.last_run_at || '',
      last_trigger: cfg.last_trigger || '',
      last_result: cfg.last_result || {}
    }
    ElMessage.success('新闻自动刷新配置已保存')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '新闻刷新配置保存失败')
  } finally {
    savingRefreshConfig.value = false
  }
}

async function runNewsRefreshNow() {
  if (!isAdmin.value) {
    emit('auth-required')
    return
  }
  runningNewsRefreshNow.value = true
  try {
    await axios.post(
      `${props.apiBase}/news/refresh`,
      { limit_per_source: Number(refreshConfig.value.limit_per_source || 10) },
      { headers: authHeaders.value }
    )
    await loadRefreshConfig()
    ElMessage.success('新闻已完成一次手动刷新')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '手动刷新新闻失败')
  } finally {
    runningNewsRefreshNow.value = false
  }
}

async function loadDatasetStatus() {
  if (!isAdmin.value) return
  try {
    const res = await axios.get(`${props.apiBase}/admin/datasets/status`, { headers: authHeaders.value })
    const items = Array.isArray(res.data?.items) ? res.data.items : []
    datasetItems.value = items
    if (!selectedDatasetKey.value || !items.some((x) => x.key === selectedDatasetKey.value)) {
      selectedDatasetKey.value = items[0]?.key || ''
    }
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '数据集状态加载失败')
  }
}

function onDatasetFileSelected(event) {
  const target = event?.target
  const file = target?.files?.[0] || null
  selectedDatasetFile.value = file
}

async function reloadDataset() {
  if (!isAdmin.value) {
    emit('auth-required')
    return
  }
  reloadingDataset.value = true
  try {
    await axios.post(`${props.apiBase}/admin/datasets/reload`, {}, { headers: authHeaders.value })
    await loadDatasetStatus()
    ElMessage.success('数据集已重载')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '数据集重载失败')
  } finally {
    reloadingDataset.value = false
  }
}

async function uploadDataset() {
  if (!isAdmin.value) {
    emit('auth-required')
    return
  }
  if (!selectedDatasetKey.value) {
    ElMessage.warning('请先选择目标文件')
    return
  }
  if (!selectedDatasetFile.value) {
    ElMessage.warning('请先选择要上传的文件')
    return
  }

  uploadingDataset.value = true
  try {
    const formData = new FormData()
    formData.append('target_key', selectedDatasetKey.value)
    formData.append('reload', '1')
    formData.append('file', selectedDatasetFile.value)
    await axios.post(`${props.apiBase}/admin/datasets/upload`, formData, {
      headers: {
        ...authHeaders.value,
        'Content-Type': 'multipart/form-data'
      }
    })
    selectedDatasetFile.value = null
    await loadDatasetStatus()
    ElMessage.success('数据集上传并重载完成')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '数据集上传失败')
  } finally {
    uploadingDataset.value = false
  }
}

async function updateUser(user, payload, successMessage = '用户状态已更新') {
  if (!isAdmin.value) {
    emit('auth-required')
    return
  }
  updatingUserId.value = Number(user?.id || 0)
  const previousUser = user ? { ...user } : null
  const optimisticUser = buildLocalUserPatch(user, payload)
  if (optimisticUser) {
    patchOverviewUser(optimisticUser)
  }
  try {
    const res = await axios.post(`${props.apiBase}/admin/users/${user.id}/update`, payload, { headers: authHeaders.value })
    patchOverviewUser(res.data?.user || optimisticUser)
    ElMessage.success(successMessage || '用户状态已更新')
    window.setTimeout(() => { loadOverview() }, 250)
  } catch (err) {
    if (previousUser?.id) {
      patchOverviewUser(previousUser)
    }
    ElMessage.error(localizeAdminMessage(err?.response?.data?.message || '用户更新失败'))
  } finally {
    updatingUserId.value = 0
  }
}

async function confirmAndUpdateUser(user, payload, actionText, successMessage = '') {
  if (Object.prototype.hasOwnProperty.call(payload || {}, 'mute_days')) {
    const muteDays = Number(payload?.mute_days || 0)
    if (!Number.isFinite(muteDays)) {
      ElMessage.warning('禁言天数格式无效')
      return
    }
    if (muteDays < 0) {
      ElMessage.warning('禁言天数不能小于 0')
      return
    }
    if (muteDays > 0 && muteDays < 1) {
      ElMessage.warning('请先输入禁言天数（至少 1 天）')
      return
    }
  }
  try {
    await ElMessageBox.confirm(
      `确认执行“${actionText}”吗？该操作可能影响用户使用权限。`,
      '风险操作确认',
      {
        confirmButtonText: '确认',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
  } catch {
    return
  }
  await updateUser(user, payload, successMessage || `${actionText}已生效`)
}

async function updatePost(post, payload, successMessage = '帖子状态已更新') {
  if (!isAdmin.value) {
    emit('auth-required')
    return
  }
  updatingPostId.value = Number(post?.id || 0)
  try {
    const res = await axios.post(`${props.apiBase}/admin/posts/${post.id}/update`, payload, { headers: authHeaders.value })
    patchOverviewPost(res.data?.post || null)
    ElMessage.success(successMessage || '帖子状态已更新')
    loadOverview()
  } catch (err) {
    ElMessage.error(localizeAdminMessage(err?.response?.data?.message || '帖子更新失败'))
  } finally {
    updatingPostId.value = 0
  }
}

async function confirmAndUpdatePost(post, payload, actionText, successMessage = '') {
  try {
    await ElMessageBox.confirm(
      `确认执行“${actionText}”吗？此操作可能影响帖子可见性。`,
      '风险操作确认',
      {
        confirmButtonText: '确认',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
  } catch {
    return
  }
  await updatePost(post, payload, successMessage || `${actionText}已生效`)
}

watch(
  () => props.authToken,
  () => {
    if (isAdmin.value) {
      loadOverview()
      loadDatasetStatus()
      loadRefreshConfig()
    }
  }
)

watch(
  () => props.currentUser?.role,
  () => {
    if (isAdmin.value) {
      loadOverview()
      loadDatasetStatus()
      loadRefreshConfig()
    }
  }
)

onMounted(() => {
  if (isAdmin.value) {
    loadOverview()
    loadDatasetStatus()
    loadRefreshConfig()
  }
})
</script>

<style scoped>
.admin-shell {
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

.section-kicker {
  font-size: 13px;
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

.section-head h3,
.section-head h4 {
  margin: 0;
  color: #233a57;
}

.stats-grid,
.list-grid {
  display: grid;
  gap: 10px;
}

.dataset-upload-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.scheduler-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.dataset-field {
  display: grid;
  gap: 6px;
  font-size: 14px;
  color: #607a9e;
}

.dataset-field select,
.dataset-field input[type="file"],
.dataset-field input[type="number"] {
  width: 100%;
  border: 1px solid #d5e0ee;
  border-radius: 12px;
  padding: 8px 10px;
  background: #fff;
  color: #314e75;
  font-family: inherit;
}

.stats-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.stat-card,
.item-card {
  padding: 14px;
  border: 1px solid #dce5f0;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.84);
}

.stat-card span,
.minor-text {
  font-size: 14px;
  color: #7388a5;
}

.stat-card strong {
  display: block;
  margin-top: 6px;
  font-size: 24px;
  color: #233a57;
}

.item-head,
.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.badge-row {
  display: inline-flex;
  align-items: center;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 6px;
}

.row.wrap {
  flex-wrap: wrap;
  justify-content: flex-start;
}

.inline-input {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #5a7599;
  font-size: 13px;
  font-weight: 700;
}

.inline-input input {
  width: 70px;
  height: 34px;
  border: 1px solid #d5e0ee;
  border-radius: 10px;
  padding: 0 8px;
  color: #2f4d74;
  background: #fff;
}

.item-title {
  font-weight: 800;
  color: #233a57;
}

.state-pill {
  padding: 5px 10px;
  font-size: 13px;
  font-weight: 700;
  border-radius: 999px;
  background: #eef2f7;
  color: #6f7d93;
}

.state-pill.ok {
  color: #507d61;
  background: #eef9f1;
}

.state-pill.warn {
  color: #b25055;
  background: #fff0f0;
}

.state-pill.admin {
  color: #4f72a3;
  background: #edf3fb;
}

.state-pill.user {
  color: #6f7d93;
  background: #eef2f7;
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
  border-radius: 14px;
}

.ghost-btn.small {
  height: 34px;
  padding: 0 12px;
  font-size: 13px;
}

.collapse-btn {
  min-width: 72px;
}

.ghost-btn.warn {
  color: #b25055;
  background: #fff0f0;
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

@media (max-width: 1200px) {
  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }

  .dataset-upload-grid {
    grid-template-columns: 1fr;
  }

  .scheduler-grid {
    grid-template-columns: 1fr;
  }

  .section-head,
  .item-head,
  .row {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
