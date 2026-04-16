<template>
  <div class="news-shell">
    <section v-if="!isDetailRoute" class="surface-card hero-compact">
      <div class="hero-top">
        <div>
          <div class="section-kicker">新闻</div>
          <h3>ACG 资讯流</h3>
        </div>
        <div class="hero-actions">
          <button class="ghost-btn" @click="sourceCardsCollapsed = !sourceCardsCollapsed">
            {{ sourceCardsCollapsed ? '展开新闻源卡片' : '折叠新闻源卡片' }}
          </button>
          <button class="primary-btn" :disabled="loading" @click="loadItems">
            {{ loading ? '加载中...' : '刷新当前列表' }}
          </button>
          <button v-if="isAdmin" class="ghost-btn" :disabled="refreshing" @click="refreshNews">
            {{ refreshing ? '采集中...' : '重新采集新闻' }}
          </button>
        </div>
      </div>

      <div class="stats-grid top-gap">
        <article class="stat-tile"><span>新闻源</span><strong>{{ overview.sources?.length || 0 }}</strong></article>
        <article class="stat-tile"><span>当前列表</span><strong>{{ items.length }}</strong></article>
        <article class="stat-tile"><span>已选来源</span><strong>{{ selectedSourceLabel }}</strong></article>
        <article class="stat-tile"><span>精选数</span><strong>{{ featuredCount }}</strong></article>
      </div>

      <div v-if="!sourceCardsCollapsed" class="source-summary-grid top-gap">
        <article
          v-for="source in overview.sources"
          :key="`source-${source.id}`"
          :class="['source-mini-card', { warn: source.last_error, active: isSourceSelected(source.name) }]"
          @click="toggleSource(source.name)"
        >
          <div class="source-mini-head">
            <div class="source-main-meta">
              <div class="source-name">{{ source.name }}</div>
              <span class="lang-pill">{{ sourceLangLabel(source) }}</span>
            </div>
            <span :class="['status-pill', source.last_error ? 'warn' : 'ok']">{{ source.last_error ? '异常' : '正常' }}</span>
          </div>
          <div class="minor-text">条目 {{ source.item_count || 0 }}</div>
          <div class="minor-text">{{ formatTime(source.last_success_at) }}</div>
        </article>
      </div>
    </section>

    <section v-if="!isDetailRoute" class="surface-card block">
      <div class="row filter-row">
        <span class="minor-text filter-label">精选筛选</span>
        <div class="filter-pill-group">
          <button :class="['ghost-btn', 'small', { active: !featuredOnly }]" @click="featuredOnly = false">全部新闻</button>
          <button :class="['ghost-btn', 'small', { active: featuredOnly }]" @click="featuredOnly = true">仅精选</button>
        </div>
      </div>
      <div class="search-row">
        <button class="ghost-btn small" title="清空来源筛选 = 取消来源限制，恢复全部来源" @click="clearSourceSelection">清空来源筛选</button>
        <input
          v-model="searchKeyword"
          class="search-input"
          placeholder="搜索新闻标题、摘要或标签"
          @keyup.enter="loadItems"
        />
        <button class="primary-btn" :disabled="loading" @click="loadItems">{{ loading ? '搜索中...' : '搜索新闻' }}</button>
      </div>
      <div class="minor-text top-gap">说明：清空来源筛选后，将恢复“全部来源”进行搜索。</div>
    </section>

    <section v-if="!isDetailRoute" class="surface-card block">
      <div class="section-head">
        <div>
          <div class="section-kicker muted">新闻列表</div>
          <h4>搜索结果</h4>
        </div>
        <div class="section-head-actions">
          <span class="minor-text">{{ selectedSources.length ? `已选 ${selectedSources.length} 个来源` : '全部来源' }}</span>
          <button
            class="ghost-btn small"
            :disabled="loading || listTranslationSwitching"
            @click="toggleListTranslation"
          >
            {{ listTranslateToggleText }}
          </button>
          <span
            v-if="listTranslating && listTranslationEnabled"
            class="loading-spinner"
            :title="listTranslatingHint"
            :aria-label="listTranslatingHint"
          ></span>
        </div>
      </div>

      <div class="news-grid top-gap">
        <article v-for="item in items" :key="item.id" class="news-card">
          <div class="news-head">
            <span class="source-badge">{{ item.source.name }} · {{ sourceLangLabel(item.source) }}</span>
            <button
              v-if="isAdmin"
              class="ghost-btn small action-btn"
              @click="toggleFeature(item)"
            >
              {{ item.featured ? '取消精选' : '设为精选' }}
            </button>
          </div>

          <div :class="['news-body', 'top-gap']">
            <img
              :class="['news-thumb', { 'placeholder-thumb': isPlaceholderThumb(getNewsThumb(item)) }]"
              :src="resolveImageSrc(getNewsThumb(item), item.url)"
              :alt="getListItemTitle(item)"
              @error="onImageError(getNewsThumb(item), item.url, $event)"
              loading="lazy"
            />
            <div class="news-main">
              <div class="news-title-row">
                <button class="news-title-btn" @click="openNewsDetail(item.id)">{{ getListItemTitle(item) }}</button>
                <span v-if="listShowTranslated && listTranslationEnabled && item.translated" class="translated-flag">{{ translatedFlagLabel(item) }}</span>
              </div>

              <div class="news-summary">{{ getListItemSummary(item) || '当前来源未返回摘要，可进入详情页查看更多内容。' }}</div>

              <div v-if="item.tags?.length" class="tag-row">
                <span v-for="tag in item.tags" :key="`${item.id}-${tag}`" class="tag-chip"># {{ tag }}</span>
              </div>

              <div class="news-foot minor-text top-gap">
                <span>{{ formatTime(item.published_at) }}</span>
                <span v-if="item.author"> ｜ {{ item.author }}</span>
                <span> ｜ 评论 {{ Number(item.comment_count || 0) }}</span>
              </div>
            </div>
          </div>
        </article>

        <div v-if="!items.length && !loading" class="empty-note">当前没有匹配的新闻条目</div>
      </div>
    </section>

    <section v-else-if="selectedItem" class="surface-card block detail-page">
      <div :class="['detail-layout', { solo: !showDetailAside }]">
        <aside v-if="showDetailAside" class="detail-waterfall">
          <section v-if="relatedSourceItems.length" class="aside-section">
            <div class="aside-title">同源新闻</div>
            <button
              v-for="item in relatedSourceItems"
              :key="`same-source-${selectedItem.id}-${item.id}`"
              class="related-news-card"
              @click="openNewsDetail(item.id)"
            >
              <img
                :class="['related-news-thumb', { 'placeholder-thumb': isPlaceholderThumb(getNewsThumb(item)) }]"
                :src="resolveImageSrc(getNewsThumb(item), item.url)"
                :alt="getListItemTitle(item)"
                @error="onImageError(getNewsThumb(item), item.url, $event)"
                loading="lazy"
              />
              <div class="related-news-meta">
                <div class="related-news-title">{{ getListItemTitle(item) }}</div>
                <div class="related-news-time">{{ formatTime(item.published_at) }}</div>
              </div>
            </button>
            <div v-if="relatedLoading" class="minor-text">同源新闻加载中...</div>
          </section>
        </aside>

        <div class="detail-main-column">
          <div class="detail-header">
            <div class="detail-main">
              <div class="detail-top-row">
                <div class="detail-top-left">
                  <button class="back-icon-btn" @click="backToList" aria-label="返回新闻列表">←</button>
                  <span class="source-badge">{{ selectedItem.source?.name || '--' }} · {{ sourceLangLabel(selectedItem.source) }}</span>
                </div>
                <div class="detail-actions">
                  <a class="ghost-btn small external-link" :href="selectedItem.url" target="_blank" rel="noreferrer">查看原页面</a>
                  <button
                    class="ghost-btn small"
                    :disabled="detailTranslationSwitching"
                    @click="toggleDetailTranslation"
                  >
                    {{ detailTranslateToggleText }}
                  </button>
                  <button
                    v-if="isAdmin"
                    class="ghost-btn small action-btn"
                    @click="toggleFeature(selectedItem)"
                  >
                    {{ selectedItem.featured ? '取消精选' : '设为精选' }}
                  </button>
                </div>
              </div>
              <h3 class="detail-title">{{ getDetailTitle(selectedItem) }}</h3>
              <div class="minor-text detail-meta-line">
                <span>{{ formatTime(selectedItem.published_at) }}</span>
                <span v-if="selectedItem.author"> ｜ {{ selectedItem.author }}</span>
              </div>
            </div>
          </div>
          <article class="detail-article top-gap">
          <div v-if="selectedItem.tags?.length" class="tag-row">
            <span v-for="tag in selectedItem.tags" :key="`d-${selectedItem.id}-${tag}`" class="tag-chip"># {{ tag }}</span>
          </div>

          <div v-if="detailCoverImage && !hasInlineImageBlock" class="article-media-block top-gap">
            <img
              class="article-cover"
              :src="resolveImageSrc(detailCoverImage, selectedItem.url)"
              :alt="getDetailTitle(selectedItem)"
              @error="onImageError(detailCoverImage, selectedItem.url, $event)"
              @click="openImageViewer(detailCoverImage, getDetailTitle(selectedItem))"
              loading="lazy"
            />
            <div class="article-media-divider" aria-hidden="true"></div>
          </div>

          <div class="detail-content top-gap">
            <template v-if="detailContentBlocks.length">
              <template v-for="(block, idx) in detailContentBlocks" :key="`b-${selectedItem.id}-${idx}`">
                <p
                  v-if="block.type === 'text'"
                  :class="['article-paragraph', { bullet: block.bullet }]"
                >
                  {{ formatParagraphByLang(block.text, detailTextLang) }}
                </p>
                <div v-else-if="block.type === 'image'" class="article-media-block">
                  <img
                    class="article-inline-image"
                    :src="resolveImageSrc(block.url, selectedItem.url)"
                    :alt="`${getDetailTitle(selectedItem)} 正文配图 ${idx + 1}`"
                    @error="onImageError(block.url, selectedItem.url, $event)"
                    @click="openImageViewer(block.url, `${getDetailTitle(selectedItem)} - 配图 ${idx + 1}`)"
                    loading="lazy"
                  />
                  <div class="article-media-divider" aria-hidden="true"></div>
                </div>
                <iframe
                  v-else-if="block.type === 'video_embed'"
                  class="article-video-frame"
                  :src="block.url"
                  frameborder="0"
                  allowfullscreen
                ></iframe>
                <iframe
                  v-else-if="block.type === 'social_embed'"
                  class="article-social-frame"
                  :src="block.url"
                  frameborder="0"
                  allowfullscreen
                ></iframe>
                <video
                  v-else-if="block.type === 'video_file'"
                  class="article-video-player"
                  :src="block.url"
                  controls
                  preload="metadata"
                ></video>
              </template>
            </template>
            <p v-else-if="!detailParagraphs.length">当前来源未返回正文内容。</p>
            <template v-else>
              <p
                v-for="(paragraph, idx) in detailParagraphs"
                :key="`p-${selectedItem.id}-${idx}`"
                :class="['article-paragraph', { bullet: paragraph.bullet }]"
              >
                {{ formatParagraphByLang(paragraph.text, detailTextLang) }}
              </p>
            </template>
          </div>
          </article>

          <section class="news-comments top-gap">
            <div class="comments-head">
              <div class="comments-title">评论区</div>
              <span class="minor-text">{{ commentsTotal }} 条评论</span>
            </div>

            <div class="comment-list top-gap">
              <article v-for="comment in newsComments" :key="`nc-${comment.id}`" class="comment-item">
                <div class="comment-meta">
                  <strong>{{ comment.author?.display_name || comment.author?.username || '用户' }}</strong>
                  <span class="minor-text">{{ formatTime(comment.created_at) }}</span>
                </div>
                <div class="comment-body">{{ comment.body }}</div>
              </article>
              <div v-if="commentsLoading" class="minor-text">评论加载中...</div>
              <div v-if="!newsComments.length && !commentsLoading" class="empty-note">当前新闻还没有评论</div>
            </div>

            <div class="comment-compose top-gap">
              <textarea
                v-model="commentDraft"
                rows="3"
                :placeholder="currentUser ? '写下你的看法（2-1600字）' : '登录后可发表评论'"
                :disabled="!currentUser || commentSending"
              ></textarea>
              <div class="row top-gap">
                <button class="primary-btn" :disabled="!currentUser || commentSending || !commentDraft.trim()" @click="submitComment">
                  {{ commentSending ? '发送中...' : '发表评论' }}
                </button>
                <button v-if="!currentUser" class="ghost-btn" @click="emit('auth-required')">去登录</button>
              </div>
            </div>
          </section>
        </div>
      </div>
    </section>

    <section v-else class="surface-card block">
      <div class="empty-note">新闻详情加载中...</div>
    </section>

    <div v-if="imageViewer.visible" class="image-viewer-mask" @click.self="closeImageViewer">
      <div class="image-viewer-panel">
        <div class="image-viewer-bar">
          <div class="image-viewer-title">{{ imageViewer.title || '图片预览' }}</div>
          <div class="image-viewer-actions">
            <button class="ghost-btn small" @click.stop="zoomOutImage">-</button>
            <button class="ghost-btn small" @click.stop="resetImageZoom">100%</button>
            <button class="ghost-btn small" @click.stop="zoomInImage">+</button>
            <button class="ghost-btn small" @click.stop="closeImageViewer">关闭</button>
          </div>
        </div>
        <div class="image-viewer-stage">
          <img
            class="image-viewer-image"
            :src="resolveImageSrc(imageViewer.url, selectedItem?.url || '')"
            :alt="imageViewer.title || '图片预览'"
            :style="{ transform: `scale(${imageViewer.scale})` }"
            @error="onImageError(imageViewer.url, selectedItem?.url || '', $event)"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const props = defineProps({
  apiBase: { type: String, required: true },
  authToken: { type: String, default: '' },
  currentUser: { type: Object, default: null },
  uiLang: { type: String, default: 'zh' }
})
const emit = defineEmits(['auth-required'])

const overview = ref({ sources: [], featured: [], strategy: {} })
const items = ref([])
const selectedItem = ref(null)
const loading = ref(false)
const refreshing = ref(false)
const selectedSources = ref([])
const sourceCardsCollapsed = ref(true)
const featuredOnly = ref(false)
const searchKeyword = ref('')
const routeNewsId = ref(null)
const listTranslating = ref(false)
const translationProvider = ref('none')
const translationConfigWarned = ref(false)
const listShowTranslated = ref(false)
const listTranslationSwitching = ref(false)
const detailViewMode = ref('raw')
const detailTranslationSwitching = ref(false)
const relatedSourceItems = ref([])
const relatedLoading = ref(false)
const newsComments = ref([])
const commentsTotal = ref(0)
const commentsLoading = ref(false)
const commentSending = ref(false)
const commentDraft = ref('')
const imageLoadMode = ref({})
const imageViewer = ref({
  visible: false,
  url: '',
  title: '',
  scale: 1
})
let sourceWatchTimer = 0
let detailLoadSeq = 0
const SUPPORTED_TRANSLATION_LANGS = new Set(['zh', 'ja', 'en'])
const LIST_TRANSLATE_LAZY_LIMIT = 24
const NEWS_TEXT = {
  zh: {
    translatedFlagPrefix: '已译',
    viewOriginal: '查看原文',
    translating: '翻译中...',
    switching: '切换中...',
    providerMissing: '翻译服务未配置，请先在后端配置腾讯翻译 API。',
    missingTranslation: (langLabel) => `当前未获取到${langLabel}翻译，已保持原文展示。`
  },
  en: {
    translatedFlagPrefix: 'Translated',
    viewOriginal: 'View Original',
    translating: 'Translating...',
    switching: 'Switching...',
    providerMissing: 'Translation service is not configured. Please configure Tencent translation on the backend.',
    missingTranslation: (langLabel) => `No ${langLabel} translation is available yet. Showing original text.`
  },
  ja: {
    translatedFlagPrefix: '翻訳済み',
    viewOriginal: '原文を見る',
    translating: '翻訳中...',
    switching: '切替中...',
    providerMissing: '翻訳サービスが未設定です。バックエンドで Tencent 翻訳を設定してください。',
    missingTranslation: (langLabel) => `${langLabel}翻訳を取得できないため、原文を表示します。`
  }
}
const LANG_LABELS = {
  zh: { zh: '中文', en: '英文', ja: '日文' },
  en: { zh: 'Chinese', en: 'English', ja: 'Japanese' },
  ja: { zh: '中国語', en: '英語', ja: '日本語' }
}

function normalizeUiLang(value) {
  const code = String(value || '').trim().toLowerCase()
  return SUPPORTED_TRANSLATION_LANGS.has(code) ? code : 'zh'
}

const isAdmin = computed(() => props.currentUser?.role === 'admin')
const featuredCount = computed(() => Number(overview.value?.featured?.length || 0))
const isDetailRoute = computed(() => Number.isInteger(routeNewsId.value) && routeNewsId.value > 0)
const authHeaders = () => (props.authToken ? { Authorization: `Bearer ${props.authToken}` } : {})
const listTargetLang = computed(() => normalizeUiLang(props.uiLang))
const currentUiLang = computed(() => normalizeUiLang(props.uiLang))
const listAutoTranslate = computed(() => listTargetLang.value !== 'zh')
const listTranslationEnabled = computed(() => SUPPORTED_TRANSLATION_LANGS.has(listTargetLang.value))
const currentNewsText = computed(() => NEWS_TEXT[currentUiLang.value] || NEWS_TEXT.zh)
const targetLangLabel = computed(() => (LANG_LABELS[currentUiLang.value] || LANG_LABELS.zh)[listTargetLang.value] || listTargetLang.value.toUpperCase())
const listTranslateToggleText = computed(() => {
  if (listTranslationSwitching.value) {
    return listShowTranslated.value ? currentNewsText.value.switching : currentNewsText.value.translating
  }
  if (listShowTranslated.value) return currentNewsText.value.viewOriginal
  if (currentUiLang.value === 'zh') return `翻译${targetLangLabel.value}`
  if (currentUiLang.value === 'ja') return `${targetLangLabel.value}に翻訳`
  return `Translate ${targetLangLabel.value}`
})
const detailTranslateToggleText = computed(() => {
  if (detailTranslationSwitching.value) {
    return detailUseTranslated.value ? currentNewsText.value.switching : currentNewsText.value.translating
  }
  if (detailUseTranslated.value) return currentNewsText.value.viewOriginal
  if (currentUiLang.value === 'zh') return `翻译${targetLangLabel.value}`
  if (currentUiLang.value === 'ja') return `${targetLangLabel.value}に翻訳`
  return `Translate ${targetLangLabel.value}`
})
const listTranslatingHint = computed(() => {
  if (currentUiLang.value === 'en') return `Preparing ${targetLangLabel.value} translation`
  if (currentUiLang.value === 'ja') return `${targetLangLabel.value}翻訳を準備中`
  return `正在准备${targetLangLabel.value}翻译`
})
const selectedSourceLabel = computed(() => {
  const count = Number(selectedSources.value.length || 0)
  if (!count) {
    if (currentUiLang.value === 'en') return 'All'
    if (currentUiLang.value === 'ja') return 'すべて'
    return '全部'
  }
  if (currentUiLang.value === 'en') return `${count} selected`
  if (currentUiLang.value === 'ja') return `${count}件`
  return `${count} 个`
})
const showDetailAside = computed(() => relatedSourceItems.value.length > 0 || relatedLoading.value)
const detailUseTranslated = computed(() => detailViewMode.value === 'translated')

function languageLabel(code, uiLang = currentUiLang.value) {
  const key = String(code || '').trim().toLowerCase()
  const dict = LANG_LABELS[uiLang] || LANG_LABELS.zh
  return dict[key] || key.toUpperCase()
}

function translatedFlagLabel(item) {
  const target = String(item?.target_lang || listTargetLang.value || 'zh').trim().toLowerCase()
  return `${currentNewsText.value.translatedFlagPrefix} · ${languageLabel(target)}`
}

function sourceLangLabel(source) {
  const key = String(source?.lang || '').trim().toLowerCase()
  return languageLabel(key, currentUiLang.value)
}

function parsePublishedAt(value) {
  const raw = String(value || '').trim()
  if (!raw) return 0
  const parsed = Date.parse(raw)
  if (Number.isFinite(parsed)) return parsed
  const mmdd = raw.match(/^(\d{1,2})[./-](\d{1,2})(?:\s+(\d{1,2}):(\d{1,2}))?$/)
  if (mmdd) {
    const now = new Date()
    const m = Number(mmdd[1] || 1)
    const d = Number(mmdd[2] || 1)
    const hh = Number(mmdd[3] || 0)
    const mm = Number(mmdd[4] || 0)
    const dt = new Date(Date.UTC(now.getUTCFullYear(), Math.max(0, m - 1), d, hh, mm, 0))
    const ts = dt.getTime()
    return Number.isFinite(ts) ? ts : 0
  }
  return 0
}

function getListItemTitle(item) {
  if (!item) return ''
  if (listShowTranslated.value && listTranslationEnabled.value) return String(item.title_display || item.title || '')
  return String(item.title || '')
}

function getListItemSummary(item) {
  if (!item) return ''
  if (listShowTranslated.value && listTranslationEnabled.value) return String(item.summary_display || item.summary || '')
  return String(item.summary || '')
}

function getDetailTitle(item) {
  const base = item || selectedItem.value
  if (!base) return ''
  if (detailUseTranslated.value) return String(base.title_display || base.title || '')
  return String(base.title || '')
}
function buildPlaceholderThumbDataUri() {
  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360" role="img" aria-label="No image">
      <defs>
        <linearGradient id="bg" x1="0" x2="1" y1="0" y2="1">
          <stop offset="0%" stop-color="#eef4fb"/>
          <stop offset="100%" stop-color="#dbe7f6"/>
        </linearGradient>
      </defs>
      <rect width="640" height="360" fill="url(#bg)"/>
      <rect x="188" y="94" rx="18" ry="18" width="264" height="172" fill="#f7fbff" stroke="#9fb6d3" stroke-width="6"/>
      <circle cx="260" cy="152" r="20" fill="#9eb5d1"/>
      <path d="M220 232 L294 176 L338 210 L378 188 L420 232 Z" fill="#a9bfd9"/>
      <text x="320" y="302" text-anchor="middle" fill="#6787ad" font-size="28" font-family="Arial, sans-serif">NO IMAGE</text>
    </svg>
  `
  return `data:image/svg+xml;charset=UTF-8,${encodeURIComponent(svg)}`
}
const DEFAULT_NEWS_THUMB = buildPlaceholderThumbDataUri()

function cleanMediaUrl(raw) {
  let value = String(raw || '').trim()
  if (!value) return ''
  value = value.replace(/&amp;/gi, '&').replace(/&#0*38;/gi, '&')
  if (value.startsWith('//')) value = `https:${value}`
  value = value.replace(/[，。；;]+$/g, '')
  return value
}

function normalizeImageUrl(raw) {
  const value = cleanMediaUrl(raw)
  if (!value || value.startsWith('data:image/')) return value
  try {
    const target = new URL(value)
    const keys = Array.from(target.searchParams.keys())
    const unstableKeys = new Set([
      'token',
      'auth',
      'auth_key',
      'authorization',
      'signature',
      'expires',
      'exp',
      'x-amz-signature',
      'x-amz-security-token',
      'x-amz-expires',
      'x-oss-signature',
      'x-oss-expires'
    ])
    const host = (target.hostname || '').toLowerCase()
    let changed = false
    for (const key of keys) {
      const lower = String(key || '').toLowerCase()
      const val = target.searchParams.get(key) || ''
      const looksBearer = /bearer/i.test(val)
      const looksJwt = val.length > 100 && /eyJ[A-Za-z0-9_-]{8,}/.test(val)
      const hostLikelyTempSigned = /(chinajoy\.net|cms\d*\.chinajoy\.net)/i.test(host)
      if (unstableKeys.has(lower) && (hostLikelyTempSigned || looksBearer || looksJwt || val.length > 180)) {
        target.searchParams.delete(key)
        changed = true
      }
    }
    if (changed) return target.toString()
  } catch {
    return value
  }
  return value
}

function isDecorativeImageUrl(raw) {
  const value = String(raw || '').trim().toLowerCase()
  if (!value) return true
  return [
    /s\.w\.org\/images\/core\/emoji/,
    /\/emoji\/\d+x\d+\//,
    /\/wp-includes\/images\/smilies\//,
    /cropped-logo/,
    /\/favicon/,
    /\/apple-touch-icon/,
    /gravatar\.com\/avatar/,
    /\/avatar\//,
    /\/icon\//,
    /\/icons\//,
    /\/logo(?:[-_./]|$)/,
    /placeholder/,
    /spacer\.(gif|png)/
  ].some((re) => re.test(value))
}

function toAbsoluteMediaUrl(raw, base = '') {
  const value = cleanMediaUrl(raw)
  if (!value) return ''
  if (/^https?:\/\//i.test(value)) return value
  try {
    const baseUrl = cleanMediaUrl(base) || window.location.origin
    return new URL(value, baseUrl).toString()
  } catch {
    return value
  }
}

function extractFirstImageFromText(raw, base = '') {
  const text = String(raw || '')
  if (!text.trim()) return ''
  const imgTagMatch = text.match(/<img[^>]+(?:data-src|data-original|data-lazy-src|src)=["']([^"']+)["']/i)
  if (imgTagMatch?.[1]) {
    const abs = toAbsoluteMediaUrl(imgTagMatch[1], base)
    if (!isDecorativeImageUrl(abs)) return abs
  }
  const markdownMatch = text.match(/!\[[^\]]*]\((https?:\/\/[^)\s]+)\)/i)
  if (markdownMatch?.[1]) {
    const abs = toAbsoluteMediaUrl(markdownMatch[1], base)
    if (!isDecorativeImageUrl(abs)) return abs
  }
  const urls = text.match(/https?:\/\/[^\s"'<>\\)]+/gi) || []
  for (const url of urls) {
    if (/\.(png|jpe?g|webp|gif|bmp|avif)(\?|$)/i.test(url) || /(wp-content\/uploads|\/images\/|\/img\/|image\/|thumbnail)/i.test(url)) {
      const abs = toAbsoluteMediaUrl(url, base)
      if (!isDecorativeImageUrl(abs)) return abs
    }
  }
  return ''
}

function getNewsThumb(item) {
  const direct = normalizeImageUrl(toAbsoluteMediaUrl(item?.cover_url || '', item?.url || ''))
  if (direct && !isDecorativeImageUrl(direct)) return direct
  const fromSummary = extractFirstImageFromText(item?.summary || item?.summary_display || '', item?.url || '')
  if (fromSummary) return fromSummary
  const fromContent = extractFirstImageFromText(item?.content_display || item?.content_text || '', item?.url || '')
  if (fromContent) return fromContent
  return DEFAULT_NEWS_THUMB
}

function isPlaceholderThumb(url) {
  return String(url || '').startsWith('data:image/svg+xml')
}

const detailImages = computed(() => {
  const detailItem = selectedItem.value
  const seen = new Set()
  const output = []
  const pushImage = (raw) => {
    const value = cleanMediaUrl(raw)
    if (!value || seen.has(value)) return
    if (isDecorativeImageUrl(value)) return
    seen.add(value)
    output.push(value)
  }
  pushImage(detailItem?.cover_url)
  const gallery = Array.isArray(detailItem?.image_urls) ? detailItem.image_urls : []
  gallery.forEach((img) => pushImage(img))
  const rawText = String(detailItem?.content_text || detailItem?.content_display || '')
  const markdownMatches = [...rawText.matchAll(/!\[[^\]]*]\((https?:\/\/[^)\s]+)\)/gi)].map((m) => m[1])
  markdownMatches.forEach((img) => pushImage(img))
  const htmlImgMatches = [...rawText.matchAll(/<img[^>]+src=["']([^"']+)["']/gi)].map((m) => m[1])
  htmlImgMatches.forEach((img) => pushImage(img))
  const urlMatches = rawText.match(/https?:\/\/[^\s"'<>]+/gi) || []
  for (const url of urlMatches) {
    if (/(bilibili\.com|b23\.tv|youtube\.com|youtu\.be|\.mp4(\?|$)|\.webm(\?|$)|\.m3u8(\?|$))/i.test(url)) {
      continue
    }
    if (/\.(?:png|jpe?g|webp|gif|bmp|avif)(\?|$)/i.test(url) || /(wp-content\/uploads|\/images\/|image\/|img\/)/i.test(url)) {
      pushImage(url)
    }
  }
  return output
})
const detailCoverImage = computed(() => detailImages.value[0] || '')
const detailVideoUrls = computed(() => {
  const detailItem = selectedItem.value
  const seen = new Set()
  const output = []
  const pushVideo = (raw) => {
    const value = String(raw || '').trim()
    if (!value || seen.has(value)) return
    seen.add(value)
    output.push(value)
  }
  const fromPayload = Array.isArray(detailItem?.video_urls) ? detailItem.video_urls : []
  fromPayload.forEach((v) => pushVideo(v))
  const rawText = String(detailItem?.content_text || detailItem?.content_display || '')
  const normalizedText = rawText.replace(/\\\//g, '/')
  const linkMatches = normalizedText.match(/https?:\/\/[^\s"')]+/gi) || []
  for (const link of linkMatches) {
    if (/(bilibili\.com|b23\.tv|youtube\.com|youtu\.be|platform\.twitter\.com\/embed\/tweet\.html|(?:twitter|x)\.com\/[^/]+\/status\/\d+|\.mp4(\?|$)|\.webm(\?|$)|\.m3u8(\?|$))/i.test(link)) {
      pushVideo(link)
    }
  }
  const attrMatches = [...normalizedText.matchAll(/(?:src|href|data-src|data-url)\s*=\s*["']([^"']+)["']/gi)].map((m) => m[1])
  for (const attrUrl of attrMatches) {
    if (/(player\.bilibili\.com|bilibili\.com|b23\.tv|youtube\.com|youtu\.be|platform\.twitter\.com\/embed\/tweet\.html|(?:twitter|x)\.com\/[^/]+\/status\/\d+|\.mp4(\?|$)|\.webm(\?|$)|\.m3u8(\?|$))/i.test(attrUrl)) {
      pushVideo(attrUrl)
    }
  }
  const bvMatches = normalizedText.match(/\bBV[0-9A-Za-z]{10}\b/g) || []
  for (const bv of bvMatches) pushVideo(bv)
  return output.slice(0, 8)
})

function toVideoEmbedUrl(raw) {
  const value = cleanMediaUrl(raw).replace(/&#0*38;/gi, '&')
  if (!value) return ''
  if (/player\.bilibili\.com\/player\.html/i.test(value)) return value.startsWith('http') ? value : `https:${value}`
  if (/[?&]bvid=([a-zA-Z0-9]+)/i.test(value)) {
    const bvid = value.match(/[?&]bvid=([a-zA-Z0-9]+)/i)?.[1] || ''
    return bvid ? `https://player.bilibili.com/player.html?bvid=${encodeURIComponent(bvid)}&page=1` : ''
  }
  if (/bilibili\.com\/video\/([a-zA-Z0-9]+)/i.test(value)) {
    const bvid = value.match(/bilibili\.com\/video\/([a-zA-Z0-9]+)/i)?.[1] || ''
    return bvid ? `https://player.bilibili.com/player.html?bvid=${encodeURIComponent(bvid)}&page=1` : ''
  }
  if (/\bBV[0-9A-Za-z]{10}\b/i.test(value)) {
    const bvid = value.match(/\b(BV[0-9A-Za-z]{10})\b/i)?.[1] || ''
    return bvid ? `https://player.bilibili.com/player.html?bvid=${encodeURIComponent(bvid)}&page=1` : ''
  }
  if (/youtube\.com\/watch\?v=([^&]+)/i.test(value)) {
    const vid = value.match(/youtube\.com\/watch\?v=([^&]+)/i)?.[1] || ''
    return vid ? `https://www.youtube.com/embed/${encodeURIComponent(vid)}` : ''
  }
  if (/youtube-nocookie\.com\/watch\?v=([^&]+)/i.test(value)) {
    const vid = value.match(/youtube-nocookie\.com\/watch\?v=([^&]+)/i)?.[1] || ''
    return vid ? `https://www.youtube.com/embed/${encodeURIComponent(vid)}` : ''
  }
  if (/youtu\.be\/([^?&/]+)/i.test(value)) {
    const vid = value.match(/youtu\.be\/([^?&/]+)/i)?.[1] || ''
    return vid ? `https://www.youtube.com/embed/${encodeURIComponent(vid)}` : ''
  }
  if (/youtube\.com\/embed\/([^?&/]+)/i.test(value)) {
    const vid = value.match(/youtube\.com\/embed\/([^?&/]+)/i)?.[1] || ''
    if (!vid) return ''
    const query = value.includes('?') ? value.slice(value.indexOf('?')) : ''
    return `https://www.youtube.com/embed/${encodeURIComponent(vid)}${query}`
  }
  if (/youtube-nocookie\.com\/embed\/([^?&/]+)/i.test(value)) {
    const vid = value.match(/youtube-nocookie\.com\/embed\/([^?&/]+)/i)?.[1] || ''
    if (!vid) return ''
    const query = value.includes('?') ? value.slice(value.indexOf('?')) : ''
    return `https://www.youtube.com/embed/${encodeURIComponent(vid)}${query}`
  }
  return ''
}

function toSocialEmbedUrl(raw) {
  const value = cleanMediaUrl(raw).replace(/&#0*38;/gi, '&')
  if (!value) return ''
  if (/platform\.twitter\.com\/embed\/tweet\.html/i.test(value)) return value
  const statusMatch = value.match(/(?:twitter|x)\.com\/([^/?#]+)\/status\/(\d+)/i)
  if (!statusMatch) return ''
  const tweetId = statusMatch[2]
  if (!tweetId) return ''
  return `https://platform.twitter.com/embed/Tweet.html?id=${encodeURIComponent(tweetId)}&lang=en`
}

function toVideoRenderBlock(raw) {
  const value = cleanMediaUrl(raw)
  if (!value) return null
  const social = toSocialEmbedUrl(value)
  if (social) return { type: 'social_embed', url: social }
  const embed = toVideoEmbedUrl(value)
  if (embed) return { type: 'video_embed', url: embed }
  if (/\.(mp4|webm|m3u8)(\?|$)/i.test(value)) return { type: 'video_file', url: value }
  return null
}

const detailVideoEmbeds = computed(() => {
  const embeds = []
  for (const raw of detailVideoUrls.value) {
    const embed = toVideoEmbedUrl(raw)
    if (embed) embeds.push(embed)
  }
  return embeds
})
const detailSocialEmbeds = computed(() => {
  const embeds = []
  for (const raw of detailVideoUrls.value) {
    const embed = toSocialEmbedUrl(raw)
    if (embed) embeds.push(embed)
  }
  return embeds
})
const detailVideoFiles = computed(() =>
  detailVideoUrls.value.filter((url) => /\.(mp4|webm|m3u8)(\?|$)/i.test(String(url || '')))
)

function normalizeDetailContent(raw) {
  let text = String(raw || '')
  if (!text.trim()) return ''
  text = text.replace(/\r\n/g, '\n').replace(/\r/g, '\n').replace(/\u00a0/g, ' ')
  text = text.replace(/&#0*38;/gi, '&')
  text = text.replace(/<br\s*\/?>/gi, '\n')
  text = text.replace(/<\/(p|div|article|section|blockquote|h[1-6]|li|ul|ol|table|tr)>/gi, '\n')
  text = text.replace(/<li[^>]*>/gi, '\n• ')
  text = text.replace(/<[^>]+>/g, ' ')
  text = text.replace(/!\[([^\]]*)\]\((https?:\/\/[^)\s]+)\)/gi, '$1')
  text = text.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/gi, '$1')
  text = text.replace(/^\s{0,3}#{1,6}\s*/gm, '')
  text = text.replace(/^\s*>\s?/gm, '')
  text = text.replace(/^\s*[-*+]\s+/gm, '• ')
  text = text.replace(/^\s*\d+\.\s+/gm, '• ')
  text = text.replace(/鈥\?/g, '• ')
  text = text.replace(/â€¢/g, '• ')
  text = text.replace(/\s+(【[^】]{1,40}】)/g, '\n$1')
  text = text.replace(/\s+(■\s*)/g, '\n$1')
  text = text.replace(/\s+(※)/g, '\n$1')
  text = text.replace(/\s+(第\d+週\([^)]*\))/g, '\n$1')
  text = text.replace(/\s+(【(?:スタッフ|キャスト|配信概要|入場者特典|ウェルカムアナウンス)】)/g, '\n$1')
  text = text.replace(/[ \t]+\n/g, '\n').replace(/\n[ \t]+/g, '\n')
  text = text.replace(/[ \t]{2,}/g, ' ')
  text = text.replace(/\n{3,}/g, '\n\n')
  return text.trim()
}

function inferTextLang(text) {
  const raw = String(text || '')
  if (!raw.trim()) return 'zh'
  const jaCount = (raw.match(/[\u3040-\u30ff]/g) || []).length
  const zhCount = (raw.match(/[\u4e00-\u9fff]/g) || []).length
  const enCount = (raw.match(/[A-Za-z]/g) || []).length
  if (jaCount >= Math.max(3, enCount * 0.12)) return 'ja'
  if (enCount > zhCount * 2.3 && enCount >= 8) return 'en'
  return 'zh'
}

function isHeadingLikeParagraph(text) {
  const value = String(text || '').trim()
  if (!value) return true
  return (
    /^[-•*]\s+/.test(value) ||
    /^\d+[\.\)]\s+/.test(value) ||
    /^(【|■|◆|▍|※|※|注[:：]|Source[:：]|Sources[:：]|\(C\)|©)/i.test(value) ||
    /^第\d+(章|节|回|話|话)/.test(value)
  )
}

function formatParagraphByLang(text, langCode) {
  const value = String(text || '').trim()
  if (!value) return ''
  const lang = String(langCode || '').toLowerCase()
  if (isHeadingLikeParagraph(value)) return value
  if (lang === 'en') return value.startsWith(' ') ? value : ` ${value}`
  if (lang === 'ja') return value.startsWith('　') ? value : `　${value}`
  return value.startsWith('　　') ? value : `　　${value}`
}

function splitLongParagraph(text, limit = 170) {
  const value = String(text || '').trim()
  if (!value) return []
  if (value.length <= limit || /^•\s+/.test(value)) return [value]
  const sentences = value.match(/[^。！？!?\.]+[。！？!?\.]?/g)?.map((s) => s.trim()).filter(Boolean) || [value]
  if (sentences.length <= 1) return [value]
  const result = []
  let buffer = ''
  for (const sentence of sentences) {
    if (!buffer) {
      buffer = sentence
      continue
    }
    if ((buffer + sentence).length <= limit) {
      buffer += sentence
    } else {
      result.push(buffer)
      buffer = sentence
    }
  }
  if (buffer) result.push(buffer)
  return result
}

const detailParagraphs = computed(() => {
  const detailItem = selectedItem.value
  const raw = normalizeDetailContent(
    (detailUseTranslated.value ? detailItem?.content_display : detailItem?.content_text) ||
    detailItem?.content_text ||
    (detailUseTranslated.value ? detailItem?.summary_display : detailItem?.summary) ||
    detailItem?.summary ||
    ''
  )
  if (!raw) return []
  const rows = raw
    .split(/\n{2,}/)
    .flatMap((block) => {
      const lines = block
        .split('\n')
        .map((line) => line.trim())
        .filter(Boolean)
      if (!lines.length) return []
      const hasBullets = lines.some((line) => /^•\s+/.test(line))
      if (hasBullets) return lines
      return [lines.join(' ')]
    })
    .flatMap((line) => splitLongParagraph(line, 170))
    .map((line) => line.replace(/\s{2,}/g, ' ').trim())
    .filter(Boolean)
  return rows.map((text) => ({ text, bullet: /^•\s+/.test(text) }))
})

const detailTextLang = computed(() => {
  const detailItem = selectedItem.value
  if (!detailItem) return 'zh'
  if (detailUseTranslated.value) {
    const target = String(detailItem?.target_lang || listTargetLang.value || '').toLowerCase()
    if (target) return target
  }
  const source = String(detailItem?.source_lang || '').toLowerCase()
  if (source) return source
  const probe = String(detailItem?.content_display || detailItem?.content_text || detailItem?.summary_display || detailItem?.summary || '')
  return inferTextLang(probe)
})

const detailContentBlocks = computed(() => {
  const detailItem = selectedItem.value
  const displayBlocks = Array.isArray(detailItem?.content_blocks_display) ? detailItem.content_blocks_display : []
  const plainBlocks = Array.isArray(detailItem?.content_blocks) ? detailItem.content_blocks : []
  const rawBlocks = detailUseTranslated.value && displayBlocks.length ? displayBlocks : plainBlocks
  const output = []
  for (const block of rawBlocks) {
    const kind = String(block?.type || '').toLowerCase()
    if (kind === 'text') {
      const normalized = normalizeDetailContent(block?.text || '')
      if (!normalized) continue
      const lines = normalized
        .split('\n')
        .map((line) => line.trim())
        .filter(Boolean)
      if (!lines.length) continue
      for (const line of lines) {
        output.push({ type: 'text', text: line, bullet: /^(?:•\s+|- )/.test(line) })
      }
      continue
    }
    if (kind === 'image') {
      const url = cleanMediaUrl(block?.url || '')
      if (!url) continue
      output.push({ type: 'image', url })
      continue
    }
    if (kind === 'video') {
      const videoBlock = toVideoRenderBlock(block?.url || '')
      if (videoBlock) output.push(videoBlock)
    }
  }

  if (!output.length) {
    for (const row of detailParagraphs.value) {
      output.push({ type: 'text', text: row.text, bullet: row.bullet })
    }
    for (const url of detailSocialEmbeds.value) output.unshift({ type: 'social_embed', url })
    for (const url of detailVideoEmbeds.value) output.unshift({ type: 'video_embed', url })
    for (const url of detailVideoFiles.value) output.push({ type: 'video_file', url })
  }
  return output
})

const hasInlineImageBlock = computed(() =>
  detailContentBlocks.value.some((block) => block.type === 'image')
)

function formatTime(value) {
  if (!value) return '--'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('zh-CN', { hour12: false })
}

function parseRouteFromHash() {
  const hash = String(window.location.hash || '').trim()
  if (!hash.startsWith('#/news')) {
    routeNewsId.value = null
    return
  }
  const match = hash.match(/^#\/news(?:\/item\/(\d+))?$/i)
  if (!match) {
    routeNewsId.value = null
    return
  }
  const itemId = Number(match[1] || 0)
  routeNewsId.value = Number.isFinite(itemId) && itemId > 0 ? itemId : null
}

function openNewsDetail(newsId) {
  const targetId = Number(newsId || 0)
  if (!targetId) return
  window.location.hash = `#/news/item/${targetId}`
  if (routeNewsId.value === targetId) {
    loadDetail(targetId)
  }
}

function backToList() {
  closeImageViewer()
  window.location.hash = '#/news'
}

function defaultDetailModeByUiLang() {
  return listAutoTranslate.value ? 'translated' : 'raw'
}

function syncTranslationModeByUiLang() {
  if (listAutoTranslate.value) {
    listShowTranslated.value = true
    detailViewMode.value = 'translated'
    return
  }
  listShowTranslated.value = false
  detailViewMode.value = 'raw'
}

async function loadOverview() {
  const res = await axios.get(`${props.apiBase}/news/overview`)
  overview.value = res.data || { sources: [], featured: [], strategy: {} }
}

function hasPreparedListTranslation(rows = items.value) {
  return (rows || []).some((item) => {
    const titleRaw = String(item?.title || '')
    const summaryRaw = String(item?.summary || '')
    const titleDisplay = String(item?.title_display || '')
    const summaryDisplay = String(item?.summary_display || '')
    return Boolean(item?.translated) || titleDisplay !== titleRaw || summaryDisplay !== summaryRaw
  })
}

async function loadItems(options = {}) {
  const prefetchTranslate = options?.prefetchTranslate !== false
  loading.value = true
  listTranslating.value = !!(prefetchTranslate && listTranslationEnabled.value)
  try {
    imageLoadMode.value = {}
    const res = await axios.get(`${props.apiBase}/news/items`, {
      params: {
        sources: selectedSources.value,
        q: searchKeyword.value,
        page_size: 24,
        featured_only: featuredOnly.value ? 1 : 0,
        translate: (prefetchTranslate && listTranslationEnabled.value) ? 1 : 0,
        target_lang: listTargetLang.value,
        translate_limit: LIST_TRANSLATE_LAZY_LIMIT
      }
    })
    const rows = Array.isArray(res.data?.items) ? res.data.items : []
    // Defensive client-side sort: keep list strictly by publish time desc.
    items.value = [...rows].sort((a, b) => parsePublishedAt(b?.published_at) - parsePublishedAt(a?.published_at))
    translationProvider.value = String(res.data?.translation_provider || 'none').toLowerCase()
    if (listShowTranslated.value && listTranslationEnabled.value && translationProvider.value === 'none' && !translationConfigWarned.value) {
      translationConfigWarned.value = true
      ElMessage.warning(currentNewsText.value.providerMissing)
    }
  } catch {
    ElMessage.error('新闻列表加载失败')
  } finally {
    listTranslating.value = false
    loading.value = false
  }
}

async function toggleListTranslation() {
  if (listShowTranslated.value) {
    listShowTranslated.value = false
    return
  }
  listTranslationSwitching.value = true
  try {
    if (!hasPreparedListTranslation(items.value)) {
      await loadItems({ prefetchTranslate: true })
    }
    if (hasPreparedListTranslation(items.value)) {
      listShowTranslated.value = true
      return
    }
    if (!listAutoTranslate.value) listShowTranslated.value = false
    if (!translationConfigWarned.value) {
      translationConfigWarned.value = true
      ElMessage.warning(currentNewsText.value.missingTranslation(targetLangLabel.value))
    }
  } finally {
    listTranslationSwitching.value = false
  }
}

async function loadDetail(newsId, options = {}) {
  const targetId = Number(newsId || 0)
  if (!targetId) return
  const mode = String(options?.mode || detailViewMode.value || 'raw').toLowerCase() === 'translated' ? 'translated' : 'raw'
  const requestSeq = ++detailLoadSeq
  closeImageViewer()
  try {
    imageLoadMode.value = {}
    const res = await axios.get(`${props.apiBase}/news/items/${targetId}`, {
      params: {
        translate: mode === 'translated' ? 1 : 0,
        target_lang: listTargetLang.value
      }
    })
    if (requestSeq !== detailLoadSeq) return
    selectedItem.value = res.data?.item || null
    if (options?.loadRelated !== false) {
      await loadRelatedBySource(selectedItem.value)
    }
    if (options?.loadComments !== false) {
      await loadComments(targetId)
    }
  } catch {
    ElMessage.error('新闻详情加载失败')
    relatedSourceItems.value = []
    relatedLoading.value = false
  }
}

async function toggleDetailTranslation() {
  const targetId = Number(selectedItem.value?.id || routeNewsId.value || 0)
  if (!targetId) return
  const nextMode = detailUseTranslated.value ? 'raw' : 'translated'
  detailTranslationSwitching.value = true
  detailViewMode.value = nextMode
  try {
    await loadDetail(targetId, { mode: nextMode, loadRelated: false, loadComments: false })
    if (nextMode === 'translated') {
      const item = selectedItem.value || {}
      const translated = Boolean(item?.translated)
        || String(item?.title_display || '') !== String(item?.title || '')
        || String(item?.summary_display || '') !== String(item?.summary || '')
      if (!translated) {
        detailViewMode.value = listAutoTranslate.value ? 'translated' : 'raw'
        ElMessage.warning(currentNewsText.value.missingTranslation(targetLangLabel.value))
      }
    }
  } finally {
    detailTranslationSwitching.value = false
  }
}

async function loadComments(newsId) {
  const targetId = Number(newsId || 0)
  if (!targetId) {
    newsComments.value = []
    commentsTotal.value = 0
    return
  }
  commentsLoading.value = true
  try {
    const res = await axios.get(`${props.apiBase}/news/items/${targetId}/comments`, {
      params: { page_size: 80 }
    })
    newsComments.value = Array.isArray(res.data?.items) ? res.data.items : []
    commentsTotal.value = Number(res.data?.total || newsComments.value.length || 0)
  } catch {
    newsComments.value = []
    commentsTotal.value = 0
  } finally {
    commentsLoading.value = false
  }
}

async function submitComment() {
  if (!props.currentUser) {
    emit('auth-required')
    return
  }
  const targetId = Number(selectedItem.value?.id || 0)
  const body = String(commentDraft.value || '').trim()
  if (!targetId) return
  if (body.length < 2) {
    ElMessage.warning('评论至少 2 个字符')
    return
  }
  commentSending.value = true
  try {
    await axios.post(
      `${props.apiBase}/news/items/${targetId}/comments`,
      { body },
      { headers: authHeaders() }
    )
    commentDraft.value = ''
    await loadComments(targetId)
    ElMessage.success('评论已发布')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '评论发布失败')
  } finally {
    commentSending.value = false
  }
}

async function loadRelatedBySource(item) {
  const sourceName = String(item?.source?.name || '').trim()
  if (!sourceName || !item?.id) {
    relatedSourceItems.value = []
    relatedLoading.value = false
    return
  }
  relatedLoading.value = true
  try {
    const res = await axios.get(`${props.apiBase}/news/items`, {
      params: {
        source: sourceName,
        page_size: 16,
        featured_only: featuredOnly.value ? 1 : 0,
        translate: listTranslationEnabled.value ? 1 : 0,
        target_lang: listTargetLang.value,
        translate_limit: 8
      }
    })
    const rows = Array.isArray(res.data?.items) ? res.data.items : []
    relatedSourceItems.value = rows
      .filter((news) => Number(news?.id || 0) !== Number(item.id || 0))
      .slice(0, 10)
  } catch {
    relatedSourceItems.value = []
  } finally {
    relatedLoading.value = false
  }
}

function buildImageModeKey(url, referer = '') {
  return `${normalizeImageUrl(url)}|${cleanMediaUrl(referer)}`
}

function setImageLoadMode(url, referer, mode) {
  const key = buildImageModeKey(url, referer)
  if (!key) return
  imageLoadMode.value = {
    ...imageLoadMode.value,
    [key]: mode
  }
}

function getImageLoadMode(url, referer) {
  const key = buildImageModeKey(url, referer)
  return imageLoadMode.value[key] || 'direct'
}

function proxiedImage(url, referer = '') {
  const raw = normalizeImageUrl(url)
  if (!raw) return ''
  const params = new URLSearchParams()
  params.set('url', raw)
  const safeReferer = cleanMediaUrl(referer)
  if (/^https?:\/\//i.test(safeReferer)) params.set('referer', safeReferer)
  return `${props.apiBase.replace(/\/api$/, '')}/api/image/proxy?${params.toString()}`
}

function resolveImageSrc(url, referer = '') {
  const safeUrl = normalizeImageUrl(url)
  if (!safeUrl) return ''
  if (safeUrl.startsWith('data:image/')) return safeUrl
  const mode = getImageLoadMode(safeUrl, referer)
  if (mode === 'direct') return safeUrl
  if (mode === 'proxy') return proxiedImage(safeUrl, referer)
  if (mode === 'failed') return DEFAULT_NEWS_THUMB
  return safeUrl
}

function onImageError(url, referer = '', event) {
  const safeUrl = normalizeImageUrl(url)
  if (!safeUrl) return
  if (safeUrl.startsWith('data:image/')) return
  const mode = getImageLoadMode(safeUrl, referer)
  const target = event?.target
  if (mode === 'direct') {
    setImageLoadMode(safeUrl, referer, 'proxy')
    if (target && target.tagName === 'IMG') target.src = proxiedImage(safeUrl, referer)
    return
  }
  setImageLoadMode(safeUrl, referer, 'failed')
  if (target && target.tagName === 'IMG') {
    target.classList.add('placeholder-thumb')
    target.src = DEFAULT_NEWS_THUMB
  }
}

function openImageViewer(url, title = '') {
  const target = normalizeImageUrl(url)
  if (!target) return
  imageViewer.value = {
    visible: true,
    url: target,
    title: String(title || '').trim(),
    scale: 1
  }
}

function closeImageViewer() {
  imageViewer.value.visible = false
}

function zoomInImage() {
  imageViewer.value.scale = Math.min(4, Number((imageViewer.value.scale + 0.25).toFixed(2)))
}

function zoomOutImage() {
  imageViewer.value.scale = Math.max(0.5, Number((imageViewer.value.scale - 0.25).toFixed(2)))
}

function resetImageZoom() {
  imageViewer.value.scale = 1
}

function isSourceSelected(name) {
  return selectedSources.value.includes(name)
}

function toggleSource(name) {
  if (!name) return
  if (isSourceSelected(name)) {
    selectedSources.value = selectedSources.value.filter((v) => v !== name)
  } else {
    selectedSources.value = [...selectedSources.value, name]
  }
}

function clearSourceSelection() {
  selectedSources.value = []
}

async function refreshNews() {
  if (!isAdmin.value) {
    emit('auth-required')
    return
  }
  refreshing.value = true
  try {
    await axios.post(`${props.apiBase}/news/refresh`, { limit_per_source: 10 }, { headers: authHeaders() })
    await loadOverview()
    if (isDetailRoute.value && routeNewsId.value) {
      await loadDetail(routeNewsId.value)
    } else {
      await loadItems()
    }
    ElMessage.success('新闻源已刷新')
  } catch {
    ElMessage.error('新闻采集失败，请检查新闻源配置')
  } finally {
    refreshing.value = false
  }
}

async function toggleFeature(item) {
  if (!isAdmin.value) {
    emit('auth-required')
    return
  }
  try {
    await axios.post(`${props.apiBase}/admin/news/${item.id}/update`, { featured: !item.featured }, { headers: authHeaders() })
    await loadOverview()
    if (isDetailRoute.value && routeNewsId.value) {
      await loadDetail(routeNewsId.value)
    } else {
      await loadItems()
    }
    ElMessage.success('新闻精选状态已更新')
  } catch {
    ElMessage.error('新闻精选更新失败')
  }
}

watch(
  () => routeNewsId.value,
  async (newsId) => {
    if (newsId) {
      detailViewMode.value = defaultDetailModeByUiLang()
      await loadDetail(newsId, { mode: detailViewMode.value })
    } else {
      selectedItem.value = null
      relatedSourceItems.value = []
      relatedLoading.value = false
      newsComments.value = []
      commentsTotal.value = 0
      commentDraft.value = ''
      if (listAutoTranslate.value) listShowTranslated.value = true
      await loadItems()
    }
  }
)

watch(
  () => [...selectedSources.value],
  () => {
    if (sourceWatchTimer) {
      window.clearTimeout(sourceWatchTimer)
      sourceWatchTimer = 0
    }
    if (!isDetailRoute.value) {
      sourceWatchTimer = window.setTimeout(() => {
        loadItems()
      }, 240)
    }
  }
)

watch(
  () => listTargetLang.value,
  async (nextLang, prevLang) => {
    if (!nextLang || nextLang === prevLang) return
    translationConfigWarned.value = false
    syncTranslationModeByUiLang()
    if (isDetailRoute.value && routeNewsId.value) {
      await loadDetail(routeNewsId.value, { mode: detailViewMode.value, loadRelated: false, loadComments: false })
    } else if (!isDetailRoute.value) {
      await loadItems()
    }
  }
)

watch(
  () => featuredOnly.value,
  async () => {
    if (isDetailRoute.value) return
    await loadItems()
  }
)

onMounted(async () => {
  syncTranslationModeByUiLang()
  parseRouteFromHash()
  window.addEventListener('hashchange', parseRouteFromHash)
  await loadOverview()
  if (routeNewsId.value) {
    detailViewMode.value = defaultDetailModeByUiLang()
    await loadDetail(routeNewsId.value, { mode: detailViewMode.value })
  } else {
    await loadItems()
  }
})

onBeforeUnmount(() => {
  if (sourceWatchTimer) {
    window.clearTimeout(sourceWatchTimer)
    sourceWatchTimer = 0
  }
  window.removeEventListener('hashchange', parseRouteFromHash)
})
</script>

<style scoped>
.news-shell {
  display: grid;
  gap: 12px;
}

.surface-card {
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(246, 249, 255, 0.94));
  border: 1px solid #d7e1ec;
  border-radius: 18px;
  box-shadow: 0 14px 34px rgba(67, 91, 130, 0.08);
}

.hero-compact {
  display: block;
  padding: 12px 14px;
}

.hero-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.hero-top h3,
.section-head h4 {
  margin: 0;
  color: #233a57;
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

.hero-actions,
.search-row,
.section-head,
.news-head,
.detail-top-row,
.detail-header,
.source-mini-head,
.news-foot {
  display: flex;
  align-items: center;
  gap: 10px;
}

.section-head-actions {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.source-main-meta {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.lang-pill {
  display: inline-flex;
  align-items: center;
  height: 24px;
  padding: 0 8px;
  border-radius: 999px;
  border: 1px solid #cbd9eb;
  background: #f3f8ff;
  color: #5077a9;
  font-size: 12px;
  font-weight: 700;
}

.tag-row {
  flex-wrap: wrap;
}

.block {
  padding: 14px 16px;
}

.stats-grid,
.source-summary-grid,
.news-grid {
  display: grid;
  gap: 10px;
}

.stats-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.source-summary-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.news-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.stat-tile,
.source-mini-card,
.news-card {
  padding: 10px 12px;
  border: 1px solid #dce5f0;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.86);
}

.news-card {
  height: 100%;
  min-height: 0;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
}

.stat-tile span,
.minor-text {
  font-size: 14px;
  color: #7388a5;
}

.stat-tile strong {
  display: block;
  margin-top: 4px;
  font-size: 20px;
  color: #233a57;
}

.source-name {
  font-size: 15px;
  font-weight: 800;
  color: #233a57;
}

.source-mini-card.warn {
  border-color: #f2d3d5;
}

.source-mini-card {
  cursor: pointer;
  transition: 0.16s ease;
}

.source-mini-card.active {
  border-color: #9db6d7;
  box-shadow: 0 8px 18px rgba(87, 122, 166, 0.16);
  background: #f5f9ff;
}

.section-head,
.news-head,
.detail-top-row,
.source-mini-head {
  justify-content: space-between;
}

.loading-spinner {
  width: 16px;
  height: 16px;
  border-radius: 999px;
  border: 2px solid #c8d8ec;
  border-top-color: #5f84b4;
  animation: spin360 0.72s linear infinite;
  display: inline-block;
  flex: 0 0 auto;
}

.news-body {
  display: grid;
  grid-template-columns: 180px minmax(0, 1fr);
  gap: 12px;
  align-items: start;
}

.news-body.no-thumb {
  grid-template-columns: minmax(0, 1fr);
}

.news-thumb {
  width: 100%;
  height: 120px;
  object-fit: cover;
  border-radius: 12px;
  border: 1px solid #d9e3ef;
  background: #eff4fb;
}

.news-thumb.placeholder-thumb,
.related-news-thumb.placeholder-thumb {
  object-fit: contain;
  background: #f3f8ff;
}

.news-main {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}

.news-title-row {
  display: flex;
  gap: 8px;
  align-items: flex-start;
}

.news-title-row .news-title-btn {
  flex: 1;
}

.news-main .tag-row {
  max-height: 64px;
  overflow: hidden;
}

.primary-btn,
.ghost-btn,
.news-title-btn,
.back-icon-btn {
  border: 0;
  border-radius: 999px;
  font-weight: 700;
  font-family: inherit;
  cursor: pointer;
  transition: 0.18s ease;
}

.search-row {
  margin-top: 10px;
}

.filter-row {
  gap: 12px;
  align-items: center;
  flex-wrap: wrap;
}

.filter-label {
  font-weight: 700;
  color: #607b9e;
}

.filter-pill-group {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.filter-pill-group .ghost-btn.small {
  min-width: 84px;
  padding: 0 13px;
}

.search-input {
  flex: 1;
  width: 100%;
  padding: 11px 14px;
  font-size: 14px;
  color: #2d4667;
  background: rgba(255, 255, 255, 0.96);
  border: 1px solid #d5e0ec;
  border-radius: 14px;
  outline: none;
}

.search-input:focus {
  border-color: #86a7cf;
  box-shadow: 0 0 0 3px rgba(129, 161, 201, 0.14);
}

.primary-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 38px;
  padding: 0 15px;
  color: #fff;
  line-height: 1;
  text-decoration: none;
  background: linear-gradient(135deg, #6f93c2, #557caf);
}

.ghost-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 36px;
  padding: 0 13px;
  color: #56789f;
  line-height: 1;
  text-decoration: none;
  background: #eef4fb;
  border-radius: 14px;
}

.ghost-btn.small {
  height: 32px;
  padding: 0 11px;
  font-size: 13px;
}

.ghost-btn.active {
  color: #ffffff;
  background: linear-gradient(135deg, #6f93c2, #557caf);
}

.news-title-btn {
  display: block;
  width: 100%;
  padding: 0;
  border-radius: 0;
  background: transparent;
  color: #233a57;
  text-align: left;
  font-size: 17px;
  font-weight: 800;
  line-height: 1.42;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.news-title-btn:hover {
  color: #4f72a3;
}

.translated-flag {
  flex: 0 0 auto;
  margin-top: 2px;
  padding: 3px 8px;
  border-radius: 999px;
  background: #eef5ff;
  border: 1px solid #c8d9ef;
  color: #4f73a4;
  font-size: 12px;
  font-weight: 700;
}

.news-summary,
.detail-content {
  color: #5f7594;
  line-height: 1.75;
}

.news-summary {
  display: -webkit-box;
  -webkit-line-clamp: 3;
  line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.source-badge,
.tag-chip,
.status-pill {
  border-radius: 999px;
  font-weight: 700;
  white-space: nowrap;
}

.source-badge {
  padding: 6px 10px;
  font-size: 13px;
  color: #5e82b8;
  background: #edf3fb;
}

.tag-chip {
  padding: 5px 10px;
  font-size: 13px;
  color: #5c7ca5;
  background: #edf3fb;
}

.status-pill {
  padding: 4px 8px;
  font-size: 12px;
  color: #5478aa;
  background: #ebf2fb;
}

.status-pill.warn {
  color: #b25055;
  background: #fff0f0;
}

.status-pill.ok {
  color: #507d61;
  background: #eef9f1;
}

.detail-page {
  padding: 18px;
}

.detail-layout {
  display: grid;
  grid-template-columns: 296px minmax(0, 1fr);
  gap: 18px;
  align-items: start;
}

.detail-layout.solo {
  grid-template-columns: minmax(0, 1fr);
}

.detail-main-column {
  min-width: 0;
}

.detail-header {
  display: block;
  align-items: flex-start;
}

.detail-main {
  flex: 1;
  min-width: 0;
  width: min(100%, 1120px);
}

.detail-top-left {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.detail-title {
  margin: 8px 0 0;
  color: #233a57;
  font-size: 34px;
  line-height: 1.35;
}

.back-icon-btn {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  color: #4f719f;
  background: #edf4fb;
  font-size: 22px;
  line-height: 34px;
}

.detail-actions,
.detail-meta-line {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.translated-inline {
  color: #577ba8;
  font-size: 13px;
  font-weight: 700;
}

.detail-waterfall {
  position: static;
  display: grid;
  gap: 10px;
  max-height: none;
  overflow: visible;
  padding-right: 0;
}

.aside-section {
  display: grid;
  gap: 0;
  border: 1px solid #dce6f2;
  border-radius: 12px;
  background: #ffffff;
  overflow: hidden;
}

.aside-title {
  padding: 10px 12px;
  border-bottom: 1px solid #e7eef7;
  font-size: 13px;
  font-weight: 800;
  color: #5b789f;
  letter-spacing: 0.04em;
  text-transform: none;
}

.related-news-card {
  display: grid;
  grid-template-columns: 92px minmax(0, 1fr);
  gap: 10px;
  padding: 10px 12px;
  border: 0;
  border-bottom: 1px solid #edf2f8;
  border-radius: 0;
  background: transparent;
  cursor: pointer;
  text-align: left;
  font: inherit;
}

.related-news-card:last-of-type {
  border-bottom: 0;
}

.related-news-card:hover {
  background: #f7fbff;
  box-shadow: none;
}

.related-news-thumb {
  display: block;
  width: 92px;
  height: 62px;
  object-fit: cover;
  border-radius: 6px;
  border: 1px solid #dbe5f2;
  background: #eff4fb;
}

.related-news-meta {
  min-width: 0;
}

.related-news-title {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  font-size: 14px;
  line-height: 1.35;
  color: #274467;
  font-weight: 700;
}

.related-news-time {
  margin-top: 6px;
  font-size: 13px;
  color: #7b90ac;
}

.waterfall-image {
  display: block;
  width: 100%;
  border-radius: 0;
  border: 0;
  border-top: 1px solid #edf2f8;
  background: #eff4fb;
}

.image-hidden {
  display: none !important;
}

.detail-article {
  width: min(100%, 1120px);
  max-width: 1120px;
  min-width: 0;
}

.news-comments {
  width: min(100%, 980px);
  border-top: 1px solid #dce6f2;
  padding-top: 14px;
}

.comments-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.comments-title {
  font-size: 18px;
  font-weight: 800;
  color: #2a4364;
}

.comment-list {
  display: grid;
  gap: 10px;
}

.comment-item {
  padding: 10px 12px;
  border: 1px solid #dce5f0;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.92);
}

.comment-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.comment-meta strong {
  color: #274566;
  font-size: 15px;
}

.comment-body {
  margin-top: 6px;
  color: #3e5b7e;
  line-height: 1.72;
  white-space: pre-wrap;
  word-break: break-word;
}

.comment-compose textarea {
  width: 100%;
  box-sizing: border-box;
  padding: 11px 14px;
  border: 1px solid #d5e0ec;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.96);
  color: #2d4667;
  font: inherit;
  outline: none;
}

.comment-compose textarea:focus {
  border-color: #86a7cf;
  box-shadow: 0 0 0 3px rgba(129, 161, 201, 0.14);
}

.media-stack {
  display: grid;
  gap: 12px;
}

.article-video-frame,
.article-video-player {
  display: block;
  width: min(100%, 960px);
  max-width: 900px;
  aspect-ratio: 16 / 9;
  min-height: 0;
  border: 1px solid #d9e3ef;
  border-radius: 14px;
  background: #0f1824;
}

.article-social-frame {
  display: block;
  width: min(100%, 560px);
  max-width: 560px;
  min-height: 620px;
  border: 1px solid #d9e3ef;
  border-radius: 14px;
  background: #ffffff;
}

.detail-content {
  display: grid;
  gap: 12px;
  font-size: 16px;
  line-height: 1.95;
  color: #3f5b7e;
  max-width: 980px;
  white-space: normal;
  word-break: break-word;
  overflow-wrap: anywhere;
}

.detail-content.top-gap {
  margin-top: 20px;
}

.article-paragraph {
  margin: 0;
}

.article-paragraph.bullet {
  color: #486587;
}

.article-paragraph:last-child {
  margin-bottom: 0;
}

.article-media-block {
  display: grid;
  gap: 8px;
  justify-items: start;
}

.article-media-divider {
  width: min(100%, 900px);
  height: 1px;
  border: 0;
  background: linear-gradient(90deg, transparent 0%, #cfdbeb 12%, #cfdbeb 88%, transparent 100%);
}

.article-inline-image {
  display: block;
  width: auto;
  max-width: min(100%, 980px);
  height: auto;
  max-height: none;
  object-fit: unset;
  object-position: center;
  cursor: zoom-in;
  border-radius: 12px;
  border: 1px solid #d9e3ef;
  background: transparent;
}

.article-cover {
  display: block;
  width: auto;
  max-width: min(100%, 980px);
  height: auto;
  max-height: none;
  object-fit: unset;
  object-position: center;
  cursor: zoom-in;
  border-radius: 14px;
  border: 1px solid #d9e3ef;
  background: transparent;
}

.image-viewer-mask {
  position: fixed;
  inset: 0;
  z-index: 1200;
  background: rgba(6, 16, 28, 0.74);
  display: grid;
  place-items: center;
  padding: 20px;
}

.image-viewer-panel {
  width: min(96vw, 1260px);
  max-height: 92vh;
  background: #eef4fb;
  border: 1px solid #cad7e8;
  border-radius: 14px;
  overflow: hidden;
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
}

.image-viewer-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-bottom: 1px solid #d6e1ef;
  background: #f9fcff;
}

.image-viewer-title {
  color: #274467;
  font-size: 14px;
  font-weight: 700;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.image-viewer-actions {
  display: inline-flex;
  gap: 8px;
}

.image-viewer-stage {
  padding: 12px;
  overflow: auto;
  display: grid;
  place-items: center;
  background: #e9f1fb;
}

.image-viewer-image {
  max-width: none;
  width: auto;
  height: auto;
  max-height: none;
  transform-origin: center center;
  transition: transform 0.16s ease;
  border-radius: 10px;
  border: 1px solid #d2deec;
  background: #f7fbff;
}

.external-link {
  display: inline-flex;
  align-items: center;
  text-decoration: none;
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

@media (max-width: 1280px) {
  .hero-top {
    flex-wrap: wrap;
  }

  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .source-summary-grid,
  .stats-grid,
  .news-grid {
    grid-template-columns: 1fr;
  }

  .detail-layout {
    grid-template-columns: 1fr;
  }

  .section-head {
    flex-direction: column;
    align-items: stretch;
  }

  .section-head-actions {
    justify-content: space-between;
  }

  .search-row,
  .detail-top-row {
    flex-direction: column;
    align-items: stretch;
  }

  .comments-head,
  .comment-meta {
    flex-direction: column;
    align-items: stretch;
  }

  .news-body {
    grid-template-columns: 1fr;
  }

  .news-thumb {
    height: 160px;
  }

  .detail-waterfall {
    position: static;
    max-height: none;
    grid-template-columns: 1fr;
  }

  .article-video-frame,
  .article-video-player {
    min-height: 220px;
  }

  .article-social-frame {
    min-height: 520px;
    width: 100%;
    max-width: 100%;
  }

  .image-viewer-bar {
    flex-direction: column;
    align-items: stretch;
  }

  .image-viewer-actions {
    justify-content: flex-end;
    flex-wrap: wrap;
  }
}

@keyframes spin360 {
  to {
    transform: rotate(360deg);
  }
}
</style>
