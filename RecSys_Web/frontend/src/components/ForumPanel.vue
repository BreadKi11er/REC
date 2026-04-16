<template>
  <div class="forum-shell">
    <section v-if="!isDetailRoute" class="surface-card hero">
      <div class="hero-main">
        <div class="section-kicker">论坛</div>
        <p>支持按分类浏览、关键词检索、发帖评论。</p>
      </div>
      <div class="hero-side">
        <article class="stat-tile">
          <span>帖子数</span>
          <strong>{{ overview.stats.post_count || 0 }}</strong>
        </article>
        <article class="stat-tile">
          <span>评论数</span>
          <strong>{{ overview.stats.comment_count || 0 }}</strong>
        </article>
        <article class="stat-tile">
          <span>活跃用户</span>
          <strong>{{ overview.stats.user_count || 0 }}</strong>
        </article>
        <article class="stat-tile">
          <span>精选帖</span>
          <strong>{{ overview.stats.featured_count || 0 }}</strong>
        </article>
      </div>
    </section>

    <section v-if="!isDetailRoute" class="surface-card block">
      <div class="toolbar-row">
        <button :class="['filter-pill', { active: categoryFilter === '' }]" @click="changeCategory('')">全部讨论</button>
        <button
          v-for="category in overview.categories"
          :key="category.slug"
          :class="['filter-pill', { active: categoryFilter === category.slug }]"
          @click="changeCategory(category.slug)"
        >
          {{ category.name }}
          <span class="pill-count">{{ category.post_count }}</span>
        </button>
      </div>
      <div class="toolbar-row compact">
        <button :class="['filter-pill', { active: sortMode === 'latest' }]" @click="changeSort('latest')">最新</button>
        <button :class="['filter-pill', { active: sortMode === 'hot' }]" @click="changeSort('hot')">热门</button>
        <button :class="['filter-pill', { active: sortMode === 'active' }]" @click="changeSort('active')">最近活跃</button>
        <button :class="['filter-pill', { active: sortMode === 'pinned' }]" @click="changeSort('pinned')">置顶</button>
        <button :class="['filter-pill', { active: sortMode === 'featured' }]" @click="changeSort('featured')">精选</button>
      </div>
      <div class="search-row">
        <input
          v-model="searchKeyword"
          class="search-input"
          placeholder="搜索帖子标题、正文或标签"
          @keyup.enter="loadPosts"
        />
        <button class="primary-btn" :disabled="loadingPosts" @click="loadPosts">{{ loadingPosts ? '搜索中...' : '搜索帖子' }}</button>
        <button class="primary-btn" @click="toggleComposer">{{ composerOpen ? '收起发帖' : '发布新帖' }}</button>
      </div>
    </section>

    <section v-if="!isDetailRoute && composerOpen" class="surface-card block">
      <div class="section-head">
        <div>
          <div class="section-kicker muted">发帖</div>
          <h4>写下你的观点或实验观察</h4>
        </div>
      </div>
      <div class="composer-grid">
        <label class="field span-2">
          <span>标题</span>
          <input v-model="composer.title" type="text" placeholder="例如：如何做推荐算法的统一对照实验？" />
        </label>
        <label class="field">
          <span>分类</span>
          <select v-model="composer.category">
            <option v-for="category in overview.categories" :key="category.slug" :value="category.slug">{{ category.name }}</option>
          </select>
        </label>
        <label class="field">
          <span>标签</span>
          <input v-model="composer.tags" type="text" placeholder="例如：LightGCN, 消融实验, 论坛" />
        </label>
        <label class="field span-2">
          <span>正文</span>
          <textarea v-model="composer.body" rows="6" placeholder="写下你的想法、问题、方案或实验结论"></textarea>
        </label>
      </div>
      <div class="row top-gap">
        <button class="primary-btn" :disabled="posting" @click="submitPost">{{ posting ? '发布中...' : '确认发布' }}</button>
        <button class="ghost-btn" @click="composerOpen = false">取消</button>
      </div>
    </section>

    <section v-if="!isDetailRoute" class="feed-list">
      <div class="section-kicker muted">帖子列表</div>
      <article
        v-for="post in posts"
        :key="post.id"
        :class="['surface-card', 'post-item', { 'menu-open': isPostMenuOpen(post.id) }]"
        @click="goPost(post.id)"
      >
        <div class="post-head">
          <div class="row wrap">
            <span class="category-pill" :style="{ '--accent': post.category.accent }">{{ post.category.name }}</span>
            <span v-if="post.pinned" class="status-pill">置顶</span>
            <span v-if="post.featured" class="status-pill alt">精选</span>
            <span v-if="post.locked" class="status-pill muted">锁帖</span>
          </div>
          <button class="ghost-btn small" @click.stop="goPost(post.id)">查看详情</button>
        </div>
        <h4 class="post-title">{{ post.title }}</h4>
        <p class="post-excerpt">{{ post.excerpt }}</p>
        <div v-if="post.tags?.length" class="tag-row">
          <span v-for="tag in post.tags" :key="`${post.id}-${tag}`" class="tag-chip"># {{ tag }}</span>
        </div>
        <div class="post-foot">
          <div class="item-meta">
            <span>{{ post.author.display_name }}</span>
            <span>{{ formatTime(post.created_at) }}</span>
            <span>浏览 {{ post.view_count }}</span>
            <span>评论 {{ post.comment_count }}</span>
            <span>收藏 {{ post.favorite_count || 0 }}</span>
          </div>
          <div class="row post-foot-actions">
            <button class="icon-action-btn" :class="{ active: post.liked_by_me }" @click.stop="toggleLike(post)">
              <span>👍</span>
              <span>{{ post.like_count || 0 }}</span>
            </button>
            <button class="more-btn" @click.stop="togglePostMenu(post.id)" aria-label="帖子更多操作">⋯</button>
            <div v-if="isPostMenuOpen(post.id)" class="post-menu" @click.stop>
              <template v-if="isAdmin">
                <button class="post-menu-btn" @click="updatePostAdmin(post, { pinned: !post.pinned }, post.pinned ? '已取消置顶' : '已设为置顶')">
                  {{ post.pinned ? '取消置顶' : '设为置顶' }}
                </button>
                <button class="post-menu-btn" @click="updatePostAdmin(post, { featured: !post.featured }, post.featured ? '已取消精选' : '已设为精选')">
                  {{ post.featured ? '取消精选' : '设为精选' }}
                </button>
                <button class="post-menu-btn warn" @click="updatePostAdmin(post, { locked: !post.locked }, post.locked ? '已解除锁帖' : '已锁定帖子')">
                  {{ post.locked ? '解除锁帖' : '锁帖' }}
                </button>
              </template>
              <template v-else>
                <button class="post-menu-btn" @click="toggleFavorite(post)">
                  {{ post.favorited_by_me ? '取消收藏' : '收藏帖子' }}
                </button>
                <button class="post-menu-btn warn" @click="openReportDialog('post', post.id)">举报帖子</button>
              </template>
            </div>
          </div>
        </div>
      </article>
      <div v-if="!posts.length && !loadingPosts" class="surface-card empty-note">当前筛选下还没有帖子</div>
    </section>

    <section v-else-if="selectedPost" class="surface-card block detail-page">
      <div class="detail-header">
        <button class="back-icon-btn" @click="backToList" aria-label="返回论坛列表">←</button>
        <div>
          <div class="section-kicker muted">帖子详情</div>
          <h4>{{ selectedPost.post.title }}</h4>
        </div>
      </div>

      <article class="post-main top-gap">
        <div class="detail-meta row wrap">
          <span class="category-pill" :style="{ '--accent': selectedPost.post.category.accent }">{{ selectedPost.post.category.name }}</span>
          <span class="minor-text">{{ selectedPost.post.author.display_name }}</span>
          <span class="minor-text">{{ formatTime(selectedPost.post.created_at) }}</span>
          <span class="minor-text">浏览 {{ selectedPost.post.view_count }}</span>
          <span class="minor-text">点赞 {{ selectedPost.post.like_count }}</span>
          <span class="minor-text">收藏 {{ selectedPost.post.favorite_count || 0 }}</span>
        </div>
        <div v-if="selectedPost.post.item_ref?.title" class="linked-ref">关联：{{ selectedPost.post.item_ref.title }}</div>
        <div v-if="selectedPost.post.tags?.length" class="tag-row top-gap">
          <span v-for="tag in selectedPost.post.tags" :key="`d-${selectedPost.post.id}-${tag}`" class="tag-chip"># {{ tag }}</span>
        </div>
        <div class="detail-body top-gap" v-html="renderBbcode(selectedPost.post.body)"></div>
        <div class="post-action-row top-gap">
          <button class="icon-action-btn" :class="{ active: selectedPost.post.liked_by_me }" @click="toggleLike(selectedPost.post)">
            <span>👍</span>
            <span>{{ selectedPost.post.like_count || 0 }}</span>
          </button>
          <button class="more-btn" @click.stop="togglePostMenu(selectedPost.post.id)" aria-label="帖子更多操作">⋯</button>
          <div v-if="isPostMenuOpen(selectedPost.post.id)" class="post-menu detail" @click.stop>
            <template v-if="isAdmin">
              <button
                class="post-menu-btn"
                @click="updatePostAdmin(selectedPost.post, { pinned: !selectedPost.post.pinned }, selectedPost.post.pinned ? '已取消置顶' : '已设为置顶')"
              >
                {{ selectedPost.post.pinned ? '取消置顶' : '设为置顶' }}
              </button>
              <button
                class="post-menu-btn"
                @click="updatePostAdmin(selectedPost.post, { featured: !selectedPost.post.featured }, selectedPost.post.featured ? '已取消精选' : '已设为精选')"
              >
                {{ selectedPost.post.featured ? '取消精选' : '设为精选' }}
              </button>
              <button
                class="post-menu-btn warn"
                @click="updatePostAdmin(selectedPost.post, { locked: !selectedPost.post.locked }, selectedPost.post.locked ? '已解除锁帖' : '已锁定帖子')"
              >
                {{ selectedPost.post.locked ? '解除锁帖' : '锁帖' }}
              </button>
            </template>
            <template v-else>
              <button class="post-menu-btn" @click="toggleFavorite(selectedPost.post)">
                {{ selectedPost.post.favorited_by_me ? '取消收藏' : '收藏帖子' }}
              </button>
              <button class="post-menu-btn warn" @click="openReportDialog('post', selectedPost.post.id)">举报帖子</button>
            </template>
          </div>
        </div>
      </article>
      <section class="comment-panel top-gap">
        <div class="comment-head">
          <div class="mini-title">评论区</div>
          <span class="minor-text">{{ publishedCommentCount }} 条评论</span>
        </div>

        <div class="comment-list top-gap">
          <article
            v-for="comment in displayComments"
            :key="comment.id"
            :class="['comment-row', { 'menu-open': isCommentMenuOpen(comment.id) }]"
            :style="{ marginLeft: `${Math.min(comment.depth, 1) * 20}px` }"
          >
            <div class="comment-meta">
              <div class="comment-meta-main">
                <button class="author-link" @click="openUserProfile(comment.author.id)">
                  {{ comment.author.display_name }} · ID {{ comment.author.id }}
                </button>
                <span class="floor-tag">#{{ comment.floor_label }}</span>
                <span v-if="comment.parent_id && parentCommentName(comment.parent_id)" class="reply-meta">
                  回复 @{{ parentCommentName(comment.parent_id) }}
                </span>
              </div>
              <div class="comment-meta-right">
                <span class="minor-text">{{ formatTime(comment.created_at) }}</span>
                <span v-if="comment.updated_at" class="minor-text">已编辑</span>
                <button
                  v-if="canOpenCommentMenu(comment)"
                  class="more-btn"
                  @click.stop="toggleCommentMenu(comment.id)"
                  aria-label="更多操作"
                >
                  ⋯
                </button>
              </div>
            </div>

            <div class="comment-body" :class="{ deleted: comment.status !== 'published' }" v-html="renderBbcode(comment.body)"></div>

            <div v-if="editingCommentId === comment.id" class="edit-box top-gap">
              <textarea v-model="editingCommentBody" class="editor" rows="3"></textarea>
              <div class="row top-gap">
                <button class="primary-btn" :disabled="commenting" @click="saveCommentEdit(comment)">保存修改</button>
                <button class="ghost-btn" @click="cancelCommentEdit">取消</button>
              </div>
            </div>

            <div v-else-if="comment.status === 'published'" class="comment-actions-left">
              <button
                class="icon-action-btn small"
                :class="{ active: comment.my_vote === 1 }"
                @click="voteComment(comment, comment.my_vote === 1 ? 0 : 1)"
              >
                <span>👍</span>
                <span>{{ comment.upvote_count || 0 }}</span>
              </button>
              <button
                class="icon-action-btn small"
                :class="{ active: comment.my_vote === -1 }"
                @click="voteComment(comment, comment.my_vote === -1 ? 0 : -1)"
              >
                <span>👎</span>
                <span>{{ comment.downvote_count || 0 }}</span>
              </button>
              <button class="icon-action-btn small" @click="setReplyTarget(comment)"><span>↩</span><span>回复</span></button>
            </div>
            <div
              v-if="isCommentMenuOpen(comment.id) && comment.status === 'published'"
              class="comment-menu"
              @click.stop
            >
              <button v-if="canEditComment(comment)" class="comment-menu-btn" @click="startCommentEdit(comment)">修改</button>
              <button v-if="canDeleteComment(comment)" class="comment-menu-btn warn" @click="deleteComment(comment)">删除</button>
              <button v-if="!isAdmin" class="comment-menu-btn warn" @click="openReportDialog('comment', comment.id)">举报</button>
            </div>
          </article>
          <div v-if="!displayComments.length" class="empty-note">还没有评论，来抢沙发吧。</div>
        </div>

        <div class="editor-wrap top-gap">
          <div class="bb-toolbar">
            <button v-for="tool in bbcodeTools" :key="tool.key" class="bb-btn" :title="tool.title" @click="applyBbcodeTool(tool)">
              {{ tool.label }}
            </button>
          </div>
          <div v-if="replyTarget" class="replying-bar">
            <span>正在回复 @{{ replyTarget.author.display_name }}（#{{ replyTarget.floor_label || '-' }}）</span>
            <button class="ghost-btn small" @click="clearReplyTarget">取消</button>
          </div>
          <textarea
            ref="commentEditorRef"
            v-model="commentBody"
            class="editor"
            rows="5"
            :placeholder="selectedPost.post.locked ? '当前帖子已锁定，无法评论' : '写下你的评论（支持 BBCode）'"
            :disabled="selectedPost.post.locked"
            @keydown.ctrl.enter.prevent="submitComment"
            @keydown.meta.enter.prevent="submitComment"
          ></textarea>
          <div class="editor-foot top-gap">
            <span class="minor-text">支持 BBCode / 图床链接，按 Ctrl + Enter 发表</span>
            <button class="primary-btn" :disabled="commenting || selectedPost.post.locked" @click="submitComment">{{ commenting ? '提交中...' : '发表评论' }}</button>
          </div>
        </div>
      </section>
    </section>

    <section v-else class="surface-card block">
      <div class="empty-note">帖子详情加载中...</div>
    </section>

    <div v-if="reportDialog.visible" class="report-mask" @click.self="closeReportDialog">
      <div class="surface-card report-dialog">
        <div class="section-kicker muted">内容举报</div>
        <h4>{{ reportDialog.type === 'comment' ? '举报评论' : '举报帖子' }}</h4>
        <div class="report-grid top-gap">
          <label v-for="option in reportReasonOptions" :key="option.value" class="report-option">
            <input v-model="reportDialog.reason" type="radio" :value="option.value" />
            <span>{{ option.label }}</span>
          </label>
        </div>
        <label class="field top-gap">
          <span>补充说明（选填）</span>
          <textarea
            v-model="reportDialog.detail"
            rows="3"
            maxlength="500"
            placeholder="可补充具体上下文、触发时间或截图说明"
          ></textarea>
        </label>
        <div class="row top-gap">
          <button class="primary-btn" :disabled="reportDialog.submitting" @click="submitReport">
            {{ reportDialog.submitting ? '提交中...' : '提交举报' }}
          </button>
          <button class="ghost-btn" :disabled="reportDialog.submitting" @click="closeReportDialog">取消</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const props = defineProps({
  apiBase: { type: String, required: true },
  authToken: { type: String, default: '' },
  currentUser: { type: Object, default: null }
})

const emit = defineEmits(['auth-required'])

const overview = ref({ categories: [], featured: [], stats: {}, seed_accounts: {} })
const posts = ref([])
const selectedPost = ref(null)
const loadingPosts = ref(false)
const posting = ref(false)
const commenting = ref(false)
const categoryFilter = ref('')
const sortMode = ref('latest')
const searchKeyword = ref('')
const composerOpen = ref(false)
const commentBody = ref('')
const replyTarget = ref(null)
const routePostId = ref(null)
const commentEditorRef = ref(null)
const editingCommentId = ref(0)
const editingCommentBody = ref('')
const openedCommentMenuId = ref(0)
const openedPostMenuId = ref(0)
const reportDialog = ref({
  visible: false,
  type: 'post',
  targetId: 0,
  reason: 'abuse',
  detail: '',
  submitting: false
})

const composer = ref({
  title: '',
  category: 'paper',
  tags: '',
  body: ''
})

const bbcodeTools = [
  { key: 'bold', label: 'B', title: '粗体' },
  { key: 'italic', label: 'I', title: '斜体' },
  { key: 'underline', label: 'U', title: '下划线' },
  { key: 'strike', label: 'S', title: '删除线' },
  { key: 'quote', label: '“”', title: '引用' },
  { key: 'code', label: '</>', title: '代码块' },
  { key: 'center', label: '≡', title: '居中' },
  { key: 'link', label: '🔗', title: '插入链接' },
  { key: 'image', label: '▣', title: '插入图片' }
]
const reportReasonOptions = [
  { value: 'abuse', label: '辱骂 / 人身攻击' },
  { value: 'flood', label: '刷屏 / 无关内容' },
  { value: 'spoiler', label: '剧透未标注' },
  { value: 'misleading', label: '不实信息 / 误导结论' },
  { value: 'ad', label: '广告 / 引流' },
  { value: 'illegal', label: '违法或违规内容' },
  { value: 'other', label: '其他' }
]

const isDetailRoute = computed(() => Number.isInteger(routePostId.value) && routePostId.value > 0)
const isAdmin = computed(() => props.currentUser?.role === 'admin')
const authHeaders = () => (props.authToken ? { Authorization: `Bearer ${props.authToken}` } : {})
const publishedCommentCount = computed(() =>
  (selectedPost.value?.comments || []).filter((row) => String(row.status || 'published') === 'published').length
)
const commentById = computed(() => {
  const map = new Map()
  for (const row of selectedPost.value?.comments || []) {
    map.set(Number(row.id), row)
  }
  return map
})

const displayComments = computed(() => {
  const rows = (selectedPost.value?.comments || []).map((row, idx) => ({ ...row, floor: Number(row.floor || idx + 1) }))
  const byId = new Map()
  rows.forEach((row) => byId.set(Number(row.id || 0), row))
  const rootMap = new Map()
  const replyBuckets = new Map()
  const roots = []

  const findRootId = (row) => {
    let current = row
    const visited = new Set()
    while (current && Number(current.parent_id || 0) > 0) {
      const parentId = Number(current.parent_id || 0)
      if (visited.has(parentId)) break
      visited.add(parentId)
      const parent = byId.get(parentId)
      if (!parent) break
      current = parent
    }
    return Number(current?.id || row.id || 0)
  }

  for (const row of rows) {
    const rowId = Number(row.id || 0)
    if (!rowId) continue
    const rootId = findRootId(row)
    rootMap.set(rowId, rootId)
    if (rowId === rootId) {
      roots.push(row)
      if (!replyBuckets.has(rootId)) replyBuckets.set(rootId, [])
      continue
    }
    if (!replyBuckets.has(rootId)) replyBuckets.set(rootId, [])
    replyBuckets.get(rootId).push(row)
  }

  const byFloor = (a, b) => Number(a.floor || 0) - Number(b.floor || 0)
  roots.sort(byFloor)
  for (const arr of replyBuckets.values()) arr.sort(byFloor)
  const out = []

  roots.forEach((root, index) => {
    const rootFloor = Number(root.floor || index + 1)
    const rootLabel = String(rootFloor > 0 ? rootFloor : index + 1)
    out.push({ ...root, depth: 0, floor_label: rootLabel })
    const replies = replyBuckets.get(Number(root.id || 0)) || []
    replies.forEach((reply, replyIdx) => {
      out.push({
        ...reply,
        depth: 1,
        floor_label: `${rootLabel}-${replyIdx + 1}`,
        root_id: Number(rootMap.get(Number(reply.id || 0)) || root.id || 0)
      })
    })
  })
  return out
})

function requestAuth() { emit('auth-required') }
function formatTime(value) {
  if (!value) return '--'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('zh-CN', { hour12: false })
}
function parseRouteFromHash() {
  const hash = String(window.location.hash || '').trim()
  if (!hash.startsWith('#/forum')) { routePostId.value = null; return }
  const match = hash.match(/^#\/forum(?:\/post\/(\d+))?$/i)
  if (!match) { routePostId.value = null; return }
  const postId = Number(match[1] || 0)
  routePostId.value = Number.isFinite(postId) && postId > 0 ? postId : null
}
function backToList() { window.location.hash = '#/forum' }
function goPost(postId) {
  const targetId = Number(postId || 0)
  if (!targetId) return
  window.location.hash = `#/forum/post/${targetId}`
  if (routePostId.value === targetId) loadPostDetail(targetId)
}
function openUserProfile(userId) {
  const uid = Number(userId || 0)
  if (!uid) return
  window.location.hash = `#/user/${uid}`
}
function parentCommentName(parentId) { return commentById.value.get(Number(parentId || 0))?.author?.display_name || '' }
function buildReplyQuote(comment) {
  if (!comment) return ''
  const author = String(comment?.author?.display_name || '用户').trim()
  const floor = String(comment?.floor_label || '-').trim()
  const raw = String(comment?.body || '')
  const plain = raw
    .replace(/\[[^\]]+\]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 180)
  const quoteText = plain || '...'
  return `[quote]回复 @${author}（#${floor}）: ${quoteText}[/quote]\n`
}
function setReplyTarget(comment) {
  replyTarget.value = comment || null
  const quote = buildReplyQuote(comment)
  if (quote) {
    const current = String(commentBody.value || '')
    const alreadyQuoted = current.includes(quote)
    if (!alreadyQuoted) {
      commentBody.value = current.trim() ? `${quote}\n${current}` : `${quote}\n`
    }
  }
  nextTick(() => commentEditorRef.value?.focus?.())
}
function clearReplyTarget() { replyTarget.value = null }
function toggleComposer() { if (!props.currentUser) return requestAuth(); composerOpen.value = !composerOpen.value }
function changeCategory(slug) { categoryFilter.value = slug; loadPosts() }
function changeSort(mode) { sortMode.value = mode; loadPosts() }
function togglePostMenu(postId) {
  const id = Number(postId || 0)
  if (!id) return
  openedPostMenuId.value = openedPostMenuId.value === id ? 0 : id
}
function isPostMenuOpen(postId) {
  return Number(openedPostMenuId.value || 0) === Number(postId || 0)
}
function closePostMenu() {
  openedPostMenuId.value = 0
}
function canOpenCommentMenu(comment) {
  if (!props.currentUser) return false
  return comment?.status === 'published'
}
function toggleCommentMenu(commentId) {
  const id = Number(commentId || 0)
  openedCommentMenuId.value = openedCommentMenuId.value === id ? 0 : id
}
function isCommentMenuOpen(commentId) {
  return Number(openedCommentMenuId.value || 0) === Number(commentId || 0)
}
function closeCommentMenu() {
  openedCommentMenuId.value = 0
}
function handleWindowClick() {
  closePostMenu()
  closeCommentMenu()
}
function canEditComment(comment) {
  if (!props.currentUser) return false
  if (isAdmin.value) return false
  return Number(comment?.author?.id || 0) === Number(props.currentUser.id || 0) && comment.status === 'published'
}
function canDeleteComment(comment) {
  if (!props.currentUser || comment.status !== 'published') return false
  if (isAdmin.value) return true
  return Number(comment?.author?.id || 0) === Number(props.currentUser.id || 0)
}
function startCommentEdit(comment) {
  closeCommentMenu()
  editingCommentId.value = Number(comment?.id || 0)
  editingCommentBody.value = String(comment?.body || '')
}
function cancelCommentEdit() { editingCommentId.value = 0; editingCommentBody.value = '' }

function escapeHtml(text) {
  return String(text || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;')
}
function safeUrl(raw) {
  try {
    const url = new URL(String(raw || '').trim())
    if (!['http:', 'https:'].includes(url.protocol)) return ''
    return url.href
  } catch { return '' }
}
function safeColor(raw) {
  const color = String(raw || '').trim()
  if (/^#[0-9a-fA-F]{3,8}$/.test(color)) return color
  if (/^[a-zA-Z]{3,20}$/.test(color)) return color
  return '#385983'
}
function renderBbcode(input) {
  let html = escapeHtml(input)
  html = html.replace(/\[b\]([\s\S]*?)\[\/b\]/gi, '<strong>$1</strong>')
  html = html.replace(/\[i\]([\s\S]*?)\[\/i\]/gi, '<em>$1</em>')
  html = html.replace(/\[u\]([\s\S]*?)\[\/u\]/gi, '<u>$1</u>')
  html = html.replace(/\[s\]([\s\S]*?)\[\/s\]/gi, '<s>$1</s>')
  html = html.replace(/\[quote\]([\s\S]*?)\[\/quote\]/gi, '<blockquote>$1</blockquote>')
  html = html.replace(/\[code\]([\s\S]*?)\[\/code\]/gi, '<pre class="bb-code">$1</pre>')
  html = html.replace(/\[center\]([\s\S]*?)\[\/center\]/gi, '<div class="bb-center">$1</div>')
  html = html.replace(/\[color=([^\]]+)\]([\s\S]*?)\[\/color\]/gi, (_m, color, text) => `<span style="color:${safeColor(color)}">${text}</span>`)
  html = html.replace(/\[url=([^\]]+)\]([\s\S]*?)\[\/url\]/gi, (_m, url, label) => {
    const link = safeUrl(url)
    if (!link) return label
    return `<a href="${link}" target="_blank" rel="noreferrer">${label}</a>`
  })
  html = html.replace(/\[img\]([\s\S]*?)\[\/img\]/gi, (_m, url) => {
    const link = safeUrl(url)
    if (!link) return ''
    return `<img class="bb-image" src="${link}" alt="image" />`
  })
  return html.replace(/\r?\n/g, '<br>')
}

function wrapBbcode(openTag, closeTag, fallbackText = '文本') {
  const textarea = commentEditorRef.value
  const current = String(commentBody.value || '')
  if (!textarea) { commentBody.value = `${current}${openTag}${fallbackText}${closeTag}`; return }
  const start = textarea.selectionStart ?? current.length
  const end = textarea.selectionEnd ?? current.length
  const selected = current.slice(start, end)
  const content = selected || fallbackText
  commentBody.value = `${current.slice(0, start)}${openTag}${content}${closeTag}${current.slice(end)}`
  nextTick(() => {
    textarea.focus()
    const cursor = start + openTag.length + content.length + closeTag.length
    textarea.setSelectionRange(cursor, cursor)
  })
}

async function applyBbcodeTool(tool) {
  const key = String(tool?.key || '')
  if (key === 'bold') return wrapBbcode('[b]', '[/b]')
  if (key === 'italic') return wrapBbcode('[i]', '[/i]')
  if (key === 'underline') return wrapBbcode('[u]', '[/u]')
  if (key === 'strike') return wrapBbcode('[s]', '[/s]')
  if (key === 'quote') return wrapBbcode('[quote]', '[/quote]')
  if (key === 'code') return wrapBbcode('[code]', '[/code]', 'code')
  if (key === 'center') return wrapBbcode('[center]', '[/center]')
  if (key === 'link') {
    let link = ''
    try {
      const res = await ElMessageBox.prompt('输入链接地址（http/https）', '插入链接', { confirmButtonText: '确定', cancelButtonText: '取消', inputPlaceholder: 'https://' })
      link = safeUrl(res.value)
    } catch { return }
    if (!link) return ElMessage.warning('链接格式无效')
    return wrapBbcode(`[url=${link}]`, '[/url]', '链接文字')
  }
  if (key === 'image') {
    let link = ''
    try {
      const res = await ElMessageBox.prompt('输入图床图片地址（http/https）', '插入图片', { confirmButtonText: '确定', cancelButtonText: '取消', inputPlaceholder: 'https://example.com/image.jpg' })
      link = safeUrl(res.value)
    } catch { return }
    if (!link) return ElMessage.warning('图片地址无效')
    wrapBbcode('[img]', '[/img]', link)
  }
}
async function loadOverview() {
  const res = await axios.get(`${props.apiBase}/forum/overview`)
  overview.value = res.data || { categories: [], featured: [], stats: {}, seed_accounts: {} }
  if (!composer.value.category && overview.value.categories?.length) composer.value.category = overview.value.categories[0].slug
}

async function loadPosts() {
  loadingPosts.value = true
  try {
    const res = await axios.get(`${props.apiBase}/forum/posts`, {
      params: { category: categoryFilter.value, sort: sortMode.value, q: searchKeyword.value, page_size: 12 },
      headers: authHeaders()
    })
    posts.value = res.data?.items || []
  } catch {
    ElMessage.error('帖子列表加载失败')
  } finally {
    loadingPosts.value = false
  }
}

async function loadPostDetail(postId) {
  const targetId = Number(postId || 0)
  if (!targetId) return
  try {
    const res = await axios.get(`${props.apiBase}/forum/posts/${targetId}`, { headers: authHeaders() })
    selectedPost.value = res.data
    commentBody.value = ''
    replyTarget.value = null
    closePostMenu()
    closeCommentMenu()
    closeReportDialog()
    cancelCommentEdit()
    await loadPosts()
  } catch {
    ElMessage.error('帖子详情加载失败')
  }
}

async function submitPost() {
  if (!props.currentUser) return requestAuth()
  posting.value = true
  try {
    const res = await axios.post(`${props.apiBase}/forum/posts`, { ...composer.value, tags: composer.value.tags }, { headers: authHeaders() })
    const created = Number(res.data?.post?.id || res.data?.id || 0)
    const status = String(res.data?.post?.status || res.data?.status || '').toLowerCase()
    composerOpen.value = false
    composer.value = { title: '', category: composer.value.category || 'paper', tags: '', body: '' }
    await loadOverview()
    await loadPosts()
    if (created && status === 'published') {
      goPost(created)
      ElMessage.success('帖子已发布')
    } else {
      ElMessage.success('帖子已提交，等待管理员审核后展示')
    }
  } catch (err) {
    const code = String(err?.response?.data?.message || err?.message || '').trim().toLowerCase()
    if (code === 'title_too_short') {
      ElMessage.error('发帖失败：标题至少 2 个字')
      return
    }
    if (code === 'body_too_short') {
      ElMessage.error('发帖失败：正文至少 2 个字')
      return
    }
    if (code === 'category_not_found') {
      ElMessage.error('发帖失败：分类不存在，请刷新页面后重试')
      return
    }
    if (code === 'user_muted' || code === 'user_suspended') {
      ElMessage.error('账号受限，暂时无法发帖')
      return
    }
    ElMessage.error('发帖失败，请稍后重试')
  } finally {
    posting.value = false
  }
}

async function submitComment() {
  if (!props.currentUser) return requestAuth()
  if (!selectedPost.value?.post?.id) return
  const body = String(commentBody.value || '').trim()
  if (body.length < 2) return ElMessage.warning('评论至少 2 个字')
  commenting.value = true
  try {
    const res = await axios.post(
      `${props.apiBase}/forum/posts/${selectedPost.value.post.id}/comments`,
      { body, parent_id: replyTarget.value?.id || null },
      { headers: authHeaders() }
    )
    selectedPost.value = res.data
    commentBody.value = ''
    replyTarget.value = null
    await loadPosts()
    ElMessage.success('评论已发布')
  } catch (err) {
    const code = String(err?.response?.data?.message || err?.message || '').trim().toLowerCase()
    if (code === 'user_muted' || code === 'user_suspended') {
      ElMessage.error('账号受限，暂时无法评论')
      return
    }
    ElMessage.error('评论提交失败')
  } finally {
    commenting.value = false
  }
}

async function saveCommentEdit(comment) {
  if (!props.currentUser) return requestAuth()
  closeCommentMenu()
  const body = String(editingCommentBody.value || '').trim()
  if (body.length < 2) return ElMessage.warning('评论至少 2 个字')
  commenting.value = true
  try {
    const res = await axios.post(`${props.apiBase}/forum/comments/${comment.id}/update`, { body }, { headers: authHeaders() })
    selectedPost.value = res.data
    cancelCommentEdit()
    ElMessage.success('评论已更新')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '评论修改失败')
  } finally {
    commenting.value = false
  }
}

async function deleteComment(comment) {
  if (!props.currentUser) return requestAuth()
  closeCommentMenu()
  try {
    await ElMessageBox.confirm('确认删除这条评论吗？删除后会保留楼层位置用于追溯。', '删除确认', {
      confirmButtonText: '确认删除', cancelButtonText: '取消', type: 'warning'
    })
  } catch { return }
  commenting.value = true
  try {
    const res = await axios.post(`${props.apiBase}/forum/comments/${comment.id}/delete`, {}, { headers: authHeaders() })
    selectedPost.value = res.data
    cancelCommentEdit()
    ElMessage.success('评论已删除')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '评论删除失败')
  } finally {
    commenting.value = false
  }
}

async function voteComment(comment, vote) {
  if (!props.currentUser) return requestAuth()
  try {
    const res = await axios.post(`${props.apiBase}/forum/comments/${comment.id}/vote`, { vote }, { headers: authHeaders() })
    const upvoteCount = Number(res.data?.upvote_count || 0)
    const downvoteCount = Number(res.data?.downvote_count || 0)
    const myVote = Number(res.data?.my_vote || 0)
    if (!selectedPost.value) return
    selectedPost.value = {
      ...selectedPost.value,
      comments: (selectedPost.value.comments || []).map((row) => row.id === comment.id ? { ...row, upvote_count: upvoteCount, downvote_count: downvoteCount, my_vote: myVote } : row)
    }
  } catch {
    ElMessage.error('评论投票失败')
  }
}

async function toggleLike(post) {
  if (!props.currentUser) return requestAuth()
  try {
    const res = await axios.post(`${props.apiBase}/forum/posts/${post.id}/like`, {}, { headers: authHeaders() })
    const liked = Boolean(res.data?.liked)
    const likeCount = Number(res.data?.like_count || 0)
    posts.value = posts.value.map((item) => item.id === post.id ? { ...item, liked_by_me: liked, like_count: likeCount } : item)
    if (selectedPost.value?.post?.id === post.id) {
      selectedPost.value = { ...selectedPost.value, post: { ...selectedPost.value.post, liked_by_me: liked, like_count: likeCount } }
    }
  } catch {
    ElMessage.error('点赞操作失败')
  }
}

async function toggleFavorite(post) {
  if (!props.currentUser) return requestAuth()
  closePostMenu()
  try {
    const res = await axios.post(`${props.apiBase}/forum/posts/${post.id}/favorite`, {}, { headers: authHeaders() })
    const favorited = Boolean(res.data?.favorited)
    const favoriteCount = Number(res.data?.favorite_count || 0)
    posts.value = posts.value.map((item) => item.id === post.id ? { ...item, favorited_by_me: favorited, favorite_count: favoriteCount } : item)
    if (selectedPost.value?.post?.id === post.id) {
      selectedPost.value = {
        ...selectedPost.value,
        post: { ...selectedPost.value.post, favorited_by_me: favorited, favorite_count: favoriteCount }
      }
    }
    ElMessage.success(favorited ? '已加入收藏' : '已取消收藏')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '收藏操作失败')
  }
}

function syncPostState(updatedPost, updatedComments = null) {
  if (!updatedPost || !Number(updatedPost.id || 0)) return
  posts.value = posts.value.map((item) => {
    if (Number(item.id || 0) !== Number(updatedPost.id || 0)) return item
    return { ...item, ...updatedPost }
  })
  if (selectedPost.value?.post?.id === updatedPost.id) {
    const nextComments = Array.isArray(updatedComments) ? updatedComments : selectedPost.value.comments || []
    selectedPost.value = {
      ...selectedPost.value,
      post: { ...selectedPost.value.post, ...updatedPost },
      comments: nextComments,
    }
  }
}

async function updatePostAdmin(post, payload, successMessage = '帖子状态已更新') {
  if (!isAdmin.value || !props.currentUser) return requestAuth()
  const postId = Number(post?.id || 0)
  if (!postId) return
  closePostMenu()
  try {
    const res = await axios.post(`${props.apiBase}/admin/posts/${postId}/update`, payload, { headers: authHeaders() })
    const updatedPost = res.data?.post
    syncPostState(updatedPost, res.data?.comments)
    await loadPosts()
    ElMessage.success(successMessage)
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '管理员操作失败')
  }
}

function openReportDialog(type, targetId) {
  if (!props.currentUser) return requestAuth()
  const tid = Number(targetId || 0)
  if (!tid) return
  closePostMenu()
  closeCommentMenu()
  reportDialog.value = {
    visible: true,
    type: String(type || 'post') === 'comment' ? 'comment' : 'post',
    targetId: tid,
    reason: 'abuse',
    detail: '',
    submitting: false
  }
}

function closeReportDialog() {
  reportDialog.value.visible = false
  reportDialog.value.submitting = false
}

async function submitReport() {
  if (!props.currentUser) return requestAuth()
  const type = reportDialog.value.type
  const targetId = Number(reportDialog.value.targetId || 0)
  const selected = reportReasonOptions.find((item) => item.value === reportDialog.value.reason) || reportReasonOptions[0]
  const reason = String(selected?.label || '').trim()
  const detail = String(reportDialog.value.detail || '').trim()
  if (!targetId || !reason) return
  if (reportDialog.value.reason === 'other' && detail.length < 2) {
    return ElMessage.warning('选择“其他”时，请补充至少 2 个字的说明')
  }
  reportDialog.value.submitting = true
  try {
    const endpoint = type === 'comment' ? `/forum/comments/${targetId}/report` : `/forum/posts/${targetId}/report`
    await axios.post(`${props.apiBase}${endpoint}`, { reason, detail }, { headers: authHeaders() })
    closeReportDialog()
    ElMessage.success('举报已提交，管理员已收到站内信')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '举报提交失败')
  } finally {
    reportDialog.value.submitting = false
  }
}

watch(() => routePostId.value, async (postId) => {
  if (postId) await loadPostDetail(postId)
  else {
    selectedPost.value = null
    commentBody.value = ''
    replyTarget.value = null
    closePostMenu()
    closeCommentMenu()
    closeReportDialog()
    cancelCommentEdit()
  }
})

watch(() => props.authToken, async () => {
  await loadPosts()
  if (routePostId.value) await loadPostDetail(routePostId.value)
})

onMounted(async () => {
  parseRouteFromHash()
  window.addEventListener('hashchange', parseRouteFromHash)
  window.addEventListener('click', handleWindowClick)
  await loadOverview()
  await loadPosts()
  if (routePostId.value) await loadPostDetail(routePostId.value)
})

onBeforeUnmount(() => {
  window.removeEventListener('hashchange', parseRouteFromHash)
  window.removeEventListener('click', handleWindowClick)
})
</script>

<style scoped>
.forum-shell { display: grid; gap: 12px; }
.surface-card {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(246, 249, 255, 0.94));
  border: 1px solid #d7e1ec;
  border-radius: 18px;
  box-shadow: 0 14px 34px rgba(67, 91, 130, 0.08);
}
.block { padding: 16px 18px; }
.hero {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(320px, 0.9fr);
  gap: 10px;
  padding: 12px 14px;
}
.hero-main h3, .section-head h4 { margin: 0; color: #233a57; }
.hero-main p { margin: 6px 0 0; color: #5f7594; line-height: 1.55; }
.section-kicker, .mini-title {
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #6d8fb9;
}
.section-kicker.muted { color: #7b8faa; }
.hero-side, .feed-list { display: grid; gap: 10px; }
.feed-list {
  position: relative;
  isolation: isolate;
}
.hero-side { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.stat-tile, .post-item {
  padding: 14px;
  border: 1px solid #dce5f0;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.84);
}
.stat-tile span, .minor-text, .item-meta { font-size: 13px; color: #607895; }
.stat-tile strong { display: block; margin-top: 4px; font-size: 20px; color: #233a57; }
.toolbar-row, .row, .search-row, .post-head, .post-foot, .section-head, .detail-meta, .comment-meta, .comment-meta-main, .comment-actions-left, .post-action-row {
  display: flex;
  align-items: center;
  gap: 10px;
}
.toolbar-row, .row.wrap, .tag-row { flex-wrap: wrap; }
.toolbar-row.compact, .search-row { margin-top: 10px; }
.filter-pill, .primary-btn, .ghost-btn {
  border: 0;
  border-radius: 999px;
  font-weight: 700;
  font-family: inherit;
  line-height: 1;
  cursor: pointer;
  text-decoration: none;
  transition: 0.18s ease;
}
.filter-pill {
  padding: 10px 14px;
  border: 1px solid #d8e2ee;
  background: rgba(255, 255, 255, 0.9);
  color: #58779f;
}
.filter-pill.active {
  color: #fff;
  border-color: transparent;
  background: linear-gradient(135deg, #7da1d0, #5a7fb0);
  box-shadow: 0 10px 18px rgba(90, 127, 176, 0.2);
}
.pill-count { margin-left: 6px; }
.search-input, .field input, .field select, .field textarea, .editor {
  width: 100%;
  max-width: 100%;
  box-sizing: border-box;
  padding: 11px 14px;
  font-size: 14px;
  color: #2d4667;
  background: rgba(255, 255, 255, 0.96);
  border: 1px solid #d5e0ec;
  border-radius: 14px;
  outline: none;
}
.search-input { flex: 1; }
.search-input:focus, .field input:focus, .field select:focus, .field textarea:focus, .editor:focus {
  border-color: #86a7cf;
  box-shadow: 0 0 0 3px rgba(129, 161, 201, 0.14);
}
.primary-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 40px;
  padding: 0 16px;
  color: #fff;
  background: linear-gradient(135deg, #6f93c2, #557caf);
  box-shadow: 0 12px 24px rgba(85, 124, 175, 0.22);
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
.ghost-btn.small { height: 32px; padding: 0 12px; font-size: 12px; }
.icon-action-btn {
  height: 34px;
  padding: 0 12px;
  border: 1px solid #d5e2f0;
  border-radius: 999px;
  background: #f4f8fd;
  color: #56789f;
  font-weight: 700;
  font-family: inherit;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
}
.icon-action-btn.small { height: 30px; font-size: 12px; padding: 0 10px; }
.icon-action-btn.active { color: #2f5f9f; background: #e8f1fb; border-color: #b7cce6; }
.icon-action-btn.warn { color: #ab5156; background: #fff3f3; border-color: #f0d1d3; }
.composer-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.field { display: grid; gap: 8px; }
.field span { font-size: 12px; font-weight: 700; color: #6781a2; }
.span-2 { grid-column: 1 / -1; }
.post-item { position: relative; cursor: pointer; transition: 0.18s ease; overflow: visible; z-index: 0; }
.post-item.menu-open { z-index: 28; }
.post-item:hover { transform: translateY(-1px); border-color: #aac0db; box-shadow: 0 12px 26px rgba(90, 116, 157, 0.12); }
.post-head, .post-foot, .section-head, .comment-meta { justify-content: space-between; }
.post-title { margin: 10px 0 0; font-size: 21px; color: #223a58; line-height: 1.35; }
.post-excerpt { margin: 10px 0 0; }
.post-excerpt, .detail-body, .comment-body { color: #405d80; line-height: 1.8; }
.category-pill, .status-pill, .tag-chip, .floor-tag { border-radius: 999px; font-weight: 700; white-space: nowrap; }
.category-pill {
  padding: 6px 10px;
  font-size: 12px;
  color: var(--accent, #5f83b8);
  background: color-mix(in srgb, var(--accent, #5f83b8) 12%, white);
}
.status-pill { padding: 5px 9px; font-size: 11px; color: #5478aa; background: #ebf2fb; }
.status-pill.alt { color: #7a5d2c; background: #fff3d8; }
.status-pill.muted { color: #6f7d93; background: #eef2f7; }
.tag-chip { padding: 5px 10px; font-size: 12px; color: #5c7ca5; background: #edf3fb; }
.detail-page { padding: 18px; }
.detail-header { display: flex; align-items: flex-start; gap: 10px; }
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
  flex: 0 0 auto;
}
.post-main { position: relative; padding: 16px 18px; border: 1px solid #cfdcec; border-radius: 14px; background: #ffffff; }
.detail-body { font-size: 18px; line-height: 1.86; }
.linked-ref { margin-top: 8px; font-size: 13px; color: #7287a2; }
.comment-panel { padding-top: 16px; border-top: 2px solid #bfcfe3; }
.comment-head { display: flex; align-items: center; justify-content: space-between; }
.comment-list { display: grid; }
.comment-row {
  position: relative;
  z-index: 0;
  padding: 12px 0;
  border-top: 1px solid #dfe8f4;
}
.comment-row.menu-open { z-index: 24; }
.comment-row:first-child { border-top: 0; padding-top: 0; }
.floor-tag { padding: 3px 8px; font-size: 11px; color: #577ca8; background: #edf3fb; }
.reply-meta { font-size: 12px; color: #7a8ea9; }
.comment-meta-right {
  display: inline-flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
}
.more-btn {
  width: 28px;
  height: 28px;
  border: 1px solid #d5e2f0;
  border-radius: 8px;
  background: #f4f8fd;
  color: #4f709c;
  font-size: 18px;
  font-family: inherit;
  line-height: 1;
  cursor: pointer;
}
.more-btn:hover { border-color: #aac2df; background: #e9f1fb; }
.comment-body { margin-top: 6px; font-size: 15px; word-break: break-word; }
.comment-body.deleted { color: #93a4ba; font-style: italic; }
.author-link { border: 0; padding: 0; background: transparent; color: #264d7f; font-weight: 700; font-family: inherit; cursor: pointer; }
.edit-box { padding: 8px 0; }
.comment-menu {
  position: absolute;
  right: 0;
  top: 34px;
  min-width: 118px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 6px;
  border: 1px solid #d5e2f0;
  border-radius: 10px;
  background: #ffffff;
  box-shadow: 0 10px 24px rgba(69, 97, 138, 0.16);
  z-index: 80;
}
.comment-menu-btn {
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: #4f709c;
  font-size: 12px;
  font-weight: 700;
  font-family: inherit;
  padding: 7px 10px;
  text-align: left;
  cursor: pointer;
}
.comment-menu-btn:hover { background: #f2f7fd; }
.comment-menu-btn.warn {
  color: #ab5156;
}
.comment-menu-btn.warn:hover {
  background: #fff1f1;
}
.post-foot-actions,
.post-action-row,
.comment-meta-right {
  position: relative;
  z-index: 2;
}

.post-foot-actions,
.post-action-row {
  justify-content: flex-end;
}

.post-menu {
  position: absolute;
  right: 0;
  top: 34px;
  min-width: 132px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 6px;
  border: 1px solid #d5e2f0;
  border-radius: 10px;
  background: #ffffff;
  box-shadow: 0 10px 24px rgba(69, 97, 138, 0.16);
  z-index: 90;
}

.post-menu.detail {
  right: 0;
  top: 36px;
}

.post-menu-btn {
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: #4f709c;
  font-size: 12px;
  font-weight: 700;
  font-family: inherit;
  padding: 7px 10px;
  text-align: left;
  cursor: pointer;
}

.post-menu-btn:hover { background: #f2f7fd; }

.post-menu-btn.warn { color: #ab5156; }

.post-menu-btn.warn:hover { background: #fff1f1; }

.bb-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 10px;
  padding: 10px;
  border: 1px solid #d7e3f1;
  border-radius: 14px;
  background: #f6f9fe;
}
.bb-btn {
  height: 42px;
  min-width: 42px;
  padding: 0 12px;
  border: 1px solid #d3dfed;
  border-radius: 12px;
  background: #ffffff;
  color: #4f709c;
  font-weight: 700;
  font-size: 19px;
  font-family: inherit;
  cursor: pointer;
}
.bb-btn:hover { border-color: #8eadd2; background: #edf4fc; }
.replying-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 8px;
  padding: 8px 10px;
  border: 1px solid #d7e3f1;
  border-radius: 12px;
  background: #f5f9ff;
  color: #5f7695;
}
.editor-wrap { overflow: hidden; }
.editor { display: block; min-height: 124px; resize: vertical; }
.editor-foot { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.empty-note {
  padding: 18px;
  text-align: center;
  color: #7588a3;
  border: 1px dashed #d2dceb;
  border-radius: 16px;
  background: rgba(250, 252, 255, 0.8);
}
.top-gap { margin-top: 12px; }
.report-mask {
  position: fixed;
  inset: 0;
  background: rgba(20, 37, 59, 0.3);
  z-index: 40;
  display: grid;
  place-items: center;
  padding: 16px;
}

.report-dialog {
  width: min(760px, 100%);
  padding: 16px;
}

.report-dialog h4 {
  margin: 6px 0 0;
  color: #223a58;
}

.report-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}

.report-option {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border: 1px solid #d9e4f2;
  border-radius: 12px;
  color: #466280;
  background: #f7faff;
}

.report-option input {
  width: 15px;
  height: 15px;
}
:deep(blockquote) {
  margin: 8px 0;
  padding: 8px 12px;
  border-left: 3px solid #aac0db;
  background: #f4f8fd;
}
:deep(.bb-image) { display: block; max-width: min(640px, 100%); border-radius: 10px; margin: 8px 0; }
:deep(.bb-code) {
  margin: 8px 0;
  padding: 10px 12px;
  border-radius: 10px;
  background: #f1f4f8;
  color: #405774;
  white-space: pre-wrap;
  font-family: Consolas, Monaco, monospace;
  font-size: 13px;
}
:deep(.bb-center) { text-align: center; }

@media (max-width: 1280px) {
  .hero { grid-template-columns: 1fr; }
}

@media (max-width: 900px) {
  .block, .hero { padding: 14px; }
  .hero-side, .composer-grid { grid-template-columns: 1fr; }
  .search-row, .post-head, .post-foot, .section-head, .editor-foot, .comment-head, .comment-meta, .comment-meta-main, .comment-meta-right {
    flex-direction: column;
    align-items: stretch;
  }
  .comment-menu {
    right: 0;
    top: 38px;
    min-width: 106px;
  }
  .post-menu {
    right: 0;
    top: 38px;
    min-width: 116px;
  }
  .report-grid {
    grid-template-columns: 1fr;
  }
  .post-title { font-size: 18px; }
  .detail-body { font-size: 15px; }
}
</style>
