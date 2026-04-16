<template>
  <div class="app-shell">
    <header ref="topbarRef" :class="['topbar', `lang-${normalizedUiLang}`]">
      <div class="topbar-left">
        <div class="brand-icon">★</div>
        <nav ref="topNavRef" class="top-nav">
          <button
            v-for="item in navItems"
            :key="item.value"
            :class="['nav-btn', { active: currentTab === item.value }]"
            @click="switchTab(item.value)"
          >
            {{ item.label }}
          </button>
        </nav>
      </div>
      <div ref="topbarSearchRef" class="topbar-search">
        <input
          v-model="siteSearchKeyword"
          class="topbar-search-input"
          :placeholder="siteSearchPlaceholder"
          @input="onSiteSearchInput"
          @focus="onSiteSearchFocus"
          @keyup.enter="runSiteSearch()"
        />
        <button class="ghost-btn topbar-search-btn site-search-cta-btn" :disabled="siteSearching" @click="runSiteSearch()">
          {{ siteSearching ? siteSearchingText : siteSearchButtonText }}
        </button>

        <div v-if="showSiteSearchDropdown" class="site-search-dropdown">
          <div v-if="siteSearchCorrection" class="site-correction-row">
            {{ siteCorrectionPrefix }}
            <button class="tiny-link-btn" @click="runSiteSearch(siteSearchCorrection)">{{ siteSearchCorrection }}</button>
          </div>
          <div v-if="siteSearchSuggestions.length" class="site-suggest-row">
            <button
              v-for="(s, idx) in siteSearchSuggestions"
              :key="`site-suggest-${idx}`"
              class="site-suggest-chip"
              @click="runSiteSearch(s)"
            >
              {{ s }}
            </button>
          </div>

          <div v-if="siteSearchResults.length" class="site-result-list">
            <button
              v-for="(item, idx) in siteSearchResults"
              :key="`site-result-${idx}`"
              class="site-result-item"
              @click="openSiteSearchResult(item)"
            >
              <div class="site-result-title">{{ item.title }}</div>
              <div class="site-result-meta">{{ item.meta || '--' }}</div>
              <div class="site-result-excerpt">{{ item.excerpt || siteNoSummaryText }}</div>
            </button>
          </div>
          <div v-else-if="siteSearchKeyword.trim() && !siteSearching" class="site-empty">{{ siteNoResultText }}</div>
        </div>
      </div>
      <div ref="topbarActionsRef" class="topbar-actions">
        <button
          class="ghost-btn topbar-mini-btn lang-cycle-btn"
          data-no-ui-i18n="1"
          :title="langCycleTitle"
          @click="cycleUiLang"
        >
          {{ currentUiLangShort }}
        </button>
        <button
          :class="[
            'user-chip',
            { 'guest-auth-chip': !currentUser, 'guest-auth-chip-wide': !currentUser && currentUiLang !== 'zh' }
          ]"
          @click="handleTopRightPrimaryClick"
        >
          {{ topPrimaryLabel }}
        </button>
        <button v-if="currentUser" class="ghost-btn topbar-mini-btn notify-btn" @click="openMailboxPage">
          {{ mailboxLabel }}
          <span v-if="unreadNotifyCount > 0" class="notify-badge">{{ unreadNotifyCount > 99 ? '99+' : unreadNotifyCount }}</span>
        </button>
        <button
          v-if="currentUser && currentUser.role === 'admin'"
          class="ghost-btn topbar-mini-btn"
          @click="openProfilePage"
        >
          {{ profileLabel }}
        </button>
        <button v-if="currentUser" class="ghost-btn topbar-mini-btn" @click="logoutCurrentUser">{{ logoutLabel }}</button>
      </div>
    </header>

    <main class="page-main">
      <section v-if="currentTab === 'similar'" class="panel-section">
        <div class="search-panel compact-card">
          <div class="mode-row">
            <div class="content-switch">
              <button
                v-for="item in CONTENT_TYPES"
                :key="item.value"
                :class="['type-pill', { active: contentType === item.value }]"
                @click="contentType = item.value"
              >
                {{ item.label }}
              </button>
            </div>
          </div>

          <div class="decision-flow-panel">
            <div class="section-head simple">
              <h3>交互式决策流</h3>
            </div>
            <div class="decision-grid">
              <label class="dist-filter-item">
                <span>类型</span>
                <select v-model="flowForm.type" @change="applyFlowType">
                  <option v-for="item in CONTENT_TYPES" :key="`flow-${item.value}`" :value="item.value">
                    {{ item.label }}
                  </option>
                </select>
              </label>
              <label class="dist-filter-item">
                <span>题材 TAG</span>
                <select v-model="flowForm.keyword" :disabled="flowTagLoading && !currentFlowTagOptions.length">
                  <option value="">{{ flowTagLoading && !currentFlowTagOptions.length ? 'TAG 加载中...' : '不限（自动）' }}</option>
                  <option
                    v-for="tag in currentFlowTagOptions"
                    :key="`flow-tag-${flowForm.type}-${tag.value}`"
                    :value="tag.value"
                  >
                    {{ tag.label }}{{ tag.count ? ` (${tag.count})` : '' }}
                  </option>
                </select>
              </label>
              <label class="dist-filter-item">
                <span>年份区间</span>
                <div class="range-inline">
                  <input v-model.number="flowForm.yearMin" type="number" step="1" />
                  <span>~</span>
                  <input v-model.number="flowForm.yearMax" type="number" step="1" />
                </div>
              </label>
              <label class="dist-filter-item">
                <span>评分区间</span>
                <div class="range-inline">
                  <input v-model.number="flowForm.scoreMin" type="number" step="0.1" />
                  <span>~</span>
                  <input v-model.number="flowForm.scoreMax" type="number" step="0.1" />
                </div>
              </label>
            </div>
            <div class="decision-actions">
              <button class="primary-btn" :disabled="decisionLoading || randomLoading" @click="runDecisionFlow">
                {{ decisionLoading ? '生成中...' : '根据偏好生成推荐' }}
              </button>
              <button class="ghost-btn" :disabled="decisionLoading || randomLoading" @click="runRandomPick()">
                {{ randomLoading ? '生成中...' : '不知道看什么（随机）' }}
              </button>
              <span class="decision-note">会先选一个种子条目，再进入相似推荐列表（游戏评分按好评率映射到 0-10）</span>
            </div>
          </div>

          <div class="search-row center">
            <label class="field-label">{{ currentNameLabel }}</label>
            <input
              :key="`similar-search-${contentType}-${normalizedUiLang}`"
              v-model="searchKeyword"
              class="search-input"
              :placeholder="currentPlaceholder"
              @input="onSearchInputChanged"
              @keyup.enter="handleSearch"
            />
            <button class="primary-btn" :disabled="searching" @click="handleSearch">
              {{ searching ? '搜索中...' : '搜索' }}
            </button>
          </div>

          <div class="timing-line">
            搜索耗时：{{ formatElapsedMs(similarSearchElapsedMs) }} ｜ 推荐加载耗时：{{ formatElapsedMs(similarLoadElapsedMs) }}
          </div>

          <div v-if="searchResults.length" class="result-dropdown result-card-grid">
            <article
              v-for="item in searchResults"
              :key="resultKey(item)"
              class="result-option result-card"
              @click="selectSuggestion(item)"
            >
              <div class="result-card-cover-wrap cover-bg-wrap" :style="coverWrapStyle(item)">
                <img
                  v-if="recommendationImage(item)"
                  :src="recommendationImage(item)"
                  class="result-card-cover"
                  :class="{ poster: inferItemType(item) !== 'game' }"
                  :alt="suggestionTitle(item)"
                  @error="handleImgError($event, item)"
                />
                <div v-else class="result-card-cover empty-cover">暂无图片</div>
              </div>
              <div class="result-card-body">
                <div class="result-title">{{ suggestionTitle(item) }}</div>
                <div class="result-desc">{{ suggestionMeta(item) }}</div>
                <div class="source-line">{{ sourcePrefix }}{{ zhSourceLabel(item) }}</div>
              </div>
            </article>
          </div>
        </div>

        <template v-if="currentDetail && currentRecommendData">
          <section class="detail-card compact-card">
            <div class="detail-cover-wrap cover-bg-wrap" :style="coverWrapStyle(detailImage)">
              <img
                v-if="detailImage"
                :src="detailImage"
                class="detail-cover"
                :class="{ poster: contentType !== 'game' }"
                :alt="detailTitle"
                @error="handleImgError($event, currentDetail)"
              />
              <div v-else class="detail-cover empty-cover">暂无图片</div>
            </div>

            <div class="detail-content">
              <div class="detail-top">
                <div>
                  <h2 class="detail-title">{{ detailTitle }}</h2>
                  <div class="detail-tags">
                    <span v-for="tag in detailTags" :key="tag" class="detail-tag">{{ tag }}</span>
                  </div>
                </div>
                <div class="detail-score">
                  <div class="detail-score-label">{{ detailScoreLabel }}</div>
                  <div class="detail-score-value">{{ detailScoreValue }}</div>
                </div>
              </div>

              <div v-if="detailDescription" class="detail-desc">{{ detailDescription }}</div>
              <div class="source-line detail-source">{{ sourcePrefix }}{{ zhSourceLabel(currentDetail) }}</div>

              <div class="detail-info-grid">
                <div v-for="item in detailInfoBlocks" :key="item.label" class="info-item">
                  <div class="info-label">{{ item.label }}</div>
                  <div class="info-value">{{ item.value || '暂无' }}</div>
                </div>
              </div>
            </div>
          </section>

          <section class="compact-card recommend-panel">
            <div class="section-head">
              <h3>{{ currentTabTitle }}</h3>
              <div class="region-tabs">
                <button
                  v-for="region in REGION_OPTIONS"
                  :key="region.value"
                  :class="['region-btn', region.value, { active: activeRegion === region.value }]"
                  @click="activeRegion = region.value"
                >
                  {{ region.label }}
                </button>
              </div>
            </div>

            <div class="recommend-grid">
              <article
                v-for="item in currentRegionItems"
                :key="recommendationKey(item)"
                class="recommend-card"
              >
                <div class="card-cover-wrap cover-bg-wrap" :style="coverWrapStyle(item)">
                  <a
                    v-if="recommendationImage(item) && recommendationPrimaryLink(item)"
                    class="card-cover-link"
                    :href="recommendationPrimaryLink(item)"
                    target="_blank"
                    rel="noreferrer"
                  >
                    <img
                      :src="recommendationImage(item)"
                      class="card-cover"
                      :class="{ poster: inferItemType(item) !== 'game' }"
                      :alt="recommendationTitle(item)"
                      @error="handleImgError($event, item)"
                    />
                  </a>
                  <img
                    v-else-if="recommendationImage(item)"
                    :src="recommendationImage(item)"
                    class="card-cover"
                    :class="{ poster: inferItemType(item) !== 'game' }"
                    :alt="recommendationTitle(item)"
                    @error="handleImgError($event, item)"
                  />
                  <div v-else class="card-cover empty-cover">暂无图片</div>
                  <div class="rank-badge">#{{ item.rank }}</div>
                </div>

                <div class="card-body">
                  <a
                    v-if="recommendationPrimaryLink(item)"
                    class="card-title"
                    :href="recommendationPrimaryLink(item)"
                    target="_blank"
                    rel="noreferrer"
                  >
                    {{ recommendationTitle(item) }}
                  </a>
                  <div v-else class="card-title static">{{ recommendationTitle(item) }}</div>

                  <div class="card-meta">{{ recommendationMetaLine1(item) }}</div>
                  <div class="card-meta muted">{{ recommendationMetaLine2(item) }}</div>
                  <div class="card-desc">{{ recommendationDescription(item) }}</div>
                  <button class="tiny-link-btn" @click="openFullInfo(item)">查看完整信息</button>
                  <div class="source-line">{{ sourcePrefix }}{{ zhSourceLabel(item) }}</div>
                  <div class="weight-row">
                    <span v-for="w in explainWeights(item)" :key="`${recommendationKey(item)}-${w.label}`" class="weight-chip">
                      {{ w.label }} {{ w.value }}
                    </span>
                  </div>

                  <div v-if="displayMode === 'detail'" class="reason-box">
                    {{ buildReason(item) }}
                  </div>
                </div>
              </article>
            </div>
          </section>
        </template>
      </section>

      <section v-else-if="currentTab === 'personal'" class="panel-section">
        <div class="compact-card personal-panel">
          <div class="content-switch with-gap">
            <button
              v-for="item in PERSONAL_TYPES"
              :key="item.value"
              :class="['type-pill', { active: personalType === item.value }]"
              @click="personalType = item.value"
            >
              {{ item.label }}
            </button>
          </div>

          <template v-if="personalType === 'game'">
            <div class="search-row center">
              <label class="field-label">Steam64 ID</label>
              <input
                :key="`personal-steam-input-${normalizedUiLang}`"
                v-model="steamAccountInput"
                class="search-input"
                placeholder="输入 17 位 Steam64 ID"
                @keyup.enter="loadSteamPersonalized"
              />
              <button
                v-if="currentUser?.steam_id"
                class="ghost-btn"
                @click="steamAccountInput = String(currentUser.steam_id || '')"
              >
                使用已绑定账号
              </button>
              <button class="primary-btn" :disabled="steamLoading" @click="loadSteamPersonalized">
                {{ steamLoading ? '生成中...' : '生成推荐' }}
              </button>
            </div>
            <div v-if="currentUser?.steam_id" class="timing-line">已绑定 Steam64 ID：{{ currentUser.steam_id }}</div>
            <div class="timing-line">Steam 个性推荐耗时：{{ formatElapsedMs(steamPersonalElapsedMs) }}</div>
            <div v-if="steamRuntimeText" class="timing-line">{{ steamRuntimeText }}</div>
            <div class="compact-note">{{ personalCurrentMessage }}</div>

            <div v-if="steamProfile" class="profile-bar">
              <img
                v-if="steamProfile.avatarfull"
                :src="steamProfile.avatarfull"
                class="profile-avatar"
                alt="avatar"
              />
              <div class="profile-main">
                <div class="profile-name">{{ steamProfile.personaname || steamProfile.steamid }}</div>
                <div class="profile-meta">
                  <span>SteamID {{ steamProfile.steamid }}</span>
                  <span>已匹配 {{ steamProfile.matched_owned_count }} 款</span>
                  <span>近两周活跃 {{ steamProfile.recent_local_count }} 款</span>
                </div>
              </div>
            </div>

            <div v-if="steamDbCheck || steamSeedCards.length" class="seed-section">
              <div class="section-head simple">
                <h3>来源作品与数据库校验</h3>
                <button class="ghost-btn" @click="steamSeedExpanded = !steamSeedExpanded">
                  {{ steamSeedExpanded ? '收起' : '展开' }}
                </button>
              </div>
              <div v-if="steamDbCheck && steamSeedExpanded" class="notice-line">
                <span v-if="steamDbCheck.all_seed_games_in_db">
                  种子游戏数据库校验通过（{{ steamDbCheck.card_count }}/{{ steamDbCheck.seed_count }}）
                </span>
                <span v-else>
                  存在未命中本地数据库的种子游戏，请继续补齐映射。
                </span>
              </div>

              <div v-if="steamSeedCards.length && steamSeedExpanded" class="seed-grid">
                <article v-for="item in steamSeedCards" :key="item.app_id" class="recommend-card seed-card">
                  <div class="card-cover-wrap cover-bg-wrap" :style="coverWrapStyle(item)">
                    <a
                      v-if="recommendationImage(item)"
                      class="card-cover-link"
                      :href="`https://store.steampowered.com/app/${item.app_id}`"
                      target="_blank"
                      rel="noreferrer"
                    >
                      <img
                        :src="recommendationImage(item)"
                        class="card-cover"
                        :alt="item.name"
                        @error="handleImgError($event, item)"
                      />
                    </a>
                    <div v-else class="card-cover empty-cover">暂无图片</div>
                    <div class="rank-badge seed">种子</div>
                  </div>

                  <div class="card-body">
                    <a
                      class="card-title"
                      :href="`https://store.steampowered.com/app/${item.app_id}`"
                      target="_blank"
                      rel="noreferrer"
                    >
                      {{ item.name }}
                    </a>
                    <div class="card-meta">{{ seedCardGenre(item) }}</div>
                    <div class="card-meta muted">
                      {{ seedPlaytimeMeta(item) }}
                    </div>
                    <div class="card-desc">{{ seedCardDescription(item) }}</div>
                    <button class="tiny-link-btn" @click="openFullInfo(item)">查看完整信息</button>
                    <div class="source-line">{{ sourcePrefix }}{{ zhSourceLabel(item) }}</div>
                  </div>
                </article>
              </div>
            </div>

            <template v-if="personalCurrentItems.length">
              <div class="section-head section-top-gap">
                <h3>个性推荐</h3>
                <div class="region-tabs">
                  <button
                    v-for="region in REGION_OPTIONS"
                    :key="`steam-${region.value}`"
                    :class="['region-btn', region.value, { active: personalRegion === region.value }]"
                    @click="personalRegion = region.value"
                  >
                    {{ region.label }}
                  </button>
                </div>
              </div>

              <div class="recommend-grid">
                <article
                  v-for="item in personalCurrentItems"
                  :key="`personal-${recommendationKey(item)}`"
                  class="recommend-card"
                >
                  <div class="card-cover-wrap cover-bg-wrap" :style="coverWrapStyle(item)">
                    <a
                      v-if="recommendationImage(item) && recommendationPrimaryLink(item)"
                      class="card-cover-link"
                      :href="recommendationPrimaryLink(item)"
                      target="_blank"
                      rel="noreferrer"
                    >
                      <img
                        :src="recommendationImage(item)"
                        class="card-cover"
                        :class="{ poster: inferItemType(item) !== 'game' }"
                        :alt="recommendationTitle(item)"
                        @error="handleImgError($event, item)"
                      />
                    </a>
                    <img
                      v-else-if="recommendationImage(item)"
                      :src="recommendationImage(item)"
                      class="card-cover"
                      :class="{ poster: inferItemType(item) !== 'game' }"
                      :alt="recommendationTitle(item)"
                      @error="handleImgError($event, item)"
                    />
                    <div v-else class="card-cover empty-cover">暂无图片</div>
                    <div class="rank-badge">#{{ item.rank }}</div>
                  </div>

                  <div class="card-body">
                    <a
                      v-if="recommendationPrimaryLink(item)"
                      class="card-title"
                      :href="recommendationPrimaryLink(item)"
                      target="_blank"
                      rel="noreferrer"
                    >
                      {{ recommendationTitle(item) }}
                    </a>
                    <div v-else class="card-title static">{{ recommendationTitle(item) }}</div>

                    <div class="card-meta">{{ recommendationMetaLine1(item) }}</div>
                    <div class="card-meta muted">{{ recommendationMetaLine2(item) }}</div>
                    <div class="card-desc">{{ recommendationDescription(item) }}</div>
                    <button class="tiny-link-btn" @click="openFullInfo(item)">查看完整信息</button>
                    <div class="source-line">{{ sourcePrefix }}{{ zhSourceLabel(item) }}</div>
                    <div class="weight-row">
                      <span v-for="w in explainWeights(item)" :key="`${recommendationKey(item)}-${w.label}`" class="weight-chip">
                        {{ w.label }} {{ w.value }}
                      </span>
                    </div>

                    <div v-if="displayMode === 'detail'" class="reason-box">
                      {{ buildReason(item) }}
                    </div>
                  </div>
                </article>
              </div>
            </template>
          </template>

          <template v-else>
            <div class="search-row center">
              <label class="field-label">Bangumi 用户</label>
              <input
                :key="`personal-bangumi-input-${normalizedUiLang}`"
                v-model="bangumiUserInput"
                class="search-input"
                placeholder="输入 Bangumi 用户名或 ID"
                @keyup.enter="loadBangumiPersonalized"
              />
              <button
                v-if="currentUser?.bangumi_user"
                class="ghost-btn"
                @click="bangumiUserInput = String(currentUser.bangumi_user || '')"
              >
                使用已绑定账号
              </button>
              <button class="primary-btn" :disabled="bangumiLoading" @click="loadBangumiPersonalized">
                {{ bangumiLoading ? '加载中...' : '接入' }}
              </button>
            </div>
            <div v-if="currentUser?.bangumi_user" class="timing-line">已绑定 Bangumi：{{ currentUser.bangumi_user }}</div>
            <div class="timing-line">Bangumi 个性推荐耗时：{{ formatElapsedMs(bangumiPersonalElapsedMs) }}</div>

            <div v-if="bangumiProfile" class="notice-line">
              已接入 {{ bangumiProfile.bangumi_user }}（来源: {{ bangumiProfile.data_source || '未知' }}，动画种子: {{ bangumiProfile.anime_matched_seed_count || 0 }}/{{ bangumiProfile.anime_seed_total_count || 0 }}，漫画种子: {{ bangumiProfile.manga_matched_seed_count || 0 }}/{{ bangumiProfile.manga_seed_total_count || 0 }}）
            </div>

            <div class="compact-note">
              {{ personalCurrentMessage }}
            </div>

            <template v-if="personalCurrentItems.length">
              <div class="section-head section-top-gap">
                <h3>个性推荐</h3>
                <div class="region-tabs">
                  <button
                    v-for="region in REGION_OPTIONS"
                    :key="`bangumi-${region.value}`"
                    :class="['region-btn', region.value, { active: personalRegion === region.value }]"
                    @click="personalRegion = region.value"
                  >
                    {{ region.label }}
                  </button>
                </div>
              </div>

              <div class="recommend-grid">
                <article
                  v-for="item in personalCurrentItems"
                  :key="`personal-${recommendationKey(item)}`"
                  class="recommend-card"
                >
                  <div class="card-cover-wrap cover-bg-wrap" :style="coverWrapStyle(item)">
                    <a
                      v-if="recommendationImage(item) && recommendationPrimaryLink(item)"
                      class="card-cover-link"
                      :href="recommendationPrimaryLink(item)"
                      target="_blank"
                      rel="noreferrer"
                    >
                      <img
                        :src="recommendationImage(item)"
                        class="card-cover"
                        :alt="recommendationTitle(item)"
                        @error="handleImgError($event, item)"
                      />
                    </a>
                    <img
                      v-else-if="recommendationImage(item)"
                      :src="recommendationImage(item)"
                      class="card-cover"
                      :alt="recommendationTitle(item)"
                      @error="handleImgError($event, item)"
                    />
                    <div v-else class="card-cover empty-cover">暂无图片</div>
                    <div class="rank-badge">#{{ item.rank }}</div>
                  </div>

                  <div class="card-body">
                    <a
                      v-if="recommendationPrimaryLink(item)"
                      class="card-title"
                      :href="recommendationPrimaryLink(item)"
                      target="_blank"
                      rel="noreferrer"
                    >
                      {{ recommendationTitle(item) }}
                    </a>
                    <div v-else class="card-title static">{{ recommendationTitle(item) }}</div>

                    <div class="card-meta">{{ recommendationMetaLine1(item) }}</div>
                    <div class="card-meta muted">{{ recommendationMetaLine2(item) }}</div>
                    <div class="card-desc">{{ recommendationDescription(item) }}</div>
                    <button class="tiny-link-btn" @click="openFullInfo(item)">查看完整信息</button>
                    <div class="source-line">{{ sourcePrefix }}{{ zhSourceLabel(item) }}</div>
                    <div class="weight-row">
                      <span v-for="w in explainWeights(item)" :key="`${recommendationKey(item)}-${w.label}`" class="weight-chip">
                        {{ w.label }} {{ w.value }}
                      </span>
                    </div>

                    <div v-if="displayMode === 'detail'" class="reason-box">
                      {{ buildReason(item) }}
                    </div>
                  </div>
                </article>
              </div>
            </template>
          </template>
        </div>
      </section>

      <section v-else-if="currentTab === 'home'" class="panel-section">
        <div class="home-shell">
          <div class="home-hero">
            <div class="home-hero-main">
              <h1 class="home-title">{{ homeMainTitle }}</h1>
              <p class="home-subtitle">{{ homeSubTitle }}</p>
            </div>
            <div class="home-hero-art">
              <div class="home-orb orb-a"></div>
              <div class="home-orb orb-b"></div>
              <div class="home-orb orb-c"></div>
              <div class="home-grid"></div>
            </div>
          </div>

          <div class="compact-card assistant-panel home-assistant-panel">
            <div class="section-head simple">
              <h3>{{ assistantConsoleTitle }}</h3>
            </div>

            <div class="assistant-engine-row">
              <button
                :class="['type-pill', { active: assistantEngine === 'rule' }]"
                @click="selectAssistantEngine('rule')"
              >
                {{ ruleEngineLabel }}
              </button>
              <button
                :class="['type-pill', { active: assistantEngine === 'openai', unavailable: !openaiEnabled }]"
                @click="selectAssistantEngine('openai')"
              >
                OpenAI
              </button>
            </div>

            <div class="assistant-input-row">
              <input
                v-model="assistantInput"
                class="search-input assistant-input"
                :placeholder="assistantInputPlaceholder"
                @keyup.enter="sendAssistantMessage"
              />
              <button class="primary-btn" :disabled="assistantLoading" @click="sendAssistantMessage">
                {{ assistantLoading ? assistantSendingText : assistantSendText }}
              </button>
              <div class="assistant-session-actions">
                <button class="ghost-btn" @click="saveCurrentSession">{{ assistantSaveText }}</button>
                <button class="ghost-btn" @click="loadSessionByPrompt">{{ assistantLoadText }}</button>
                <button class="ghost-btn" @click="copySessionShareLink">{{ assistantCopyText }}</button>
                <button class="ghost-btn" @click="clearAssistantSession">{{ assistantClearText }}</button>
              </div>
            </div>
            <div class="timing-line">智能推荐耗时：{{ formatElapsedMs(assistantElapsedMs) }}</div>

            <div class="assistant-message-list">
              <article
                v-for="(turn, idx) in assistantTurnsOrdered"
                :key="`assistant-turn-${turn.id || idx}`"
                class="assistant-turn"
              >
                <div class="assistant-message user">
                  <div class="assistant-role">{{ assistantYouLabel }}</div>
                  <div v-if="turn.userText" class="assistant-text">{{ turn.userText }}</div>
                </div>

                <div class="assistant-message assistant">
                  <div class="assistant-role">{{ assistantRoleLabel }}</div>
                  <div v-if="turn.assistantText" class="assistant-text">{{ turn.assistantText }}</div>

                  <div v-if="turn.actions?.length" class="assistant-action-row">
                    <button
                      v-for="(action, aIdx) in turn.actions"
                      :key="`assistant-action-${idx}-${aIdx}`"
                      class="ghost-btn"
                      @click="applyAssistantAction(action)"
                    >
                      {{ assistantActionText }}
                    </button>
                  </div>

                  <div v-if="turn.recommendations?.length" class="recommend-grid assistant-recommend-grid">
                    <article
                      v-for="item in turn.recommendations"
                      :key="`assistant-rec-${recommendationKey(item)}`"
                      class="recommend-card"
                    >
                      <div class="card-cover-wrap cover-bg-wrap" :style="coverWrapStyle(item)">
                        <a
                          v-if="recommendationImage(item) && recommendationPrimaryLink(item)"
                          class="card-cover-link"
                          :href="recommendationPrimaryLink(item)"
                          target="_blank"
                          rel="noreferrer"
                        >
                          <img
                            :src="recommendationImage(item)"
                            class="card-cover"
                            :class="{ poster: inferItemType(item) !== 'game' }"
                            :alt="recommendationTitle(item)"
                            @error="handleImgError($event, item)"
                          />
                        </a>
                        <img
                          v-else-if="recommendationImage(item)"
                          :src="recommendationImage(item)"
                          class="card-cover"
                          :class="{ poster: inferItemType(item) !== 'game' }"
                          :alt="recommendationTitle(item)"
                          @error="handleImgError($event, item)"
                        />
                        <div v-else class="card-cover empty-cover">暂无图片</div>
                        <div class="rank-badge">#{{ item.rank }}</div>
                      </div>
                      <div class="card-body">
                        <a
                          v-if="recommendationPrimaryLink(item)"
                          class="card-title"
                          :href="recommendationPrimaryLink(item)"
                          target="_blank"
                          rel="noreferrer"
                        >
                          {{ recommendationTitle(item) }}
                        </a>
                        <div v-else class="card-title static">{{ recommendationTitle(item) }}</div>
                        <div class="card-meta">{{ recommendationMetaLine1(item) }}</div>
                        <div class="card-meta muted">{{ recommendationMetaLine2(item) }}</div>
                        <div class="card-desc">{{ recommendationDescription(item) }}</div>
                        <button class="tiny-link-btn" @click="openFullInfo(item)">查看完整信息</button>
                        <div class="source-line">{{ sourcePrefix }}{{ zhSourceLabel(item) }}</div>
                        <div class="weight-row">
                          <span v-for="w in explainWeights(item)" :key="`${recommendationKey(item)}-${w.label}`" class="weight-chip">
                            {{ w.label }} {{ w.value }}
                          </span>
                        </div>
                      </div>
                    </article>
                  </div>
                </div>
              </article>
            </div>
          </div>
        </div>
      </section>

      <section v-else-if="currentTab === 'distribution'" class="panel-section">
        <div class="compact-card stat-panel">
          <div class="content-switch with-gap">
            <button
              v-for="item in CONTENT_TYPES"
              :key="`dist-${item.value}`"
              :class="['type-pill', { active: distributionType === item.value }]"
              @click="changeDistributionType(item.value)"
            >
              {{ item.label }}分布
            </button>
          </div>

          <div class="content-switch with-gap">
            <button :class="['type-pill', { active: distributionViewMode === 'scatter' }]" @click="distributionViewMode = 'scatter'">散点视图</button>
            <button :class="['type-pill', { active: distributionViewMode === 'map' }]" @click="loadDistributionMap">数据地图</button>
            <label class="dist-filter-item cluster-inline">
              <span>聚类数</span>
              <input v-model.number="distributionClusterK" type="number" min="3" max="12" step="1" />
            </label>
          </div>

          <div class="search-row center distribution-search-row">
            <label class="field-label">{{ distributionLabel }}条目</label>
            <input
              v-model="distributionKeyword"
              class="search-input"
              :placeholder="distributionLocatePlaceholder"
              @keyup.enter="locateDistributionItem"
            />
            <button class="primary-btn" :disabled="distributionLoading" @click="locateDistributionItem">
              {{ distributionLoading ? '搜索中...' : '搜索候选' }}
            </button>
            <button class="ghost-btn" :disabled="distributionLoading" @click="reloadDistributionOnly">
              {{ distributionViewMode === 'map' ? '重算聚类' : '刷新分布' }}
            </button>
          </div>
          <div class="timing-line">分布查询耗时：{{ formatElapsedMs(distributionElapsedMs) }}</div>
          <div class="distribution-guide">
            <div class="distribution-guide-title">用户指南</div>
            <div class="distribution-guide-line">1. 散点视图用于看评分、热度、年份的整体分布，可通过筛选与定位快速找条目。</div>
            <div class="distribution-guide-line">2. 数据地图用于看聚类结果：相近点通常代表题材/受众更接近。</div>
            <div class="distribution-guide-line">3. 数据地图坐标固定为「评分标准化」与「热度标准化」，不受散点视图横纵轴切换影响。</div>
          </div>
          <div v-if="distributionShowSearchResults && distributionSearchResults.length" class="result-dropdown result-card-grid">
            <article
              v-for="item in distributionSearchResults"
              :key="`dist-${resultKey(item)}`"
              class="result-option result-card"
              @click="selectDistributionSearchItem(item)"
            >
              <div class="result-card-cover-wrap cover-bg-wrap" :style="coverWrapStyle(item)">
                <img
                  v-if="recommendationImage(item)"
                  :src="recommendationImage(item)"
                  class="result-card-cover"
                  :class="{ poster: inferItemType(item) !== 'game' }"
                  :alt="suggestionTitle(item)"
                  @error="handleImgError($event, item)"
                />
                <div v-else class="result-card-cover empty-cover">暂无图片</div>
              </div>
              <div class="result-card-body">
                <div class="result-title">{{ suggestionTitle(item) }}</div>
                <div class="result-desc">{{ suggestionMeta(item) }}</div>
                <div class="source-line">{{ sourcePrefix }}{{ zhSourceLabel(item) }}</div>
              </div>
            </article>
          </div>

          <div class="distribution-filter-grid">
            <label class="dist-filter-item">
              <span>评分区间</span>
              <div class="range-inline">
                <input v-model.number="distributionFilters.scoreMin" type="number" step="0.1" @change="reloadDistributionOnly" />
                <span>~</span>
                <input v-model.number="distributionFilters.scoreMax" type="number" step="0.1" @change="reloadDistributionOnly" />
              </div>
            </label>
            <label class="dist-filter-item">
              <span>热度下限</span>
              <input v-model.number="distributionFilters.popMin" type="number" step="1" @change="reloadDistributionOnly" />
            </label>
            <label class="dist-filter-item">
              <span>热度上限</span>
              <input v-model.number="distributionFilters.popMax" type="number" step="1" @change="reloadDistributionOnly" />
            </label>
            <label class="dist-filter-item">
              <span>年份区间</span>
              <div class="range-inline">
                <input v-model.number="distributionFilters.yearMin" type="number" step="1" @change="reloadDistributionOnly" />
                <span>~</span>
                <input v-model.number="distributionFilters.yearMax" type="number" step="1" @change="reloadDistributionOnly" />
              </div>
            </label>
            <label class="dist-filter-item">
              <span>显示点数</span>
              <input v-model.number="distributionFilters.maxPoints" type="number" step="100" min="500" max="8000" @change="reloadDistributionOnly" />
            </label>
          </div>

          <div class="stats-grid distribution-stats-grid">
            <div class="stat-card">
              <div class="stat-label">总条目</div>
              <div class="stat-value">{{ distributionStats.totalCount }}</div>
              <div class="stat-desc">数据库中该类型总量</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">筛选后</div>
              <div class="stat-value">{{ distributionStats.filteredCount }}</div>
              <div class="stat-desc">当前筛选条件命中</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">展示点数</div>
              <div class="stat-value">{{ distributionStats.sampledCount }}</div>
              <div class="stat-desc">散点图实际渲染数量</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">定位状态</div>
              <div class="stat-value">{{ distributionLocateStateLabel }}</div>
              <div class="stat-desc">
                {{ distributionTargetHint }}
              </div>
            </div>
          </div>

          <div class="distribution-canvas-wrap">
            <div class="distribution-axis-caption">
              <div v-if="distributionViewMode === 'scatter'" class="distribution-axis-toolbar">
                <label class="dist-filter-item axis-inline compact">
                  <span>横轴</span>
                  <select v-model="distributionXAxis">
                    <option v-for="op in DISTRIBUTION_AXIS_OPTIONS" :key="`x-cap-${op.value}`" :value="op.value">
                      {{ op.label }}
                    </option>
                  </select>
                </label>
                <label class="dist-filter-item axis-inline compact">
                  <span>纵轴</span>
                  <select v-model="distributionYAxis">
                    <option v-for="op in DISTRIBUTION_AXIS_OPTIONS" :key="`y-cap-${op.value}`" :value="op.value">
                      {{ op.label }}
                    </option>
                  </select>
                </label>
                <label class="switch-line">
                  <input v-model="distributionHideZeroPoints" type="checkbox" />
                  <span>过滤 0 值点</span>
                </label>
              </div>
              <div v-if="distributionViewMode === 'scatter'" class="distribution-axis-summary">
                横轴：{{ distributionAxis.xLabel }} ｜ 纵轴：{{ distributionAxis.yLabel }}
              </div>
              <div v-else class="distribution-axis-summary">
                数据地图坐标：横轴 = 评分标准化（Z-Score），纵轴 = 热度标准化（log 后 Z-Score）
              </div>
            </div>
            <svg v-if="distributionDisplayPoints.length" class="distribution-svg" viewBox="0 0 1000 620" preserveAspectRatio="xMidYMid meet">
              <rect x="44" y="22" width="912" height="560" rx="14" ry="14" class="plot-frame" />
              <line x1="52" y1="574" x2="948" y2="574" class="axis-main-line" />
              <line x1="52" y1="30" x2="52" y2="574" class="axis-main-line" />
              <line
                v-if="distributionAxis.zeroX !== null"
                :x1="distributionAxis.zeroX"
                y1="30"
                :x2="distributionAxis.zeroX"
                y2="574"
                class="axis-zero-line"
              />
              <line
                v-if="distributionAxis.zeroY !== null"
                x1="52"
                :y1="distributionAxis.zeroY"
                x2="948"
                :y2="distributionAxis.zeroY"
                class="axis-zero-line"
              />

              <g v-for="tick in distributionXTicks" :key="`xt-${tick.index}`">
                <line :x1="tick.cx" y1="574" :x2="tick.cx" y2="580" class="axis-tick-line" />
                <text :x="tick.cx" y="600" text-anchor="middle" class="axis-tick-text">{{ tick.label }}</text>
              </g>
              <g v-for="tick in distributionYTicks" :key="`yt-${tick.index}`">
                <line x1="46" :y1="tick.cy" x2="52" :y2="tick.cy" class="axis-tick-line" />
                <text x="42" :y="tick.cy + 4" text-anchor="end" class="axis-tick-text">{{ tick.label }}</text>
              </g>
              <text x="500" y="616" text-anchor="middle" class="axis-name-text">
                {{ distributionAxis.xLabel }}
              </text>
              <text x="16" y="302" text-anchor="middle" class="axis-name-text" transform="rotate(-90 16 302)">
                {{ distributionAxis.yLabel }}
              </text>

              <circle
                v-for="pt in distributionDisplayPoints"
                :key="`p-${pt.id}`"
                :cx="pt.cx"
                :cy="pt.cy"
                :r="pt.id === (distributionTarget && distributionTarget.id) ? 6.8 : 3.2"
                :style="{ cursor: pt.link_url ? 'pointer' : 'default' }"
                :class="[
                  'dist-dot',
                  { target: pt.id === (distributionTarget && distributionTarget.id) },
                  distributionViewMode === 'map' ? `cluster-${pt.cluster_id || 0}` : ''
                ]"
                @mouseenter="onDistributionPointEnter($event, pt)"
                @mousemove="onDistributionPointMove($event, pt)"
                @mouseleave="onDistributionPointLeave"
                @click="openDistributionPoint(pt)"
              />
              <circle
                v-if="distributionTargetPoint"
                :cx="distributionTargetPoint.cx"
                :cy="distributionTargetPoint.cy"
                r="10"
                class="dist-target-ring"
              />
            </svg>
            <div
              v-if="distributionDisplayPoints.length && distributionHoverPoint"
              class="dist-hover-card"
              :style="{ left: `${distributionHoverPos.x}px`, top: `${distributionHoverPos.y}px` }"
            >
              <div class="dist-hover-cover-wrap cover-bg-wrap" :style="coverWrapStyle(distributionHoverPoint)">
                <img
                  v-if="recommendationImage(distributionHoverPoint)"
                  :src="recommendationImage(distributionHoverPoint)"
                  :class="[
                    'dist-hover-cover',
                    {
                      poster: inferItemType(distributionHoverPoint) !== 'game',
                      game: inferItemType(distributionHoverPoint) === 'game'
                    }
                  ]"
                  :alt="recommendationTitle(distributionHoverPoint)"
                  @error="handleImgError($event, distributionHoverPoint)"
                />
                <div v-else class="dist-hover-cover empty-cover">暂无图片</div>
              </div>
              <div class="dist-hover-title">{{ recommendationTitle(distributionHoverPoint) }}</div>
            </div>
            <div v-if="!distributionDisplayPoints.length" class="compact-note">当前筛选下无数据点</div>
          </div>

          <div v-if="distributionViewMode === 'map' && distributionMapClusters.length" class="cluster-list">
            <button
              :class="['quick-chip', { active: selectedClusterId === '' }]"
              @click="selectedClusterId = ''"
            >
              全部
            </button>
            <button
              v-for="c in distributionMapClusters"
              :key="`cluster-${c.cluster_id}`"
              :class="['quick-chip', { active: String(c.cluster_id) === String(selectedClusterId) }]"
              @click="selectedClusterId = String(c.cluster_id)"
            >
              #{{ c.cluster_id + 1 }} {{ c.label }} ({{ c.count }})
            </button>
          </div>
        </div>
      </section>

      <section v-else-if="currentTab === 'forum'" class="panel-section">
        <ForumPanel
          :api-base="API_BASE"
          :auth-token="authToken"
          :current-user="currentUser"
          @auth-required="openAuthDialog('login')"
        />
      </section>

      <section v-else-if="currentTab === 'news'" class="panel-section">
        <NewsPanel
          :api-base="API_BASE"
          :auth-token="authToken"
          :current-user="currentUser"
          :ui-lang="currentUiLang"
          @auth-required="openAuthDialog('login')"
        />
      </section>

      <section v-else-if="currentTab === 'profile'" class="panel-section">
        <UserCenterPanel
          :api-base="API_BASE"
          :auth-token="authToken"
          :current-user="currentUser"
          mode="profile"
          @auth-required="openAuthDialog('login')"
          @user-updated="handleUserUpdated"
          @mailbox-updated="handleMailboxUpdated"
        />
      </section>

      <section v-else-if="currentTab === 'mailbox'" class="panel-section">
        <UserCenterPanel
          :api-base="API_BASE"
          :auth-token="authToken"
          :current-user="currentUser"
          mode="mailbox"
          @auth-required="openAuthDialog('login')"
          @user-updated="handleUserUpdated"
          @mailbox-updated="handleMailboxUpdated"
        />
      </section>

      <section v-else-if="currentTab === 'admin'" class="panel-section">
        <AdminPanel
          :api-base="API_BASE"
          :auth-token="authToken"
          :current-user="currentUser"
          @auth-required="openAuthDialog('login')"
        />
      </section>

      <section v-else-if="currentTab === 'user'" class="panel-section">
        <UserPublicPanel
          :api-base="API_BASE"
          :auth-token="authToken"
          :current-user="currentUser"
          @auth-required="openAuthDialog('login')"
        />
      </section>

      <section v-else class="panel-section">
        <div class="compact-card about-panel">
          <h3>关于本系统</h3>
          <p class="about-lead">
            跨地域 ACG 智能推荐与社区新闻门户聚焦动画、漫画、游戏三大内容域，
            提供推荐、社区讨论与新闻浏览的一体化入口。
          </p>

          <div class="about-kpi-grid">
            <div class="stat-card">
              <div class="stat-label">内容范围</div>
              <div class="stat-value">3 类</div>
              <div class="stat-desc">动画 / 漫画 / 游戏</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">翻译服务</div>
              <div class="stat-value">{{ aboutTranslatorLabel }}</div>
              <div class="stat-desc">全站中英日联动展示</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">推荐引擎</div>
              <div class="stat-value">{{ openaiEnabled ? '规则 + OpenAI' : '规则引擎' }}</div>
              <div class="stat-desc">离线结果 + 在线重排</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">门户能力</div>
              <div class="stat-value">论坛 + 新闻 + 邮箱</div>
              <div class="stat-desc">发帖评论、消息通知、管理员治理</div>
            </div>
          </div>

          <div class="about-section-grid">
            <article class="about-subcard">
              <h4>功能概览</h4>
              <ul>
                <li>第 1 步：在「相似推荐」输入条目名，获取同题材候选与解释性相似度。</li>
                <li>第 2 步：在「个性推荐」绑定 Steam / Bangumi 后直接拉取个性化结果。</li>
                <li>第 3 步：在「分布统计」观察评分、热度与聚类分层，用于验证推荐覆盖面。</li>
                <li>第 4 步：在「论坛 / 新闻」完成实验讨论、新闻追踪与站内协作闭环。</li>
                <li>第 5 步：在管理员面板更新算法结果文件，并对账号与内容做治理。</li>
              </ul>
            </article>

            <article class="about-subcard">
              <h4>实验结果（Baseline 对比）</h4>
              <ul>
                <li v-for="line in aboutExperimentHighlights" :key="`ab-exp-${line}`">
                  {{ line }}
                </li>
                <li v-for="item in aboutBenchmarkRows" :key="`bm-${item.title}`">
                  {{ item.title }}：RMSE {{ item.rmse }}，MAE {{ item.mae }}
                </li>
                <li v-if="aboutHybridRows.length">混合重排对照：{{ aboutHybridRows.join('；') }}</li>
                <li v-if="!aboutBenchmarkRows.length">模型对照数据将在后端实验汇总后自动展示。</li>
              </ul>
            </article>

            <article class="about-subcard about-connectivity-card">
              <div class="about-subcard-head">
                <h4>翻译 / 代理 / Bangumi 连通性</h4>
                <button class="ghost-btn about-refresh-btn" :disabled="aboutConnectivityLoading" @click="refreshAboutConnectivity">
                  {{ aboutConnectivityLoading ? '刷新中...' : '刷新状态' }}
                </button>
              </div>

              <div class="about-conn-list">
                <div class="about-conn-row">
                  <span class="about-conn-label">翻译服务</span>
                  <span :class="['about-status-badge', `is-${aboutTranslationStatus.kind}`]">
                    {{ aboutTranslationStatus.text }}
                  </span>
                </div>
                <div class="about-conn-detail">{{ aboutTranslationDetail }}</div>

                <div class="about-conn-row">
                  <span class="about-conn-label">代理状态</span>
                  <span :class="['about-status-badge', `is-${aboutProxyStatus.kind}`]">
                    {{ aboutProxyStatus.text }}
                  </span>
                </div>
                <div class="about-conn-detail">{{ aboutProxyDetail }}</div>

                <div class="about-conn-row">
                  <span class="about-conn-label">Bangumi 连通性</span>
                  <span :class="['about-status-badge', `is-${aboutBangumiStatus.kind}`]">
                    {{ aboutBangumiStatus.text }}
                  </span>
                </div>
                <div class="about-conn-detail">{{ aboutBangumiDetail }}</div>
              </div>

              <div v-if="aboutConnectivityError" class="about-conn-error">{{ aboutConnectivityError }}</div>
              <div class="about-conn-note">上次刷新：{{ aboutConnectivityUpdatedText }}</div>
            </article>
          </div>
        </div>
      </section>

      <el-dialog
        v-model="fullInfoDialogVisible"
        width="760px"
        :title="fullInfoDialogTitle"
        destroy-on-close
      >
        <div v-if="fullInfoDialogItem" class="full-info-dialog">
          <div class="full-info-cover-wrap cover-bg-wrap" :style="coverWrapStyle(fullInfoDialogItem)">
            <img
              v-if="recommendationImage(fullInfoDialogItem)"
              :src="recommendationImage(fullInfoDialogItem)"
              class="full-info-cover"
              :alt="fullInfoDialogTitle"
            />
            <div v-else class="full-info-cover empty-cover">暂无图片</div>
          </div>
          <div class="full-info-content">
            <div v-for="entry in fullInfoDialogFields" :key="entry.label" class="full-info-row">
              <div class="full-info-label">{{ entry.label }}</div>
              <div class="full-info-value">{{ entry.value }}</div>
            </div>
          </div>
        </div>
      </el-dialog>

      <el-dialog
        v-model="authDialogVisible"
        width="520px"
        :title="currentUser ? '账号中心' : authMode === 'login' ? '登录系统' : '注册用户'"
        destroy-on-close
      >
        <div v-if="currentUser" class="auth-panel">
          <div class="auth-user-card">
            <div class="auth-user-name">{{ currentUser.display_name }}</div>
            <div class="auth-user-meta">账号：{{ currentUser.username }} ｜ 角色：{{ currentUser.role === 'admin' ? '管理员' : '普通用户' }}</div>
            <div class="auth-user-meta">{{ currentUser.bio || '当前账号还没有简介。' }}</div>
          </div>
          <div class="auth-actions">
            <button class="ghost-btn" @click="logoutCurrentUser">退出登录</button>
          </div>
        </div>
        <div v-else class="auth-panel">
          <div class="content-switch with-gap">
            <button :class="['type-pill', { active: authMode === 'login' }]" @click="authMode = 'login'">登录</button>
            <button :class="['type-pill', { active: authMode === 'register' }]" @click="authMode = 'register'">注册</button>
          </div>
          <div class="auth-form-grid">
            <label class="dist-filter-item">
              <span>用户名</span>
              <input v-model="authForm.username" type="text" placeholder="仅支持小写字母、数字、下划线" />
            </label>
            <label class="dist-filter-item">
              <span>密码</span>
              <input v-model="authForm.password" type="password" placeholder="至少 6 位" />
            </label>
            <label v-if="authMode === 'register'" class="dist-filter-item">
              <span>显示名</span>
              <input v-model="authForm.displayName" type="text" placeholder="用于论坛与新闻显示" />
            </label>
          </div>
          <div class="auth-actions">
            <button class="primary-btn" :disabled="authSubmitting" @click="submitAuth">
              {{ authSubmitting ? '提交中...' : authMode === 'login' ? '确认登录' : '确认注册' }}
            </button>
          </div>
          <div class="auth-hint">
            演示账号：`demo / demo123456` ｜ 管理员：`admin / admin123456`
          </div>
        </div>
      </el-dialog>
    </main>
  </div>
</template>

<script setup>
import { computed, defineAsyncComponent, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'
import { uiLang, setUiLang, translateDomTree, translateUiText } from './ui_i18n'

const ForumPanel = defineAsyncComponent(() => import('./components/ForumPanel.vue'))
const NewsPanel = defineAsyncComponent(() => import('./components/NewsPanel.vue'))
const UserCenterPanel = defineAsyncComponent(() => import('./components/UserCenterPanel.vue'))
const AdminPanel = defineAsyncComponent(() => import('./components/AdminPanel.vue'))
const UserPublicPanel = defineAsyncComponent(() => import('./components/UserPublicPanel.vue'))

const API_BASE = 'http://127.0.0.1:5000/api'
const ASSISTANT_TIMEOUT_MS_RULE = 60000
const ASSISTANT_TIMEOUT_MS_OPENAI = 20000
const ABOUT_CONNECTIVITY_TIMEOUT_MS = 45000
const STEAM_PERSONAL_TIMEOUT_MS = 70000
const currentUiLang = uiLang

const normalizedUiLang = computed(() => {
  const raw = String(currentUiLang.value || '').trim().toLowerCase()
  return raw === 'en' || raw === 'ja' ? raw : 'zh'
})

const CURRENT_LANG_SHORT = {
  zh: '中文',
  en: 'EN',
  ja: '日'
}

const CURRENT_LANG_LABEL = {
  zh: '中文',
  en: 'English',
  ja: '日本語'
}

const UI_TEXT = {
  zh: {
    brand_short: 'ACG 门户',
    nav_home: '首页',
    nav_similar: '相似推荐',
    nav_personal: '个性推荐',
    nav_distribution: '分布统计',
    nav_forum: '论坛',
    nav_news: '新闻',
    nav_about: '关于',
    site_search_placeholder: '全站搜索：论坛、新闻、推荐',
    site_search_button: '全站搜',
    site_searching: '搜索中...',
    site_correction_prefix: '你是否想搜索：',
    site_no_summary: '无摘要',
    site_no_result: '没有找到匹配结果',
    login_register: '登录 / 注册',
    role_admin: '管理员',
    role_user: '用户',
    mailbox: '站内邮箱',
    profile: '个人中心',
    logout: '退出登录',
    home_main_title: '跨地域 ACG 智能推荐与社区新闻门户',
    home_sub_title: '在数据地图里，找到你的本命作品',
    assistant_console: '智能推荐工作台',
    rule_engine: '规则引擎',
    assistant_placeholder: '输入你的需求，例如：推荐和《CLANNAD》相似的动画',
    assistant_sending: '生成中...',
    assistant_send: '发送',
    assistant_save: '保存会话',
    assistant_load: '读取会话',
    assistant_copy: '复制分享链接',
    assistant_clear: '清除会话',
    assistant_you: '你',
    assistant_role: '助手',
    assistant_action: '打开对应相似推荐',
    personal_game_ready: '已生成游戏个性推荐。',
    personal_game_hint: '输入 Steam64 ID 或在个人中心绑定账号后生成游戏个性推荐。',
    personal_bangumi_hint_anime: '输入 Bangumi 用户名或 ID，或在个人中心绑定账号后生成动画个性推荐。',
    personal_bangumi_hint_manga: '输入 Bangumi 用户名或 ID，或在个人中心绑定账号后生成漫画个性推荐。',
    personal_region_empty: '该分区暂无推荐结果，可切换分区查看。',
    personal_not_supported: '当前仅支持动画/漫画个性化推荐。'
  },
  en: {
    brand_short: 'ACG Portal',
    nav_home: 'Home',
    nav_similar: 'Similar Recs',
    nav_personal: 'Personal Recs',
    nav_distribution: 'Stats',
    nav_forum: 'Forum',
    nav_news: 'News',
    nav_about: 'About',
    site_search_placeholder: 'Search all: forum, news, recs',
    site_search_button: 'Search',
    site_searching: 'Searching...',
    site_correction_prefix: 'Did you mean:',
    site_no_summary: 'No summary',
    site_no_result: 'No matching results',
    login_register: 'Sign In / Sign Up',
    role_admin: 'Admin',
    role_user: 'User',
    mailbox: 'Internal Mail',
    profile: 'Profile',
    logout: 'Logout',
    home_main_title: 'Cross-Region ACG Smart Recommendation, Community & News Portal',
    home_sub_title: 'Find your ultimate favorite through the data map.',
    assistant_console: 'Smart Recommendation Console',
    rule_engine: 'Rule Engine',
    assistant_placeholder: 'Tell me your need, e.g. anime similar to CLANNAD',
    assistant_sending: 'Generating...',
    assistant_send: 'Send',
    assistant_save: 'Save Session',
    assistant_load: 'Load Session',
    assistant_copy: 'Copy Link',
    assistant_clear: 'Clear Session',
    assistant_you: 'You',
    assistant_role: 'Assistant',
    assistant_action: 'Open Related Similar Recs',
    personal_game_ready: 'Game personalized recommendations generated.',
    personal_game_hint: 'Generate game personalized recommendations by entering Steam64 ID or binding it in Profile.',
    personal_bangumi_hint_anime: 'Generate anime personalized recommendations by entering Bangumi username/ID or binding it in Profile.',
    personal_bangumi_hint_manga: 'Generate manga personalized recommendations by entering Bangumi username/ID or binding it in Profile.',
    personal_region_empty: 'No recommendations in this region. Try another region.',
    personal_not_supported: 'Only anime/manga personalization is currently supported.'
  },
  ja: {
    brand_short: '',
    nav_home: 'ホーム',
    nav_similar: '類似',
    nav_personal: '個性',
    nav_distribution: '分析',
    nav_forum: '掲示板',
    nav_news: 'ニュース',
    nav_about: '情報',
    site_search_placeholder: '全体検索：フォーラム・ニュース・推薦',
    site_search_button: '検索',
    site_searching: '検索中...',
    site_correction_prefix: 'もしかして：',
    site_no_summary: '要約なし',
    site_no_result: '一致する結果はありません',
    login_register: 'ログイン',
    role_admin: '管理',
    role_user: '利用者',
    mailbox: 'メール',
    profile: 'マイページ',
    logout: '終了',
    home_main_title: '越境ACG推薦ポータル',
    home_sub_title: 'データマップで本命を探そう。',
    assistant_console: '推薦ワークベンチ',
    rule_engine: 'ルールエンジン',
    assistant_placeholder: '例：CLANNADに近いアニメを推薦',
    assistant_sending: '生成中...',
    assistant_send: '送信',
    assistant_save: '保存',
    assistant_load: '読込',
    assistant_copy: 'リンク',
    assistant_clear: '消去',
    assistant_you: 'あなた',
    assistant_role: 'アシスタント',
    assistant_action: '類似推薦を開く',
    personal_game_ready: 'ゲーム個性推薦を生成しました。',
    personal_game_hint: 'Steam64 ID を入力するか、マイページで連携してからゲーム個性推薦を生成します。',
    personal_bangumi_hint_anime: 'Bangumi ユーザー名/ID を入力するか、マイページで連携してからアニメ個性推薦を生成します。',
    personal_bangumi_hint_manga: 'Bangumi ユーザー名/ID を入力するか、マイページで連携してから漫画個性推薦を生成します。',
    personal_region_empty: 'この地域には推薦結果がありません。別の地域をお試しください。',
    personal_not_supported: '現在はアニメ/漫画の個性化推薦のみ対応しています。'
  }
}

const uiCopy = computed(() => UI_TEXT[normalizedUiLang.value] || UI_TEXT.zh)
const uiText = (key) => uiCopy.value?.[key] || UI_TEXT.zh[key] || ''

const currentUiLangShort = computed(() => CURRENT_LANG_SHORT[normalizedUiLang.value] || '中文')
const currentUiLangLabel = computed(() => CURRENT_LANG_LABEL[normalizedUiLang.value] || '中文')

function cycleUiLang() {
  const order = ['zh', 'en', 'ja']
  const currentIndex = Math.max(0, order.findIndex((code) => code === normalizedUiLang.value))
  setUiLang(order[(currentIndex + 1) % order.length])
}

const NAV_ITEMS_BASE = [
  { value: 'home', labelKey: 'nav_home' },
  { value: 'similar', labelKey: 'nav_similar' },
  { value: 'personal', labelKey: 'nav_personal' },
  { value: 'distribution', labelKey: 'nav_distribution' },
  { value: 'forum', labelKey: 'nav_forum' },
  { value: 'news', labelKey: 'nav_news' },
  { value: 'about', labelKey: 'nav_about' }
]
const navItems = computed(() => NAV_ITEMS_BASE.map((item) => ({ ...item, label: uiText(item.labelKey) })))

const siteSearchPlaceholder = computed(() => uiText('site_search_placeholder'))
const siteSearchButtonText = computed(() => uiText('site_search_button'))
const siteSearchingText = computed(() => uiText('site_searching'))
const siteCorrectionPrefix = computed(() => uiText('site_correction_prefix'))
const siteNoSummaryText = computed(() => uiText('site_no_summary'))
const siteNoResultText = computed(() => uiText('site_no_result'))
const topPrimaryLabel = computed(() => {
  if (!currentUser.value) return uiText('login_register')
  if (currentUser.value.role === 'admin') return uiText('role_admin')
  const roleText = uiText('role_user')
  if (normalizedUiLang.value === 'ja') return `${currentUser.value.display_name}`
  return `${currentUser.value.display_name} · ${roleText}`
})
const mailboxLabel = computed(() => uiText('mailbox'))
const profileLabel = computed(() => uiText('profile'))
const logoutLabel = computed(() => uiText('logout'))
const langCycleTitle = computed(() => {
  if (normalizedUiLang.value === 'en') return `Switch language (current: ${currentUiLangLabel.value})`
  if (normalizedUiLang.value === 'ja') return `言語切替（現在：${currentUiLangLabel.value}）`
  return `点击切换语言（当前：${currentUiLangLabel.value}）`
})
const homeMainTitle = computed(() => uiText('home_main_title'))
const homeSubTitle = computed(() => uiText('home_sub_title'))
const assistantConsoleTitle = computed(() => uiText('assistant_console'))
const ruleEngineLabel = computed(() => uiText('rule_engine'))
const assistantInputPlaceholder = computed(() => uiText('assistant_placeholder'))
const assistantSendingText = computed(() => uiText('assistant_sending'))
const assistantSendText = computed(() => uiText('assistant_send'))
const assistantSaveText = computed(() => uiText('assistant_save'))
const assistantLoadText = computed(() => uiText('assistant_load'))
const assistantCopyText = computed(() => uiText('assistant_copy'))
const assistantClearText = computed(() => uiText('assistant_clear'))
const assistantYouLabel = computed(() => uiText('assistant_you'))
const assistantRoleLabel = computed(() => uiText('assistant_role'))
const assistantActionText = computed(() => uiText('assistant_action'))
const sourcePrefix = computed(() => {
  if (normalizedUiLang.value === 'en') return 'CN source: '
  if (normalizedUiLang.value === 'ja') return '中国語ソース：'
  return '中文来源：'
})
const langText = (zh, en, ja) => {
  if (normalizedUiLang.value === 'en') return en
  if (normalizedUiLang.value === 'ja') return ja
  return zh
}

const CONTENT_TYPES = [
  { value: 'anime', label: '动画' },
  { value: 'manga', label: '漫画' },
  { value: 'game', label: '游戏' }
]

const PERSONAL_TYPES = [
  { value: 'anime', label: '动画推荐' },
  { value: 'manga', label: '漫画推荐' },
  { value: 'game', label: '游戏推荐' }
]

const REGION_OPTIONS = [
  { value: 'cn', label: '中文区' },
  { value: 'jp', label: '日文区' },
  { value: 'en', label: '英文区' }
]

const DISTRIBUTION_AXIS_OPTIONS = [
  { value: 'score', label: '评分' },
  { value: 'year', label: '年份' },
  { value: 'popularity_log', label: '热度（log）' },
  { value: 'popularity', label: '评分人数/热度（原值）' },
  { value: 'x', label: '评分（标准化）' },
  { value: 'y', label: '热度（标准化）' }
]

const TAB_CONFIG = {
  game: {
    labels: { zh: '游戏', en: 'Game', ja: 'ゲーム' },
    placeholders: {
      zh: '输入游戏名搜索',
      en: 'Search by game title',
      ja: 'ゲーム名で検索'
    },
    model: 'final',
    topn: 12
  },
  anime: {
    labels: { zh: '动画', en: 'Anime', ja: 'アニメ' },
    placeholders: {
      zh: '输入动画名搜索',
      en: 'Search by anime title',
      ja: 'アニメ名で検索'
    },
    model: 'final',
    topn: 12
  },
  manga: {
    labels: { zh: '漫画', en: 'Manga', ja: 'マンガ' },
    placeholders: {
      zh: '输入漫画名搜索',
      en: 'Search by manga title',
      ja: 'マンガ名で検索'
    },
    model: 'final',
    topn: 12
  }
}

const FLOW_TAG_FALLBACK = {
  anime: ['校园', '科幻', '日常', '恋爱', '悬疑', '奇幻', '热血', '治愈', '搞笑'],
  manga: ['校园', '恋爱', '冒险', '奇幻', '悬疑', '治愈', '热血', '科幻'],
  game: ['RPG', '冒险', '策略', '模拟', '生存', '解谜', '独立', '建造', '休闲']
}

const currentTab = ref('home')
const contentType = ref('anime')
const personalType = ref('anime')
const displayMode = ref('simple')
const topbarRef = ref(null)
const topNavRef = ref(null)
const topbarSearchRef = ref(null)
const topbarActionsRef = ref(null)
const topbarSearchWidthPx = ref(560)
let topbarResizeObserver = null
let topbarLayoutRaf = null

const TAB_HASH_MAP = {
  home: '#/home',
  similar: '#/similar',
  personal: '#/personal',
  distribution: '#/distribution',
  forum: '#/forum',
  news: '#/news',
  profile: '#/profile',
  mailbox: '#/mailbox',
  admin: '#/admin',
  about: '#/about'
}

function tabFromHash() {
  const hash = String(window.location.hash || '').trim().toLowerCase()
  if (!hash) return ''
  if (hash.startsWith('#/forum')) return 'forum'
  if (hash.startsWith('#/news')) return 'news'
  if (hash.startsWith('#/user/')) return 'user'
  if (hash.startsWith('#/mailbox')) return 'mailbox'
  if (hash.startsWith('#/mail')) return 'mailbox'
  if (hash.startsWith('#/profile')) return 'profile'
  if (hash.startsWith('#/admin')) return 'admin'
  if (hash.startsWith('#/similar')) return 'similar'
  if (hash.startsWith('#/personal')) return 'personal'
  if (hash.startsWith('#/distribution')) return 'distribution'
  if (hash.startsWith('#/about')) return 'about'
  if (hash.startsWith('#/home')) return 'home'
  return ''
}

function syncTabByHash() {
  const tab = tabFromHash()
  if (tab) currentTab.value = tab
}

function switchTab(tab) {
  currentTab.value = tab
  const nextHash = TAB_HASH_MAP[tab] || ''
  if (!nextHash) return
  if (tab === 'forum' && /^#\/forum\/post\/\d+$/i.test(String(window.location.hash || ''))) {
    return
  }
  if (window.location.hash !== nextHash) {
    window.location.hash = nextHash
  }
}

function resetTopNavScroll() {
  const el = topNavRef.value
  if (!el || typeof el.scrollLeft !== 'number') return
  if (el.scrollLeft !== 0) el.scrollLeft = 0
}

function navHasHorizontalOverflow() {
  const el = topNavRef.value
  if (!el) return false
  return (Number(el.scrollWidth || 0) - Number(el.clientWidth || 0)) > 2
}

function computeTopbarSearchMinWidth() {
  const lang = normalizedUiLang.value
  const base = lang === 'zh' ? 190 : 170
  const searchEl = topbarSearchRef.value
  if (!searchEl) return base
  const searchBtn = searchEl.querySelector('.topbar-search-btn')
  const btnWidth = Number(searchBtn?.offsetWidth || 72)
  const minInput = lang === 'zh' ? 90 : 80
  return Math.max(base, Math.round(btnWidth + minInput + 26))
}

function computeTopbarSearchDefaultWidth() {
  const host = topbarRef.value
  const actions = topbarActionsRef.value
  const hostWidth = Number(host?.clientWidth || window.innerWidth || 1360)
  const actionsWidth = Number(actions?.offsetWidth || 0)
  const langRatio = normalizedUiLang.value === 'zh' ? 0.34 : 0.39
  const signedOutBonus = currentUser.value ? 0 : 0.03
  const preferred = Math.round(hostWidth * (langRatio + signedOutBonus))
  const floor = normalizedUiLang.value === 'zh' ? 320 : 340
  const ceil = normalizedUiLang.value === 'zh' ? 700 : 760
  const boundedPreferred = Math.max(floor, Math.min(ceil, preferred))
  const reserveForLeft = normalizedUiLang.value === 'zh' ? 430 : 470
  const maxAllowed = Math.max(computeTopbarSearchMinWidth(), hostWidth - actionsWidth - reserveForLeft)
  return Math.max(computeTopbarSearchMinWidth(), Math.min(boundedPreferred, maxAllowed))
}

function applyTopbarSearchWidth(px) {
  const topbar = topbarRef.value
  if (!topbar) return
  const safe = Math.max(computeTopbarSearchMinWidth(), Math.round(Number(px || 0)))
  topbarSearchWidthPx.value = safe
  topbar.style.setProperty('--topbar-search-width', `${safe}px`)
}

function recalcTopbarLayout() {
  const topbar = topbarRef.value
  const nav = topNavRef.value
  if (!topbar || !nav) return
  const defaultWidth = computeTopbarSearchDefaultWidth()
  const minWidth = computeTopbarSearchMinWidth()
  applyTopbarSearchWidth(defaultWidth)
  void topbar.offsetWidth

  if (!navHasHorizontalOverflow()) return
  let width = defaultWidth
  let guard = 0
  while (navHasHorizontalOverflow() && width > minWidth && guard < 48) {
    width -= 10
    applyTopbarSearchWidth(width)
    void topbar.offsetWidth
    guard += 1
  }
}

function scheduleTopbarLayoutRecalc() {
  if (topbarLayoutRaf) {
    window.cancelAnimationFrame(topbarLayoutRaf)
    topbarLayoutRaf = null
  }
  topbarLayoutRaf = window.requestAnimationFrame(() => {
    topbarLayoutRaf = null
    recalcTopbarLayout()
  })
}

const searchKeyword = ref('')
const searchResults = ref([])
const searching = ref(false)
const activeRegion = ref('cn')
const personalRegion = ref('cn')

const loading = ref(false)
const gameDetail = ref(null)
const gameRecommendData = ref(null)
const animeDetail = ref(null)
const animeRecommendData = ref(null)
const mangaDetail = ref(null)
const mangaRecommendData = ref(null)

const steamAccountInput = ref('')
const steamLoading = ref(false)
const steamRecommendData = ref(null)
const steamSeedExpanded = ref(false)

const bangumiUserInput = ref('')
const bangumiLoading = ref(false)
const bangumiRecommendData = ref(null)

const decisionLoading = ref(false)
const randomLoading = ref(false)
const currentYear = new Date().getFullYear()
const flowForm = ref({
  type: 'anime',
  keyword: '',
  yearMin: 2010,
  yearMax: currentYear,
  scoreMin: 7.0,
  scoreMax: 10.0
})
const flowTagOptionsByType = ref({
  anime: [],
  manga: [],
  game: []
})
const flowTagLoadedByType = ref({
  anime: false,
  manga: false,
  game: false
})
const flowTagLoading = ref(false)

const assistantInput = ref('')
const assistantLoading = ref(false)
const assistantMessages = ref([])
const assistantTurns = computed(() => {
  const turns = []
  let current = null
  for (const msg of assistantMessages.value) {
    const role = String(msg?.role || '').toLowerCase()
    if (role === 'user') {
      if (current) turns.push(current)
      current = {
        id: turns.length + 1,
        userText: String(msg?.text || ''),
        assistantText: '',
        recommendations: [],
        actions: []
      }
      continue
    }
    if (role === 'assistant') {
      if (!current) {
        current = {
          id: turns.length + 1,
          userText: '',
          assistantText: String(msg?.text || ''),
          recommendations: Array.isArray(msg?.recommendations) ? msg.recommendations : [],
          actions: Array.isArray(msg?.actions) ? msg.actions : []
        }
      } else {
        current.assistantText = String(msg?.text || '')
        current.recommendations = Array.isArray(msg?.recommendations) ? msg.recommendations : []
        current.actions = Array.isArray(msg?.actions) ? msg.actions : []
      }
      turns.push(current)
      current = null
    }
  }
  if (current) turns.push(current)
  return turns
})
const assistantTurnsOrdered = computed(() => [...assistantTurns.value].reverse())
const lastSavedSessionId = ref('')
const assistantEngine = ref('rule')
const openaiEnabled = ref(false)
const aboutHealth = ref(null)
const researchSummary = ref(null)
const aboutConnectivity = ref(null)
const aboutConnectivityLoading = ref(false)
const aboutConnectivityError = ref('')
const aboutConnectivityFetchedAtMs = ref(0)
const authToken = ref(localStorage.getItem('acg_auth_token') || '')
const currentUser = ref(null)
const unreadNotifyCount = ref(0)
const authDialogVisible = ref(false)
const authMode = ref('login')
const authSubmitting = ref(false)
const authForm = ref({
  username: '',
  password: '',
  displayName: ''
})
const similarSearchElapsedMs = ref(null)
const similarLoadElapsedMs = ref(null)
const steamPersonalElapsedMs = ref(null)
const bangumiPersonalElapsedMs = ref(null)
const assistantElapsedMs = ref(null)
const distributionElapsedMs = ref(null)
const fullInfoDialogVisible = ref(false)
const fullInfoDialogItem = ref(null)

const siteSearchKeyword = ref('')
const siteSearchOpen = ref(false)
const siteSearchSuggestions = ref([])
const siteSearchResults = ref([])
const siteSearchCorrection = ref('')
const siteSearching = ref(false)
const showSiteSearchDropdown = computed(() => {
  if (!siteSearchOpen.value) return false
  if (siteSearching.value) return true
  if (siteSearchCorrection.value) return true
  if (siteSearchSuggestions.value.length > 0) return true
  if (siteSearchResults.value.length > 0) return true
  return Boolean(String(siteSearchKeyword.value || '').trim())
})
let siteSuggestTimer = null
let notifyPollTimer = null
let uiI18nObserver = null
let uiI18nPending = false

const UI_I18N_OBSERVER_OPTIONS = {
  childList: true,
  subtree: true,
  characterData: true,
  attributes: true,
  attributeFilter: ['placeholder', 'title', 'aria-label', 'aria-placeholder']
}

function normalizeMetricValue(raw) {
  if (raw === null || raw === undefined || raw === '') return '--'
  const num = Number(raw)
  if (Number.isFinite(num)) return num.toFixed(4)
  return String(raw)
}

function runUiI18nTranslate() {
  translateDomTree(document.body, currentUiLang.value)
}

function scheduleUiI18nTranslate() {
  if (uiI18nPending) return
  uiI18nPending = true
  window.setTimeout(() => {
    uiI18nPending = false
    if (uiI18nObserver) uiI18nObserver.disconnect()
    runUiI18nTranslate()
    if (uiI18nObserver) uiI18nObserver.observe(document.body, UI_I18N_OBSERVER_OPTIONS)
  }, 0)
}

const distributionType = ref('anime')
const distributionKeyword = ref('')
const distributionTargetId = ref('')
const distributionSearchResults = ref([])
const distributionShowSearchResults = ref(false)
const distributionLoading = ref(false)
const distributionData = ref(null)
const distributionMapData = ref(null)
const distributionViewMode = ref('scatter')
const distributionClusterK = ref(8)
const distributionXAxis = ref('score')
const distributionYAxis = ref('popularity_log')
const distributionHideZeroPoints = ref(true)
const selectedClusterId = ref('')
const distributionHoverPoint = ref(null)
const distributionHoverPos = ref({ x: 16, y: 16 })
const distributionFilters = ref({
  scoreMin: 0,
  scoreMax: 10,
  popMin: 0,
  popMax: 1000000,
  yearMin: 0,
  yearMax: 2100,
  maxPoints: 2500
})

watch(contentType, () => {
  searchKeyword.value = ''
  searchResults.value = []
  activeRegion.value = 'cn'
  similarSearchElapsedMs.value = null
  similarLoadElapsedMs.value = null
  gameDetail.value = null
  gameRecommendData.value = null
  animeDetail.value = null
  animeRecommendData.value = null
  mangaDetail.value = null
  mangaRecommendData.value = null

  const nextType = normalizeFlowType(contentType.value)
  if (flowForm.value.type !== nextType) {
    flowForm.value.type = nextType
  }
  flowForm.value.scoreMin = nextType === 'game' ? 0 : 7
  flowForm.value.scoreMax = 10
  flowForm.value.keyword = ''
  loadFlowTagOptions(nextType, { silent: true })
})

watch(personalType, () => {
  personalRegion.value = 'cn'
})

watch(
  () => flowForm.value.type,
  async (next, prev) => {
    const normalized = normalizeFlowType(next)
    if (normalized !== next) {
      flowForm.value.type = normalized
      return
    }
    if (prev && normalized !== prev) {
      flowForm.value.keyword = ''
    }
    await loadFlowTagOptions(normalized, { silent: true })
  }
)

watch(currentTab, async (tab) => {
  if (tab === 'distribution' && !distributionData.value && !distributionLoading.value) {
    await loadDistribution({ resetFilter: true })
  }
  if (tab === 'about') {
    await loadAboutConnectivity({ silent: true })
  }
})

watch(currentUiLang, () => {
  scheduleUiI18nTranslate()
  nextTick(() => {
    scheduleTopbarLayoutRecalc()
  })
})

function authHeaderConfig() {
  return authToken.value ? { Authorization: `Bearer ${authToken.value}` } : {}
}

function applyBoundPersonalAccounts() {
  const user = currentUser.value || {}
  const boundSteam = String(user.steam_id || '').trim()
  const boundBangumi = String(user.bangumi_user || '').trim()
  if (boundSteam && !String(steamAccountInput.value || '').trim()) {
    steamAccountInput.value = boundSteam
  }
  if (boundBangumi && !String(bangumiUserInput.value || '').trim()) {
    bangumiUserInput.value = boundBangumi
  }
}

async function fetchSiteSuggestions() {
  const q = String(siteSearchKeyword.value || '').trim()
  if (!q) {
    siteSearchSuggestions.value = []
    siteSearchCorrection.value = ''
    return
  }
  try {
    const res = await axios.get(`${API_BASE}/search/suggest`, {
      params: { q, limit: 8 },
      timeout: 15000
    })
    const nextSuggestions = Array.isArray(res.data?.suggestions) ? res.data.suggestions : []
    siteSearchSuggestions.value = Array.from(new Set(nextSuggestions.map((x) => String(x || '').trim()).filter(Boolean)))
    siteSearchCorrection.value = String(res.data?.corrected_query || '').trim()
  } catch (err) {
    siteSearchSuggestions.value = []
  }
}

function onSiteSearchInput() {
  const q = String(siteSearchKeyword.value || '').trim()
  if (!q) {
    siteSearchOpen.value = false
    siteSearchSuggestions.value = []
    siteSearchResults.value = []
    siteSearchCorrection.value = ''
    if (siteSuggestTimer) {
      window.clearTimeout(siteSuggestTimer)
      siteSuggestTimer = null
    }
    return
  }
  siteSearchOpen.value = true
  if (siteSuggestTimer) window.clearTimeout(siteSuggestTimer)
  siteSuggestTimer = window.setTimeout(() => {
    fetchSiteSuggestions()
  }, 220)
}

function onSiteSearchFocus() {
  const q = String(siteSearchKeyword.value || '').trim()
  if (!q && !siteSearchResults.value.length) {
    siteSearchOpen.value = false
    return
  }
  siteSearchOpen.value = true
  if (q && !siteSearchSuggestions.value.length) {
    fetchSiteSuggestions()
  }
}

async function runSiteSearch(keywordOverride = '') {
  const query = String(keywordOverride || siteSearchKeyword.value || '').trim()
  if (!query) return
  siteSearchKeyword.value = query
  siteSearching.value = true
  siteSearchOpen.value = true
  try {
    const res = await axios.get(`${API_BASE}/search/site`, {
      params: { q: query, page_size: 14 },
      timeout: 30000
    })
    const rawResults = Array.isArray(res.data?.results) ? res.data.results : []
    const seenResultKeys = new Set()
    siteSearchResults.value = rawResults.filter((row) => {
      const title = String(row?.title || '').trim().toLowerCase()
      const meta = String(row?.meta || '').trim().toLowerCase()
      const entity = String(row?.entity_type || '').trim()
      const key = `${entity}::${title || meta}`
      if (!title || seenResultKeys.has(key)) return false
      seenResultKeys.add(key)
      return true
    })
    const nextSuggestions = Array.isArray(res.data?.suggestions) ? res.data.suggestions : siteSearchSuggestions.value
    siteSearchSuggestions.value = Array.from(new Set(nextSuggestions.map((x) => String(x || '').trim()).filter(Boolean)))
    siteSearchCorrection.value = String(res.data?.corrected_query || '').trim()
  } catch (err) {
    siteSearchResults.value = []
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '全站搜索失败'))
  } finally {
    siteSearching.value = false
  }
}

async function openSiteSearchResult(item) {
  if (!item) return
  const kind = String(item.entity_type || '')
  const id = Number(item.id || 0)
  if (kind === 'forum_post' && id > 0) {
    currentTab.value = 'forum'
    window.location.hash = `#/forum/post/${id}`
  } else if (kind === 'news_item' && id > 0) {
    currentTab.value = 'news'
    window.location.hash = `#/news/item/${id}`
  } else if (kind === 'content_item') {
    const ctype = String(item.content_type || 'anime')
    const title = String(item.title || '').trim()
    if (!title) return
    currentTab.value = 'similar'
    contentType.value = ['game', 'anime', 'manga'].includes(ctype) ? ctype : 'anime'
    await loadByKeyword(title)
  }
  siteSearchOpen.value = false
}

function handleGlobalClick(event) {
  const target = event?.target
  if (!target || !(target instanceof Element)) return
  if (!target.closest('.topbar-search')) {
    siteSearchOpen.value = false
  }
}

async function loadNotificationSummary({ silent = true } = {}) {
  if (!authToken.value || !currentUser.value) {
    unreadNotifyCount.value = 0
    return
  }
  try {
    const res = await axios.get(`${API_BASE}/notifications/summary`, {
      headers: authHeaderConfig(),
      timeout: 10000
    })
    unreadNotifyCount.value = Number(res.data?.unread_total || 0)
  } catch (err) {
    if (!silent) {
      ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '提醒加载失败'))
    }
  }
}

function startNotifyPolling() {
  if (notifyPollTimer) {
    window.clearInterval(notifyPollTimer)
    notifyPollTimer = null
  }
  if (!currentUser.value || !authToken.value) return
  loadNotificationSummary({ silent: true })
  notifyPollTimer = window.setInterval(() => {
    loadNotificationSummary({ silent: true })
  }, 20000)
}

function stopNotifyPolling() {
  if (notifyPollTimer) {
    window.clearInterval(notifyPollTimer)
    notifyPollTimer = null
  }
}

function openAuthDialog(mode = 'login') {
  authMode.value = mode
  authDialogVisible.value = true
}

function handleTopRightPrimaryClick() {
  if (!currentUser.value) {
    openAuthDialog('login')
    return
  }
  if (currentUser.value.role === 'admin') {
    openAdminPage()
    return
  }
  openProfilePage()
}

function openProfilePage() {
  if (!currentUser.value) {
    openAuthDialog('login')
    return
  }
  switchTab('profile')
}

function openMailboxPage() {
  if (!currentUser.value) {
    openAuthDialog('login')
    return
  }
  switchTab('mailbox')
}

function openAdminPage() {
  if (!currentUser.value) {
    openAuthDialog('login')
    return
  }
  if (currentUser.value.role !== 'admin') {
    ElMessage.warning('仅管理员可进入管理面板')
    return
  }
  switchTab('admin')
}

function handleUserUpdated(user) {
  if (!user) return
  currentUser.value = { ...(currentUser.value || {}), ...user }
  applyBoundPersonalAccounts()
  startNotifyPolling()
  resetTopNavScroll()
  scheduleTopbarLayoutRecalc()
}

function handleMailboxUpdated(unreadCount) {
  const count = Number(unreadCount)
  if (Number.isFinite(count) && count >= 0) {
    unreadNotifyCount.value = Math.trunc(count)
  }
  loadNotificationSummary({ silent: true })
}

async function loadCurrentUser() {
  if (!authToken.value) {
    currentUser.value = null
    return
  }
  try {
    const res = await axios.get(`${API_BASE}/auth/me`, {
      headers: authHeaderConfig()
    })
    currentUser.value = res.data?.user || null
    applyBoundPersonalAccounts()
    startNotifyPolling()
    resetTopNavScroll()
    scheduleTopbarLayoutRecalc()
    if (!currentUser.value) {
      authToken.value = ''
      localStorage.removeItem('acg_auth_token')
      stopNotifyPolling()
      unreadNotifyCount.value = 0
    }
  } catch (err) {
    authToken.value = ''
    currentUser.value = null
    localStorage.removeItem('acg_auth_token')
    stopNotifyPolling()
    unreadNotifyCount.value = 0
  }
}

async function loadAboutConnectivity({ silent = true, force = false } = {}) {
  if (aboutConnectivityLoading.value) return
  const now = Date.now()
  if (!force && aboutConnectivity.value && (now - aboutConnectivityFetchedAtMs.value) < 45000) {
    return
  }

  aboutConnectivityLoading.value = true
  aboutConnectivityError.value = ''
  try {
    const res = await axios.get(`${API_BASE}/about/connectivity`, { timeout: ABOUT_CONNECTIVITY_TIMEOUT_MS })
    if (!res.data?.success) {
      throw new Error(res.data?.message || '连通性状态加载失败')
    }
    aboutConnectivity.value = res.data || null
    aboutConnectivityFetchedAtMs.value = Date.now()
  } catch (err) {
    const msg = localizeApiMessage(err?.response?.data?.message || err?.message || '连通性状态加载失败')
    aboutConnectivityError.value = msg
    try {
      const health = await axios.get(`${API_BASE}/health`, { timeout: 6000 })
      aboutHealth.value = health?.data || aboutHealth.value
    } catch (_) {
      // ignore fallback refresh errors
    }
    if (!silent) {
      ElMessage.error(msg)
    }
  } finally {
    aboutConnectivityLoading.value = false
  }
}

function refreshAboutConnectivity() {
  loadAboutConnectivity({ silent: false, force: true })
}

async function submitAuth() {
  authSubmitting.value = true
  try {
    const path = authMode.value === 'login' ? '/auth/login' : '/auth/register'
    const payload = authMode.value === 'login'
      ? {
          username: authForm.value.username,
          password: authForm.value.password
        }
      : {
          username: authForm.value.username,
          password: authForm.value.password,
          display_name: authForm.value.displayName
        }
    const res = await axios.post(`${API_BASE}${path}`, payload)
    authToken.value = res.data?.token || ''
    if (authToken.value) {
      localStorage.setItem('acg_auth_token', authToken.value)
    }
    currentUser.value = res.data?.user || null
    applyBoundPersonalAccounts()
    startNotifyPolling()
    authDialogVisible.value = false
    authForm.value = {
      username: '',
      password: '',
      displayName: ''
    }
    ElMessage.success(authMode.value === 'login' ? '登录成功' : '注册成功')
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '账号操作失败')
  } finally {
    authSubmitting.value = false
  }
}

async function logoutCurrentUser() {
  try {
    if (authToken.value) {
      await axios.post(`${API_BASE}/auth/logout`, {}, { headers: authHeaderConfig() })
    }
  } catch (err) {
    // ignore logout cleanup errors
  }
  authToken.value = ''
  currentUser.value = null
  authDialogVisible.value = false
  stopNotifyPolling()
  unreadNotifyCount.value = 0
  localStorage.removeItem('acg_auth_token')
  if (currentTab.value === 'profile' || currentTab.value === 'admin' || currentTab.value === 'mailbox') {
    switchTab('home')
  }
  ElMessage.success('已退出登录')
}

watch(
  () => currentUser.value,
  (user) => {
    if (!user && (currentTab.value === 'profile' || currentTab.value === 'admin' || currentTab.value === 'mailbox')) {
      switchTab('home')
    }
    if (user) {
      applyBoundPersonalAccounts()
      startNotifyPolling()
    } else {
      stopNotifyPolling()
      unreadNotifyCount.value = 0
    }
    if (currentTab.value === 'admin' && user?.role !== 'admin') {
      switchTab('profile')
    }
    resetTopNavScroll()
    scheduleTopbarLayoutRecalc()
  }
)

onMounted(async () => {
  syncTabByHash()
  resetTopNavScroll()
  scheduleTopbarLayoutRecalc()
  window.addEventListener('hashchange', syncTabByHash)
  window.addEventListener('click', handleGlobalClick)
  window.addEventListener('resize', scheduleTopbarLayoutRecalc)
  if ('ResizeObserver' in window) {
    topbarResizeObserver = new ResizeObserver(() => {
      scheduleTopbarLayoutRecalc()
    })
    if (topbarRef.value) topbarResizeObserver.observe(topbarRef.value)
    if (topNavRef.value) topbarResizeObserver.observe(topNavRef.value)
    if (topbarActionsRef.value) topbarResizeObserver.observe(topbarActionsRef.value)
  }
  uiI18nObserver = new MutationObserver(() => {
    scheduleUiI18nTranslate()
  })
  uiI18nObserver.observe(document.body, UI_I18N_OBSERVER_OPTIONS)
  scheduleUiI18nTranslate()
  loadFlowTagOptions(flowForm.value.type, { silent: true })
  try {
    const health = await axios.get(`${API_BASE}/health`, { timeout: 8000 })
    openaiEnabled.value = Boolean(health?.data?.agent?.openai_enabled)
    aboutHealth.value = health?.data || null
  } catch (err) {
    // ignore startup health error
  }

  try {
    const research = await axios.get(`${API_BASE}/research/summary`, { timeout: 12000 })
    researchSummary.value = research?.data || null
  } catch (err) {
    // ignore startup research error
  }

  try {
    await loadCurrentUser()
    if (currentTab.value === 'about') {
      await loadAboutConnectivity({ silent: true, force: true })
    }
  } catch (err) {
    // ignore startup auth/connectivity error
  }

  try {
    const query = new URLSearchParams(window.location.search)
    const sid = query.get('session') || localStorage.getItem('acg_last_session_id') || ''
    if (sid) {
      const res = await axios.get(`${API_BASE}/session/${encodeURIComponent(sid)}`)
      if (res.data?.success) {
        restoreSession(res.data.payload || {})
        lastSavedSessionId.value = sid
      }
    }
  } catch (err) {
    // ignore auto-load errors
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('hashchange', syncTabByHash)
  window.removeEventListener('click', handleGlobalClick)
  window.removeEventListener('resize', scheduleTopbarLayoutRecalc)
  if (topbarResizeObserver) {
    topbarResizeObserver.disconnect()
    topbarResizeObserver = null
  }
  if (topbarLayoutRaf) {
    window.cancelAnimationFrame(topbarLayoutRaf)
    topbarLayoutRaf = null
  }
  if (uiI18nObserver) {
    uiI18nObserver.disconnect()
    uiI18nObserver = null
  }
  stopNotifyPolling()
  if (siteSuggestTimer) {
    window.clearTimeout(siteSuggestTimer)
    siteSuggestTimer = null
  }
})

const aboutTranslatorLabel = computed(() => {
  const healthProvider = String(aboutHealth.value?.translator?.provider || '').toLowerCase()
  const connProvider = String(aboutConnectivity.value?.translation?.provider || '').toLowerCase()
  const provider = healthProvider && healthProvider !== 'none' ? healthProvider : connProvider
  const configured = Boolean(aboutHealth.value?.translator?.configured) || Boolean(aboutConnectivity.value?.translation?.configured)

  if (provider === 'tencent') {
    return configured
      ? langText('腾讯 API', 'Tencent API', 'Tencent API')
      : langText('腾讯 API（未配置）', 'Tencent API (Not Configured)', 'Tencent API（未設定）')
  }
  if (provider === 'baidu') {
    return configured
      ? langText('百度 API', 'Baidu API', 'Baidu API')
      : langText('百度 API（未配置）', 'Baidu API (Not Configured)', 'Baidu API（未設定）')
  }
  if (!provider || provider === 'none' || provider === 'null' || provider === 'undefined') {
    return langText('腾讯 API（未配置）', 'Tencent API (Not Configured)', 'Tencent API（未設定）')
  }
  return `${provider} API`
})

function asNonNegativeInt(value, fallback = 0) {
  const n = Number(value)
  if (!Number.isFinite(n)) return fallback
  return Math.max(0, Math.trunc(n))
}

function aboutProxyLine(label, row) {
  if (!row?.enabled) return `${label}: 未设置`
  const address = String(row?.value_masked || '').trim() || '--'
  const source = String(row?.source || '').trim() || 'ENV'
  return `${label}: ${address} (${source})`
}

const aboutConnectivityUpdatedText = computed(() => {
  const generatedAtSec = Number(aboutConnectivity.value?.generated_at || 0)
  if (Number.isFinite(generatedAtSec) && generatedAtSec > 0) {
    const d = new Date(generatedAtSec * 1000)
    if (!Number.isNaN(d.getTime())) return d.toLocaleString()
  }
  if (aboutConnectivityLoading.value) return '刷新中...'
  if (aboutConnectivityFetchedAtMs.value > 0) {
    const d = new Date(aboutConnectivityFetchedAtMs.value)
    if (!Number.isNaN(d.getTime())) return d.toLocaleString()
  }
  return '--'
})

const aboutTranslationStatus = computed(() => {
  const info = aboutConnectivity.value?.translation || {}
  const provider = String(info.provider || '').trim().toLowerCase()
  const configured = Boolean(info.configured)
  const onlineOk = asNonNegativeInt(info.online_ok)
  const onlineFail = asNonNegativeInt(info.online_fail)
  if (!configured || !provider || provider === 'none') {
    return { kind: 'muted', text: '未配置' }
  }
  if (onlineOk > 0) return { kind: 'ok', text: '在线可用' }
  if (onlineFail > 0) return { kind: 'warn', text: '调用异常' }
  return { kind: 'ok', text: '已配置' }
})

const aboutTranslationDetail = computed(() => {
  const info = aboutConnectivity.value?.translation || {}
  const provider = String(info.provider || '').trim().toLowerCase()
  const providerLabel = provider === 'tencent'
    ? '腾讯 API'
    : provider === 'baidu'
      ? '百度 API'
      : '未配置'
  const configuredText = info.configured ? '已配置' : '未配置'
  const onlineOk = asNonNegativeInt(info.online_ok)
  const onlineFail = asNonNegativeInt(info.online_fail)
  const inflight = asNonNegativeInt(info.inflight)
  const cacheSize = asNonNegativeInt(info.cache_size)
  return `${providerLabel}｜${configuredText}｜成功 ${onlineOk} 次，失败 ${onlineFail} 次，队列 ${inflight}，缓存 ${cacheSize}`
})

const aboutProxyStatus = computed(() => {
  const proxy = aboutConnectivity.value?.proxy || {}
  const clashOn = Boolean(proxy?.clash?.enabled)
  const translationOn = Boolean(proxy?.translation?.enabled)
  const bangumiOn = Boolean(proxy?.bangumi?.enabled)
  const enabledCount = [clashOn, translationOn, bangumiOn].filter(Boolean).length
  if (clashOn && translationOn && bangumiOn) return { kind: 'ok', text: '代理已贯通' }
  if (enabledCount > 0) return { kind: 'warn', text: '部分启用' }
  return { kind: 'muted', text: '未启用' }
})

const aboutProxyDetail = computed(() => {
  const proxy = aboutConnectivity.value?.proxy || {}
  return [
    aboutProxyLine('Clash', proxy?.clash),
    aboutProxyLine('翻译', proxy?.translation),
    aboutProxyLine('Bangumi', proxy?.bangumi),
  ].join('；')
})

const aboutBangumiStatus = computed(() => {
  const info = aboutConnectivity.value?.bangumi || {}
  if (!aboutConnectivity.value && aboutConnectivityLoading.value) {
    return { kind: 'info', text: '检测中' }
  }
  if (info.reachable) return { kind: 'ok', text: '可访问' }
  const message = String(info.message || '').toLowerCase()
  if (!message) return { kind: 'muted', text: '未检测' }
  if (message.includes('timeout') || message.includes('timed out')) {
    return { kind: 'warn', text: '请求超时' }
  }
  return { kind: 'error', text: '不可达' }
})

const aboutBangumiDetail = computed(() => {
  const info = aboutConnectivity.value?.bangumi || {}
  const statusCode = asNonNegativeInt(info.status_code)
  const latencyMs = asNonNegativeInt(info.latency_ms)
  const message = String(info.message || '--').trim() || '--'
  const proxyMasked = String(info.proxy_masked || '').trim()
  const codeText = statusCode > 0 ? `HTTP ${statusCode}` : 'HTTP --'
  const latencyText = latencyMs > 0 ? `${latencyMs} ms` : '--'
  return `${codeText}；延迟 ${latencyText}；${message}${proxyMasked ? `；代理 ${proxyMasked}` : ''}`
})

function feasibilityLabel(status) {
  if (status === 'ready') return '可直接实现'
  if (status === 'partial') return '可扩展实现'
  return '待补实现'
}

const aboutBenchmarkRows = computed(() => {
  const cards = Array.isArray(researchSummary.value?.model_benchmark_cards)
    ? researchSummary.value.model_benchmark_cards
    : []
  return cards.map((item, idx) => ({
    title: item?.title || item?.model || `模型${idx + 1}`,
    rmse: normalizeMetricValue(item?.rmse),
    mae: normalizeMetricValue(item?.mae)
  }))
})

function parseMetricNumber(raw) {
  const n = Number(raw)
  return Number.isFinite(n) ? n : null
}

function percentDrop(base, now) {
  if (!Number.isFinite(base) || !Number.isFinite(now) || base <= 0) return null
  return ((base - now) / base) * 100
}

const aboutHybridRows = computed(() => {
  const cards = Array.isArray(researchSummary.value?.hybrid_cards)
    ? researchSummary.value.hybrid_cards
    : []
  return cards
    .map((item, idx) => {
      const title = String(item?.title || item?.model || item?.name || `混合方案${idx + 1}`).trim()
      const consistency = item?.consistency ?? item?.structure_consistency ?? item?.consistency_score
      const crossRisk = item?.cross_genre_risk ?? item?.risk ?? item?.risk_score
      const details = []
      if (consistency !== null && consistency !== undefined && consistency !== '') {
        details.push(`结构一致率 ${normalizeMetricValue(consistency)}`)
      }
      if (crossRisk !== null && crossRisk !== undefined && crossRisk !== '') {
        details.push(`跨题材风险 ${normalizeMetricValue(crossRisk)}`)
      }
      if (details.length) return `${title}（${details.join('，')}）`
      return title
    })
    .filter(Boolean)
})

const aboutExperimentHighlights = computed(() => {
  const highlights = []
  const benchmarkCards = Array.isArray(researchSummary.value?.model_benchmark_cards)
    ? researchSummary.value.model_benchmark_cards
    : []
  const byName = {}
  for (const row of benchmarkCards) {
    const key = String(row?.title || row?.model || row?.name || '').toLowerCase()
    if (!key) continue
    byName[key] = row
  }
  const lightgcn = Object.keys(byName).find((k) => k.includes('lightgcn'))
  const featuregcn = Object.keys(byName).find((k) => k.includes('featuregcn'))
  const svd = Object.keys(byName).find((k) => k.includes('svd'))
  if (lightgcn && featuregcn) {
    const lightRmse = parseMetricNumber(byName[lightgcn]?.rmse)
    const featureRmse = parseMetricNumber(byName[featuregcn]?.rmse)
    const lightMae = parseMetricNumber(byName[lightgcn]?.mae)
    const featureMae = parseMetricNumber(byName[featuregcn]?.mae)
    const rmseGain = percentDrop(lightRmse, featureRmse)
    const maeGain = percentDrop(lightMae, featureMae)
    if (rmseGain !== null || maeGain !== null) {
      const parts = []
      if (rmseGain !== null) parts.push(`RMSE 下降 ${rmseGain.toFixed(2)}%`)
      if (maeGain !== null) parts.push(`MAE 下降 ${maeGain.toFixed(2)}%`)
      highlights.push(`FeatureGCN 相比 LightGCN：${parts.join('，')}。`)
    }
  }
  if (svd) {
    const svdRmse = normalizeMetricValue(byName[svd]?.rmse)
    const svdMae = normalizeMetricValue(byName[svd]?.mae)
    highlights.push(`SVD 作为经典 Baseline：RMSE ${svdRmse}，MAE ${svdMae}。`)
  }
  const hybridCards = Array.isArray(researchSummary.value?.hybrid_cards)
    ? researchSummary.value.hybrid_cards
    : []
  const currentHybrid = hybridCards.find((row) =>
    String(row?.title || row?.model || row?.name || '').toLowerCase().includes('current_filtered_v5')
  )
  const nlpOnly = hybridCards.find((row) =>
    String(row?.title || row?.model || row?.name || '').toLowerCase().includes('nlp_only')
  )
  if (currentHybrid) {
    const riskCurrent = parseMetricNumber(currentHybrid?.cross_genre_risk ?? currentHybrid?.risk ?? currentHybrid?.risk_score)
    if (riskCurrent !== null) {
      let sentence = `当前线上重排 current_filtered_v5 的跨题材风险为 ${(riskCurrent * 100).toFixed(2)}%。`
      const riskNlp = parseMetricNumber(nlpOnly?.cross_genre_risk ?? nlpOnly?.risk ?? nlpOnly?.risk_score)
      if (riskNlp !== null && riskNlp > 0) {
        sentence += ` 相比 nlp_only（${(riskNlp * 100).toFixed(2)}%）下降 ${percentDrop(riskNlp, riskCurrent)?.toFixed(2)}%。`
      }
      highlights.push(sentence)
    }
  }
  if (!highlights.length && benchmarkCards.length) {
    highlights.push('当前实验结果已完成 Baseline 与混合重排对照，详见下方指标明细。')
  }
  return highlights
})

const currentConfig = computed(() => TAB_CONFIG[contentType.value])
const currentLabel = computed(() => {
  const cfg = currentConfig.value || {}
  const labels = cfg.labels || {}
  return labels[normalizedUiLang.value] || labels.zh || '动画'
})
const currentPlaceholder = computed(() => {
  const cfg = currentConfig.value || {}
  const placeholders = cfg.placeholders || {}
  return placeholders[normalizedUiLang.value] || placeholders.zh || ''
})
const currentNameLabel = computed(() => {
  if (normalizedUiLang.value === 'en') return `${currentLabel.value} title`
  if (normalizedUiLang.value === 'ja') return `${currentLabel.value}名`
  return `${currentLabel.value}名称`
})
const currentTabTitle = computed(() => {
  if (normalizedUiLang.value === 'en') return `Similar ${currentLabel.value}`
  if (normalizedUiLang.value === 'ja') return `${currentLabel.value}の類似推薦`
  return `相似${currentLabel.value}`
})

const currentDetail = computed(() => {
  if (contentType.value === 'game') return gameDetail.value
  if (contentType.value === 'anime') return animeDetail.value
  return mangaDetail.value
})

const currentRecommendData = computed(() => {
  if (contentType.value === 'game') return gameRecommendData.value
  if (contentType.value === 'anime') return animeRecommendData.value
  return mangaRecommendData.value
})

const currentRegionItems = computed(() => currentRecommendData.value?.regions?.[activeRegion.value] || [])


const PLACEHOLDER_IMAGE = `data:image/svg+xml;charset=UTF-8,${encodeURIComponent(`
<svg xmlns="http://www.w3.org/2000/svg" width="480" height="360" viewBox="0 0 480 360">
  <rect width="100%" height="100%" fill="#dbe4ee" />
  <text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" fill="#7b8794" font-family="Arial, sans-serif" font-size="28">暂无图片</text>
</svg>` )}`

const extractUrlCandidates = (raw) => {
  const text = String(raw || '').trim()
  if (!text) return []

  let value = text
  if (value.startsWith('[')) {
    const matched = value.match(/https?:\/\/[^"'\]\s,]+|\/\/[^"'\]\s,]+/)
    if (matched?.[0]) value = matched[0]
  }

  value = value.replace(/^['"]|['"]$/g, '').trim()
  if (!value) return []

  if (value.startsWith('//')) {
    return [`https:${value}`, `http:${value}`]
  }

  if (/^http:\/\//i.test(value)) {
    return [value.replace(/^http:\/\//i, 'https://'), value]
  }

  if (/^https:\/\//i.test(value)) {
    return [value]
  }

  return [value]
}

const uniqueUrls = (list) => [...new Set(list.filter(Boolean))]

const toProxyCandidates = (url) => {
  const u = String(url || '').trim()
  if (!/^https?:\/\//i.test(u)) return [u].filter(Boolean)
  const proxy = `${API_BASE}/image/proxy?url=${encodeURIComponent(u)}`
  return [proxy, u]
}

const buildSteamImageCandidates = (appId) => {
  const id = String(appId || '').trim()
  if (!/^\d+$/.test(id)) return []
  return [
    `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/${id}/header.jpg`,
    `https://cdn.cloudflare.steamstatic.com/steam/apps/${id}/header.jpg`,
    `https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/${id}/capsule_616x353.jpg`,
    `https://cdn.cloudflare.steamstatic.com/steam/apps/${id}/capsule_616x353.jpg`
  ]
}

const buildImageCandidates = (item) => {
  if (!item) return []
  const baseCandidates = [
    item.header_image,
    item.poster_url,
    item.image_url,
    item.cover_url,
    item.cover,
    item.image,
    item.bgm_cover,
    item.mal_image,
    item.cs_cover
  ].flatMap(extractUrlCandidates)

  const gameFallbackCandidates = item.app_id
    ? buildSteamImageCandidates(item.app_id)
    : []

  const proxied = baseCandidates.flatMap(toProxyCandidates)
  return uniqueUrls([...proxied, ...gameFallbackCandidates])
}

const toCssImageUrl = (url) => {
  const src = String(url || '').trim()
  if (!src) return ''
  const safe = src
    .replace(/\\/g, '\\\\')
    .replace(/"/g, '\\"')
    .replace(/\r/g, '')
    .replace(/\n/g, '')
  return `url("${safe}")`
}

const coverWrapStyle = (itemOrUrl) => {
  const src = typeof itemOrUrl === 'string'
    ? String(itemOrUrl || '').trim()
    : recommendationImage(itemOrUrl)
  if (!src) return {}
  return { '--cover-bg-image': toCssImageUrl(src) }
}

const firstNonEmptyText = (...values) => {
  for (const value of values) {
    const text = String(value || '').trim()
    if (text) return text
  }
  return ''
}

const looksChineseEnough = (value) => {
  const text = String(value || '').trim()
  if (!text) return false
  const compact = text.replace(/\s+/g, '')
  const cjk = (compact.match(/[\u4e00-\u9fff]/g) || []).length
  return cjk >= Math.max(1, Math.floor(compact.length / 8))
}

const firstChineseLikeText = (...values) => {
  for (const value of values) {
    const text = String(value || '').trim()
    if (text && looksChineseEnough(text)) return text
  }
  return ''
}

const firstNonChineseText = (...values) => {
  for (const value of values) {
    const text = String(value || '').trim()
    if (text && !looksChineseEnough(text)) return text
  }
  return ''
}

const pickLocalizedField = (record, zhKeys = [], rawKeys = []) => {
  const item = record || {}
  const zhValues = zhKeys.map((key) => item?.[key])
  const rawValues = rawKeys.map((key) => item?.[key])
  if (normalizedUiLang.value === 'zh') {
    const chinesePreferred = firstChineseLikeText(...zhValues)
    if (chinesePreferred) return chinesePreferred
    return firstNonEmptyText(...zhValues, ...rawValues)
  }
  return firstNonEmptyText(...rawValues, ...zhValues)
}

const pickLocalizedTitle = (record) => {
  const item = record || {}
  const zhCandidates = [
    item.title_display_zh,
    item.name_zh,
    item.title_display,
    item.chinese_title,
    item.title_zh
  ]
  const rawCandidates = [
    item.name,
    item.title_raw,
    item.title_original,
    item.original_title,
    item.title_en,
    item.title_jp,
    item.title
  ]
  if (normalizedUiLang.value === 'zh') {
    return firstNonEmptyText(...zhCandidates, ...rawCandidates)
  }
  const preferredRaw = firstNonChineseText(...rawCandidates)
  if (preferredRaw) return preferredRaw
  const fallbackRaw = firstNonEmptyText(...rawCandidates)
  if (fallbackRaw && !looksChineseEnough(fallbackRaw)) return fallbackRaw
  return firstNonEmptyText(...rawCandidates, ...zhCandidates)
}

const uiNA = computed(() => (normalizedUiLang.value === 'en' ? 'N/A' : normalizedUiLang.value === 'ja' ? 'なし' : '暂无'))

const detailTitle = computed(() => pickLocalizedTitle(currentDetail.value))
const detailImage = computed(() => buildImageCandidates(currentDetail.value)[0] || '')
const detailDescription = computed(() => {
  const detail = currentDetail.value
  if (!detail) return ''
  return shortText(
    pickLocalizedField(
      detail,
      ['short_description_zh', 'description_zh', 'about_the_game_zh'],
      ['short_description', 'description', 'about_the_game']
    ),
    260
  )
})

const detailScoreLabel = computed(() => {
  if (contentType.value === 'game') {
    if (normalizedUiLang.value === 'en') return 'Approval Rate'
    if (normalizedUiLang.value === 'ja') return '高評価率'
    return '好评率'
  }
  if (normalizedUiLang.value === 'en') return 'Quality Score'
  if (normalizedUiLang.value === 'ja') return '品質スコア'
  return '质量分'
})
const detailScoreValue = computed(() => {
  const detail = currentDetail.value
  if (!detail) return '--'
  return contentType.value === 'game'
    ? formatPercent(detail.global_approval_rate)
    : safeDisplayScore(detail.quality_score)
})

const detailTags = computed(() => {
  const detail = currentDetail.value
  if (!detail) return []

  if (contentType.value === 'game') {
    return [
      detail.app_id ? `App ${detail.app_id}` : '',
      detail.total_review_count
        ? normalizedUiLang.value === 'en'
          ? `${Number(detail.total_review_count).toLocaleString()} reviews`
          : normalizedUiLang.value === 'ja'
            ? `${Number(detail.total_review_count).toLocaleString()}件のレビュー`
            : `${Number(detail.total_review_count).toLocaleString()} 评论`
        : '',
      shortText(pickLocalizedField(detail, ['genres_zh'], ['genres']), 18)
    ].filter(Boolean)
  }

  if (contentType.value === 'anime') {
    return [
      detail.year || '',
      detail.episodes
        ? normalizedUiLang.value === 'en'
          ? `${detail.episodes} eps`
          : normalizedUiLang.value === 'ja'
            ? `${detail.episodes}話`
            : `${detail.episodes} 集`
        : '',
      shortText(pickLocalizedField(detail, ['theme_text_zh'], ['theme_text']), 16)
    ].filter(Boolean)
  }

  return [
    detail.year || '',
    detail.volumes
      ? normalizedUiLang.value === 'en'
        ? `${detail.volumes} vols`
        : normalizedUiLang.value === 'ja'
          ? `${detail.volumes}巻`
          : `${detail.volumes} 卷`
      : '',
    shortText(pickLocalizedField(detail, ['tags_text_zh'], ['tags_text']), 16)
  ].filter(Boolean)
})

const detailInfoBlocks = computed(() => {
  const detail = currentDetail.value
  if (!detail) return []

  if (contentType.value === 'game') {
    const l = normalizedUiLang.value
    const labels = l === 'en'
      ? ['Developer', 'Publisher', 'Genres', 'Categories', 'CN Approval', 'EN Approval']
      : l === 'ja'
        ? ['開発', '販売', 'ジャンル', 'カテゴリ', '中国圏高評価率', '英語圏高評価率']
        : ['开发商', '发行商', '类型', '分类', '中文区好评率', '英文区好评率']
    return [
      { label: labels[0], value: pickLocalizedField(detail, ['developers_zh'], ['developers']) },
      { label: labels[1], value: pickLocalizedField(detail, ['publishers_zh'], ['publishers']) },
      { label: labels[2], value: shortText(pickLocalizedField(detail, ['genres_zh'], ['genres']), 72) },
      { label: labels[3], value: shortText(pickLocalizedField(detail, ['categories_zh'], ['categories']), 72) },
      { label: labels[4], value: formatPercent(detail.cn_approval_rate) },
      { label: labels[5], value: formatPercent(detail.en_approval_rate) }
    ]
  }

  if (contentType.value === 'anime') {
    const l = normalizedUiLang.value
    const labels = l === 'en'
      ? ['Studio', 'Themes', 'Bangumi', 'MAL', 'Year', 'Site Coverage']
      : l === 'ja'
        ? ['制作', 'テーマ', 'Bangumi', 'MAL', '年', 'サイトカバー']
        : ['制作', '题材', 'Bangumi', 'MAL', '年份', '站点覆盖']
    return [
      { label: labels[0], value: shortText(pickLocalizedField(detail, ['studio_text_zh', 'creator_text_zh'], ['studio_text', 'creator_text']), 72) },
      { label: labels[1], value: shortText(pickLocalizedField(detail, ['theme_text_zh', 'genres_text_zh'], ['theme_text', 'genres_text']), 72) },
      { label: labels[2], value: safeDisplayScore(detail.rating_bangumi) },
      { label: labels[3], value: safeDisplayScore(detail.rating_mal) },
      { label: labels[4], value: detail.year || uiNA.value },
      { label: labels[5], value: detail.site_coverage_count ? String(detail.site_coverage_count) : uiNA.value }
    ]
  }

  const l = normalizedUiLang.value
  const labels = l === 'en'
    ? ['Author', 'Tags', 'Genres', 'Bangumi', 'MAL', 'Year']
    : l === 'ja'
      ? ['作者', 'タグ', 'ジャンル', 'Bangumi', 'MAL', '年']
      : ['作者', '标签', '类型', 'Bangumi', 'MAL', '年份']
  return [
    { label: labels[0], value: shortText(pickLocalizedField(detail, ['authors_text_zh'], ['authors_text']), 72) },
    { label: labels[1], value: shortText(pickLocalizedField(detail, ['tags_text_zh'], ['tags_text']), 72) },
    { label: labels[2], value: shortText(pickLocalizedField(detail, ['genres_text_zh'], ['genres_text']), 72) },
    { label: labels[3], value: safeDisplayScore(detail.rating_bangumi) },
    { label: labels[4], value: safeDisplayScore(detail.rating_mal) },
    { label: labels[5], value: detail.year || uiNA.value }
  ]
})

const steamProfile = computed(() => steamRecommendData.value?.profile || null)
const steamDbCheck = computed(() => steamRecommendData.value?.database_check || null)
const steamSeedCards = computed(() => steamRecommendData.value?.seed_cards || [])
const steamRuntimeText = computed(() => {
  const runtime = steamRecommendData.value?.runtime || {}
  const source = String(runtime?.source || '').toLowerCase()
  if (!source) return ''
  const reqMs = Number(runtime?.request_elapsed_ms || 0)
  const computeMs = Number(runtime?.compute_elapsed_ms || 0)
  const cacheAgeSec = Number(runtime?.cache_age_sec || 0)

  const reqText = formatElapsedMs(reqMs)
  const computeText = formatElapsedMs(computeMs)
  if (source === 'cache') {
    const ageText = Number.isFinite(cacheAgeSec) && cacheAgeSec > 0 ? `，缓存龄期 ${Math.round(cacheAgeSec)} s` : ''
    return `本次响应耗时：${reqText}（命中缓存，首次计算耗时：${computeText}${ageText}）`
  }
  if (source === 'inflight_join') {
    return `本次响应耗时：${reqText}（复用进行中的计算，原计算耗时：${computeText}）`
  }
  return `本次响应耗时：${reqText}`
})
const bangumiProfile = computed(() => bangumiRecommendData.value?.profile || null)

const personalCurrentBlock = computed(() => {
  if (personalType.value === 'game') {
    return steamRecommendData.value?.personalized?.game || null
  }
  return bangumiRecommendData.value?.personalized?.[personalType.value] || null
})

const personalCurrentItems = computed(() => personalCurrentBlock.value?.regions?.[personalRegion.value] || [])
const personalCurrentMessage = computed(() => {
  if (personalType.value === 'game') {
    return steamRecommendData.value
      ? uiText('personal_game_ready')
      : uiText('personal_game_hint')
  }

  if (!bangumiRecommendData.value) {
    return personalType.value === 'manga'
      ? uiText('personal_bangumi_hint_manga')
      : uiText('personal_bangumi_hint_anime')
  }

  if (personalType.value === 'anime' || personalType.value === 'manga') {
    const count = personalCurrentItems.value.length
    if (count) {
      if (normalizedUiLang.value === 'en') {
        const label = personalType.value === 'manga' ? 'manga' : 'anime'
        return `${label} personalized recommendations generated (${count} in current region).`
      }
      if (normalizedUiLang.value === 'ja') {
        const label = personalType.value === 'manga' ? '漫画' : 'アニメ'
        return `${label}個性推薦を生成しました（現在地域 ${count} 件）。`
      }
      const label = personalType.value === 'manga' ? '漫画' : '动画'
      return `已生成${label}个性推荐（当前分区 ${count} 条）。`
    }
    return uiText('personal_region_empty')
  }

  return personalCurrentBlock.value?.message || uiText('personal_not_supported')
})

const distributionLabel = computed(() => {
  const found = CONTENT_TYPES.find((x) => x.value === distributionType.value)
  return found?.label || '动画'
})

const distributionLocatePlaceholder = computed(() => {
  if (normalizedUiLang.value === 'en') return `Enter ${distributionLabel.value} title to locate`
  if (normalizedUiLang.value === 'ja') return `${distributionLabel.value}名を入力して位置特定`
  return `输入${distributionLabel.value}名称用于定位`
})

const distributionLocateStateLabel = computed(() => {
  const target = distributionData.value?.target || null
  if (target) {
    if (normalizedUiLang.value === 'en') return 'Located'
    if (normalizedUiLang.value === 'ja') return '特定済み'
    return '已定位'
  }
  if (normalizedUiLang.value === 'en') return 'Not Located'
  if (normalizedUiLang.value === 'ja') return '未特定'
  return '未定位'
})

const distributionTargetHint = computed(() => {
  const target = distributionData.value?.target || null
  if (!target) {
    if (normalizedUiLang.value === 'en') return 'Enter an item title to locate'
    if (normalizedUiLang.value === 'ja') return '条目名を入力して位置特定'
    return '输入条目名称进行定位'
  }
  const percentile = target?.score_percentile || '--'
  if (normalizedUiLang.value === 'en') return `${target.title} · Top ${percentile}%`
  if (normalizedUiLang.value === 'ja') return `${target.title} ・ 上位 ${percentile}%`
  return `${target.title} · 前 ${percentile}%`
})

const distributionStats = computed(() => ({
  totalCount: distributionData.value?.total_count || 0,
  filteredCount: distributionData.value?.filtered_count || 0,
  sampledCount: distributionData.value?.sampled_count || 0
}))

const distributionTarget = computed(() => distributionData.value?.target || null)

const percentile = (arr, p) => {
  const values = (arr || []).map((v) => Number(v)).filter((v) => Number.isFinite(v)).sort((a, b) => a - b)
  if (!values.length) return 0
  const pp = Math.min(100, Math.max(0, Number(p)))
  if (values.length === 1) return values[0]
  const pos = (values.length - 1) * (pp / 100)
  const lo = Math.floor(pos)
  const hi = Math.ceil(pos)
  if (lo === hi) return values[lo]
  const frac = pos - lo
  return values[lo] * (1 - frac) + values[hi] * frac
}

const pickAxisValue = (point, metric) => {
  const p = point || {}
  if (metric === 'score') return Number(p.score || 0)
  if (metric === 'year') return Number(p.year || 0)
  if (metric === 'popularity') return Number(p.popularity || 0)
  if (metric === 'popularity_log') return Math.log10(Math.max(1, Number(p.popularity || 0)))
  if (metric === 'x') return Number(p.x || 0)
  if (metric === 'y') return Number(p.y || 0)
  return Number(p.x || 0)
}

const isZeroLikeByMetric = (point, metric) => {
  const p = point || {}
  if (metric === 'score') return Number(p.score || 0) <= 0
  if (metric === 'year') return Number(p.year || 0) <= 0
  if (metric === 'popularity' || metric === 'popularity_log') return Number(p.popularity || 0) <= 0
  return false
}

const axisLabelByValue = (value) => {
  const hit = DISTRIBUTION_AXIS_OPTIONS.find((x) => x.value === value)
  return hit?.label || value
}

const formatAxisTickValue = (metric, value) => {
  const v = Number(value)
  if (!Number.isFinite(v)) return '--'
  if (metric === 'year') return String(Math.round(v))
  if (metric === 'popularity') {
    if (Math.abs(v) >= 1_000_000) return `${(v / 1_000_000).toFixed(1)}M`
    if (Math.abs(v) >= 1_000) return `${(v / 1_000).toFixed(1)}k`
    return String(Math.round(v))
  }
  if (metric === 'popularity_log') return v.toFixed(2)
  if (metric === 'score') return v.toFixed(2)
  return v.toFixed(2)
}

const buildLinearTicks = (minVal, maxVal, count = 5) => {
  const minNum = Number(minVal)
  const maxNum = Number(maxVal)
  if (!Number.isFinite(minNum) || !Number.isFinite(maxNum)) return []
  if (count <= 1 || !(maxNum > minNum)) return [{ index: 0, value: minNum }]
  const step = (maxNum - minNum) / (count - 1)
  return Array.from({ length: count }, (_, i) => ({
    index: i,
    value: minNum + step * i
  }))
}

const distributionMetricPoints = computed(() => {
  const points = distributionData.value?.points || []
  return points
    .map((p) => ({
      ...p,
      xVal: pickAxisValue(p, distributionXAxis.value),
      yVal: pickAxisValue(p, distributionYAxis.value)
    }))
    .filter((p) => Number.isFinite(p.xVal) && Number.isFinite(p.yVal))
    .filter((p) => {
      if (!distributionHideZeroPoints.value) return true
      return !(
        Number(p.score || 0) <= 0 ||
        Number(p.popularity || 0) <= 0 ||
        Number(p.year || 0) <= 0 ||
        isZeroLikeByMetric(p, distributionXAxis.value) ||
        isZeroLikeByMetric(p, distributionYAxis.value)
      )
    })
})

const distributionAxis = computed(() => {
  const plotSource = distributionViewMode.value === 'map'
    ? (distributionMapData.value?.points || []).map((p) => ({ x: Number(p.x), y: Number(p.y) }))
    : distributionMetricPoints.value.map((p) => ({ x: Number(p.xVal), y: Number(p.yVal) }))
  const xVals = plotSource.map((p) => p.x).filter((v) => Number.isFinite(v))
  const yVals = plotSource.map((p) => p.y).filter((v) => Number.isFinite(v))
  let xMin = -5
  let xMax = 5
  let yMin = -5
  let yMax = 5
  if (xVals.length) {
    xMin = percentile(xVals, 1)
    xMax = percentile(xVals, 99)
    if (!(xMax > xMin)) {
      xMin = Math.min(...xVals)
      xMax = Math.max(...xVals)
    }
  }
  if (yVals.length) {
    yMin = percentile(yVals, 1)
    yMax = percentile(yVals, 99)
    if (!(yMax > yMin)) {
      yMin = Math.min(...yVals)
      yMax = Math.max(...yVals)
    }
  }
  const xPad = Math.max(0.1, (xMax - xMin) * 0.06)
  const yPad = Math.max(0.1, (yMax - yMin) * 0.06)
  xMin -= xPad
  xMax += xPad
  yMin -= yPad
  yMax += yPad

  const plotLeft = 52
  const plotRight = 948
  const plotTop = 30
  const plotBottom = 574
  const xRange = Math.max(1e-6, xMax - xMin)
  const yRange = Math.max(1e-6, yMax - yMin)
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v))
  const toCx = (x) => {
    const raw = plotLeft + ((Number(x) - xMin) / xRange) * (plotRight - plotLeft)
    return clamp(raw, plotLeft, plotRight)
  }
  const toCy = (y) => {
    const raw = plotBottom - ((Number(y) - yMin) / yRange) * (plotBottom - plotTop)
    return clamp(raw, plotTop, plotBottom)
  }
  const zeroX = (xMin <= 0 && xMax >= 0) ? toCx(0) : null
  const zeroY = (yMin <= 0 && yMax >= 0) ? toCy(0) : null
  return {
    toCx,
    toCy,
    zeroX,
    zeroY,
    xMin,
    xMax,
    yMin,
    yMax,
    xLabel: distributionViewMode.value === 'map' ? '评分标准化（Z-Score）' : axisLabelByValue(distributionXAxis.value),
    yLabel: distributionViewMode.value === 'map' ? '热度标准化（log 后 Z-Score）' : axisLabelByValue(distributionYAxis.value)
  }
})

const distributionXTicks = computed(() => {
  const metric = distributionViewMode.value === 'map' ? 'x' : distributionXAxis.value
  return buildLinearTicks(distributionAxis.value.xMin, distributionAxis.value.xMax, 5).map((t) => ({
    ...t,
    cx: distributionAxis.value.toCx(t.value),
    label: formatAxisTickValue(metric, t.value)
  }))
})

const distributionYTicks = computed(() => {
  const metric = distributionViewMode.value === 'map' ? 'y' : distributionYAxis.value
  return buildLinearTicks(distributionAxis.value.yMin, distributionAxis.value.yMax, 5).map((t) => ({
    ...t,
    cy: distributionAxis.value.toCy(t.value),
    label: formatAxisTickValue(metric, t.value)
  }))
})

const distributionPlotPoints = computed(() => {
  return distributionMetricPoints.value
    .map((p) => ({
      ...p,
      cx: distributionAxis.value.toCx(p.xVal),
      cy: distributionAxis.value.toCy(p.yVal)
    }))
    .filter((p) => Number.isFinite(p.cx) && Number.isFinite(p.cy))
})

const distributionMapClusters = computed(() => distributionMapData.value?.clusters || [])

const stableJitterById = (id, amplitude = 0.03) => {
  const text = String(id || '')
  if (!text) return 0
  let hash = 2166136261
  for (let i = 0; i < text.length; i += 1) {
    hash ^= text.charCodeAt(i)
    hash = Math.imul(hash, 16777619)
  }
  const unit = ((hash >>> 0) % 2001) / 1000 - 1 // [-1, 1]
  return unit * amplitude
}

const distributionDisplayPoints = computed(() => {
  if (distributionViewMode.value !== 'map') return distributionPlotPoints.value
  const points = (distributionMapData.value?.points || [])
    .map((p) => {
      const score = Number(p.score || 0)
      const popularity = Number(p.popularity || 0)
      const year = Number(p.year || 0)
      if (distributionHideZeroPoints.value && (score <= 0 || popularity <= 0 || year <= 0)) {
        return null
      }
      // Map 模式下低热度点会集中在底部，加入稳定微抖动避免一条直线贴底。
      const yBase = Number(p.y || 0)
      const yWithJitter = popularity <= 1 ? yBase + stableJitterById(p.id, 0.03) : yBase
      return {
        ...p,
        cx: distributionAxis.value.toCx(p.x),
        cy: distributionAxis.value.toCy(yWithJitter)
      }
    })
    .filter(Boolean)
    .filter((p) => Number.isFinite(p.cx) && Number.isFinite(p.cy))
  if (selectedClusterId.value === '') return points
  return points.filter((p) => String(p.cluster_id) === String(selectedClusterId.value))
})

const distributionTargetPoint = computed(() => {
  const targetId = safeId(distributionTarget.value?.id)
  if (!targetId) return null
  return distributionDisplayPoints.value.find((p) => safeId(p.id) === targetId) || null
})

const safeId = (value) => String(value || '').trim()

const onDistributionPointEnter = (evt, pt) => {
  distributionHoverPoint.value = pt || null
  onDistributionPointMove(evt, pt)
}

const onDistributionPointMove = (evt, pt) => {
  if (!pt) return
  const host = evt?.currentTarget?.ownerSVGElement?.getBoundingClientRect?.()
  const clientX = Number(evt?.clientX || 0)
  const clientY = Number(evt?.clientY || 0)
  const baseLeft = host ? host.left : 0
  const baseTop = host ? host.top : 0
  distributionHoverPos.value = {
    x: Math.max(12, clientX - baseLeft + 14),
    y: Math.max(12, clientY - baseTop + 14)
  }
}

const onDistributionPointLeave = () => {
  distributionHoverPoint.value = null
}

const openDistributionPoint = (pt) => {
  const url = String(pt?.link_url || '').trim()
  if (!url) return
  window.open(url, '_blank', 'noopener,noreferrer')
}

const localizeApiMessage = (msg) => {
  const text = String(msg || '').trim()
  if (!text) return translateUiText('请求失败', normalizedUiLang.value, { allowFragments: true })
  const mapping = {
    invalid_steam_input: 'Steam64 ID 格式错误，请输入 17 位数字。',
    missing_steam_input: '请先输入或绑定 Steam64 ID。',
    missing_steam_api_key: '后端未配置 Steam API Key。',
    steam_profile_not_found: '未找到该 Steam 用户。',
    steam_owned_games_not_visible_or_not_mapped: '该账号游戏库不可见，或本地库中没有可映射游戏。',
    invalid_bangumi_input: 'Bangumi 用户名或 ID 格式无效。',
    missing_bangumi_user: '请输入 Bangumi 用户名或 ID。',
    steam_id_invalid: 'Steam64 ID 格式不正确（应为 17 位数字）。',
    bangumi_user_invalid: 'Bangumi 账号格式不正确。',
    bangumi_no_collection_data: '未获取到 Bangumi 收藏数据。',
    bangumi_no_mapped_anime_seed: '未找到可用于推荐的动画种子。',
    bangumi_no_mapped_seed: '未找到可用于推荐的动画/漫画种子。',
    bangumi_fetch_failed: 'Bangumi 接口请求失败，请稍后重试。',
    random_no_candidate: '当前筛选条件下没有可随机的条目。',
    content_warming_up: '推荐引擎正在预热中，请稍候...',
    content_warming_up_timeout: '推荐引擎仍在预热，请稍后再试。',
    user_muted: '账号处于禁言期，暂时无法进行发帖/评论等互动。',
    user_suspended: '账号状态受限，暂时无法进行互动。',
    session_not_found: '会话不存在或已失效。',
    openai_api_key_missing: '未配置 OPENAI_API_KEY，当前无法使用 OpenAI 引擎。'
  }
  if (mapping[text]) return translateUiText(mapping[text], normalizedUiLang.value, { allowFragments: true })
  if (text.startsWith('bangumi_fetch_failed:')) return translateUiText('Bangumi 接口请求失败，请稍后重试。', normalizedUiLang.value, { allowFragments: true })
  if (text.includes('timeout')) return translateUiText('请求超时，推荐引擎可能仍在预热，请稍后重试。', normalizedUiLang.value, { allowFragments: true })
  return translateUiText(text, normalizedUiLang.value, { allowFragments: true })
}

const applyDistributionFilterDefaults = (payload) => {
  const f = payload?.filters || {}
  distributionFilters.value.scoreMin = Number(f.score_min ?? distributionFilters.value.scoreMin)
  distributionFilters.value.scoreMax = Number(f.score_max ?? distributionFilters.value.scoreMax)
  distributionFilters.value.popMin = Number(f.pop_min ?? distributionFilters.value.popMin)
  distributionFilters.value.popMax = Number(f.pop_max ?? distributionFilters.value.popMax)
  distributionFilters.value.yearMin = Number(f.year_min ?? distributionFilters.value.yearMin)
  distributionFilters.value.yearMax = Number(f.year_max ?? distributionFilters.value.yearMax)
}

const loadDistribution = async ({ resetFilter = false } = {}) => {
  distributionLoading.value = true
  const t0 = performance.now()
  try {
    const params = {
      type: distributionType.value,
      target_id: distributionTargetId.value || '',
      score_min: distributionFilters.value.scoreMin,
      score_max: distributionFilters.value.scoreMax,
      pop_min: distributionFilters.value.popMin,
      pop_max: distributionFilters.value.popMax,
      year_min: distributionFilters.value.yearMin,
      year_max: distributionFilters.value.yearMax,
      max_points: distributionFilters.value.maxPoints
    }
    const res = await axios.get(`${API_BASE}/distribution`, { params })
    if (!res.data?.success) {
      throw new Error(res.data?.message || '分布数据加载失败')
    }
    distributionData.value = res.data
    if (resetFilter) applyDistributionFilterDefaults(res.data)
  } catch (err) {
    console.error('[loadDistribution error]', err)
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '分布数据加载失败'))
  } finally {
    distributionElapsedMs.value = performance.now() - t0
    distributionLoading.value = false
  }
}

const changeDistributionType = async (nextType) => {
  distributionType.value = nextType
  distributionTargetId.value = ''
  distributionKeyword.value = ''
  distributionSearchResults.value = []
  distributionShowSearchResults.value = false
  distributionMapData.value = null
  selectedClusterId.value = ''
  await loadDistribution({ resetFilter: true })
  if (distributionViewMode.value === 'map') {
    await loadDistributionMap()
  }
}

const reloadDistributionOnly = async () => {
  if (distributionViewMode.value === 'map') {
    await loadDistributionMap()
    ElMessage.success(`聚类已更新（k=${distributionClusterK.value}）`)
    return
  }
  await loadDistribution({ resetFilter: false })
  ElMessage.success('散点分布已刷新')
}

const locateDistributionItem = async () => {
  const keyword = distributionKeyword.value.trim()
  if (!keyword) {
    if (normalizedUiLang.value === 'en') ElMessage.warning(`Please enter a ${distributionLabel.value} title`)
    else if (normalizedUiLang.value === 'ja') ElMessage.warning(`${distributionLabel.value}名を入力してください`)
    else ElMessage.warning(`请输入${distributionLabel.value}名称`)
    return
  }
  distributionLoading.value = true
  const t0 = performance.now()
  try {
    const res = await axios.get(`${API_BASE}/search`, {
      params: { type: distributionType.value, q: keyword, limit: 8 }
    })
    if (!res.data?.success) {
      throw new Error(res.data?.message || '定位搜索失败')
    }
    const results = res.data?.results || []
    if (!results.length) {
      distributionSearchResults.value = []
      distributionShowSearchResults.value = false
      ElMessage.warning('未找到可定位的条目')
      return
    }
    distributionSearchResults.value = results
    distributionShowSearchResults.value = true
    ElMessage.success(`找到 ${results.length} 个候选，请点击卡片定位`)
  } catch (err) {
    console.error('[locateDistributionItem error]', err)
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '定位失败'))
  } finally {
    distributionElapsedMs.value = performance.now() - t0
    distributionLoading.value = false
  }
}

const selectDistributionSearchItem = async (item) => {
  distributionTargetId.value = String(item?.app_id || item?.anime_uid || item?.manga_uid || '')
  distributionKeyword.value = pickLocalizedTitle(item) || distributionKeyword.value
  distributionShowSearchResults.value = false
  distributionSearchResults.value = []
  await loadDistribution({ resetFilter: false })
  if (distributionViewMode.value === 'map') {
    await loadDistributionMap()
  }
  if (distributionTarget.value) {
    ElMessage.success('定位完成')
  } else {
    ElMessage.warning('条目不在当前筛选范围内，可调整筛选后重试')
  }
}

const loadDistributionMap = async () => {
  distributionLoading.value = true
  distributionViewMode.value = 'map'
  const t0 = performance.now()
  try {
    const params = {
      type: distributionType.value,
      score_min: distributionFilters.value.scoreMin,
      score_max: distributionFilters.value.scoreMax,
      pop_min: distributionFilters.value.popMin,
      pop_max: distributionFilters.value.popMax,
      year_min: distributionFilters.value.yearMin,
      year_max: distributionFilters.value.yearMax,
      max_points: distributionFilters.value.maxPoints,
      cluster_k: distributionClusterK.value,
      target_id: distributionTargetId.value || ''
    }
    const res = await axios.get(`${API_BASE}/distribution/map`, { params })
    if (!res.data?.success) {
      throw new Error(res.data?.message || '加载数据地图失败')
    }
    distributionMapData.value = res.data
    selectedClusterId.value = ''
  } catch (err) {
    console.error('[loadDistributionMap error]', err)
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '加载数据地图失败'))
  } finally {
    distributionElapsedMs.value = performance.now() - t0
    distributionLoading.value = false
  }
}

watch(distributionClusterK, async () => {
  if (distributionViewMode.value === 'map' && !distributionLoading.value) {
    await loadDistributionMap()
  }
})

const currentDetailIdByType = (type) => {
  if (type === 'game') return String(gameDetail.value?.app_id || '').trim()
  if (type === 'manga') return String(mangaDetail.value?.manga_uid || '').trim()
  return String(animeDetail.value?.anime_uid || '').trim()
}

const normalizeFlowType = (value) => {
  const t = String(value || '').trim().toLowerCase()
  if (t === 'game' || t === 'manga' || t === 'anime') return t
  return 'anime'
}

const fallbackFlowTagOptions = (type) => {
  const tags = FLOW_TAG_FALLBACK[normalizeFlowType(type)] || []
  return tags.map((tag) => ({ value: String(tag), label: String(tag), count: 0 }))
}

const currentFlowTagOptions = computed(() => {
  const t = normalizeFlowType(flowForm.value.type)
  return flowTagOptionsByType.value?.[t] || []
})

const loadFlowTagOptions = async (type = flowForm.value.type, { force = false, silent = true } = {}) => {
  const t = normalizeFlowType(type)
  const loaded = Boolean(flowTagLoadedByType.value?.[t])
  const existing = flowTagOptionsByType.value?.[t] || []
  if (!force && loaded && existing.length) return

  if (!existing.length) {
    flowTagOptionsByType.value = {
      ...flowTagOptionsByType.value,
      [t]: fallbackFlowTagOptions(t)
    }
  }

  flowTagLoading.value = true
  try {
    const res = await axios.get(`${API_BASE}/random/tag-options`, {
      params: { type: t, limit: 90 },
      timeout: 30000
    })
    if (!res.data?.success) {
      throw new Error(res.data?.message || '标签加载失败')
    }
    const options = Array.isArray(res.data?.options)
      ? res.data.options
        .map((item) => ({
          value: String(item?.value || item?.label || '').trim(),
          label: String(item?.label || item?.value || '').trim(),
          count: Number(item?.count || 0)
        }))
        .filter((x) => x.value)
      : []
    flowTagOptionsByType.value = {
      ...flowTagOptionsByType.value,
      [t]: options.length ? options : fallbackFlowTagOptions(t)
    }
    flowTagLoadedByType.value = {
      ...flowTagLoadedByType.value,
      [t]: true
    }
  } catch (err) {
    flowTagOptionsByType.value = {
      ...flowTagOptionsByType.value,
      [t]: fallbackFlowTagOptions(t)
    }
    flowTagLoadedByType.value = {
      ...flowTagLoadedByType.value,
      [t]: true
    }
    if (!silent) {
      ElMessage.warning(localizeApiMessage(err?.response?.data?.message || err?.message || '标签加载失败，已使用默认标签'))
    }
  } finally {
    flowTagLoading.value = false
  }
}

const sleepMs = (ms) => new Promise((resolve) => window.setTimeout(resolve, ms))
const isAxiosTimeoutError = (err) => {
  const code = String(err?.code || '').trim().toLowerCase()
  const msg = String(err?.message || '').trim().toLowerCase()
  if (code === 'econnaborted') return true
  return msg.includes('timeout')
}

const applyRandomRecommendResult = (targetType, payload) => {
  const detail = payload?.detail || null
  const recommendations = payload?.recommendations || null
  if (!detail || !recommendations) {
    throw new Error('random_payload_invalid')
  }

  if (targetType === 'game') {
    gameDetail.value = detail
    gameRecommendData.value = recommendations
    animeDetail.value = null
    animeRecommendData.value = null
    mangaDetail.value = null
    mangaRecommendData.value = null
  } else if (targetType === 'manga') {
    mangaDetail.value = detail
    mangaRecommendData.value = recommendations
    gameDetail.value = null
    gameRecommendData.value = null
    animeDetail.value = null
    animeRecommendData.value = null
  } else {
    animeDetail.value = detail
    animeRecommendData.value = recommendations
    gameDetail.value = null
    gameRecommendData.value = null
    mangaDetail.value = null
    mangaRecommendData.value = null
  }

  activeRegion.value = 'cn'
  searchResults.value = []
  const title = String(detail?.name || detail?.title_display || payload?.seed?.title || '').trim()
  if (title) {
    searchKeyword.value = title
  }
}

const runRandomPick = async ({ byDecisionFlow = false } = {}) => {
  if (decisionLoading.value || randomLoading.value) return
  const loadingRef = byDecisionFlow ? decisionLoading : randomLoading
  loadingRef.value = true
  const t0 = performance.now()
  similarLoadElapsedMs.value = null
  try {
    let yearMin = Number(flowForm.value.yearMin)
    let yearMax = Number(flowForm.value.yearMax)
    if (!Number.isFinite(yearMin)) yearMin = 0
    if (!Number.isFinite(yearMax)) yearMax = 2100
    if (yearMin > yearMax) [yearMin, yearMax] = [yearMax, yearMin]

    let scoreMin = Number(flowForm.value.scoreMin)
    let scoreMax = Number(flowForm.value.scoreMax)
    if (!Number.isFinite(scoreMin)) scoreMin = 0
    if (!Number.isFinite(scoreMax)) scoreMax = 10
    if (scoreMin > scoreMax) [scoreMin, scoreMax] = [scoreMax, scoreMin]

    const targetType = normalizeFlowType(byDecisionFlow ? flowForm.value.type : (contentType.value || flowForm.value.type))
    const excludeId = currentDetailIdByType(targetType)
    const isGuided = Boolean(byDecisionFlow)
    const params = {
      type: targetType,
      mode: isGuided ? 'guided' : 'random',
      keyword: isGuided ? (flowForm.value.keyword || '') : '',
      score_min: isGuided ? scoreMin : 0,
      score_max: isGuided ? scoreMax : 10,
      pop_min: 0,
      pop_max: 10000000,
      year_min: isGuided ? yearMin : 0,
      year_max: isGuided ? yearMax : 2100,
      topn: 12,
      model: 'final',
      exclude_id: excludeId || ''
    }
    const randomApiTimeout = 22000
    const maxWarmupRounds = 6
    const callRandomApi = async () => axios.get(`${API_BASE}/random/recommend`, { params, timeout: randomApiTimeout })
    let res = null
    let warmingUpHintShown = false
    for (let round = 0; round < maxWarmupRounds; round += 1) {
      try {
        res = await callRandomApi()
      } catch (err) {
        if (!isAxiosTimeoutError(err)) {
          throw err
        }
        if (!warmingUpHintShown) {
          ElMessage.info('推荐引擎正在预热，正在自动重试...')
          warmingUpHintShown = true
        }
        if (round >= maxWarmupRounds - 1) {
          throw new Error('content_warming_up_timeout')
        }
        await sleepMs(Math.min(1400 + round * 500, 3600))
        continue
      }

      const payload = res?.data || {}
      const isWarmingUp = res?.status === 202 || Boolean(payload?.warming_up) || String(payload?.message || '') === 'content_warming_up'
      if (!isWarmingUp) {
        break
      }
      if (!warmingUpHintShown) {
        ElMessage.info('推荐引擎正在预热，正在自动重试...')
        warmingUpHintShown = true
      }
      if (round >= maxWarmupRounds - 1) {
        throw new Error('content_warming_up_timeout')
      }
      await sleepMs(Math.min(1400 + round * 500, 3600))
    }

    if (!res.data?.success) {
      throw new Error(res.data?.message || '随机推荐失败')
    }

    applyRandomRecommendResult(targetType, res.data)

    const nextSeedId = String(res.data?.seed?.id || '').trim()
    const candidateCount = Number(res.data?.candidate_count || 0)
    const filterRelaxed = Boolean(res.data?.filter_relaxed)
    const sameAsPrevious = Boolean(excludeId) && excludeId === nextSeedId
    if (filterRelaxed && isGuided) {
      ElMessage.warning('当前筛选条件过严，已自动放宽后生成推荐')
    } else if (sameAsPrevious && candidateCount <= 1) {
      ElMessage.info('当前筛选条件下可选条目仅 1 个，随机结果无法变化')
    } else {
      ElMessage.success(byDecisionFlow ? '已根据偏好生成推荐' : '已生成随机推荐')
    }
  } catch (err) {
    console.error('[runRandomPick error]', err)
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '随机推荐失败'))
  } finally {
    const elapsed = performance.now() - t0
    similarSearchElapsedMs.value = elapsed
    similarLoadElapsedMs.value = elapsed
    loadingRef.value = false
  }
}

const runDecisionFlow = async () => {
  contentType.value = flowForm.value.type
  await runRandomPick({ byDecisionFlow: true })
}

const applyFlowType = async () => {
  const normalized = normalizeFlowType(flowForm.value.type)
  flowForm.value.type = normalized
  if (normalized === 'game') {
    flowForm.value.scoreMin = 0
    flowForm.value.scoreMax = 10
  } else {
    flowForm.value.scoreMin = 7
    flowForm.value.scoreMax = 10
  }
  flowForm.value.keyword = ''
  contentType.value = normalized
  await loadFlowTagOptions(normalized, { silent: true })
}

const saveCurrentSession = async () => {
  try {
    const payload = {
      currentTab: currentTab.value,
      contentType: contentType.value,
      personalType: personalType.value,
      searchKeyword: searchKeyword.value,
      assistantMessages: assistantMessages.value,
      selected: {
        gameDetail: gameDetail.value,
        animeDetail: animeDetail.value,
        mangaDetail: mangaDetail.value
      }
    }
    const res = await axios.post(`${API_BASE}/session/save`, payload)
    if (!res.data?.success) throw new Error(res.data?.message || '会话保存失败')
    lastSavedSessionId.value = res.data.session_id
    localStorage.setItem('acg_last_session_id', lastSavedSessionId.value)
    ElMessage.success(`会话已保存：${lastSavedSessionId.value}`)
  } catch (err) {
    console.error('[saveCurrentSession error]', err)
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '会话保存失败'))
  }
}

const restoreSession = (payload) => {
  if (!payload) return
  const tab = payload.currentTab === 'assistant' ? 'home' : payload.currentTab
  currentTab.value = tab || currentTab.value
  contentType.value = payload.contentType || contentType.value
  personalType.value = payload.personalType || personalType.value
  searchKeyword.value = payload.searchKeyword || ''
  assistantMessages.value = Array.isArray(payload.assistantMessages) ? payload.assistantMessages : []
}

const loadSessionByPrompt = async () => {
  const sid = window.prompt('请输入会话 ID（留空则加载最近一次）', lastSavedSessionId.value || localStorage.getItem('acg_last_session_id') || '')
  if (!sid) return
  try {
    const res = await axios.get(`${API_BASE}/session/${encodeURIComponent(sid)}`)
    if (!res.data?.success) throw new Error(res.data?.message || '读取会话失败')
    restoreSession(res.data.payload || {})
    lastSavedSessionId.value = sid
    localStorage.setItem('acg_last_session_id', sid)
    ElMessage.success('会话已恢复')
  } catch (err) {
    console.error('[loadSessionByPrompt error]', err)
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '读取会话失败'))
  }
}

const copySessionShareLink = async () => {
  if (!lastSavedSessionId.value) {
    ElMessage.warning('请先保存会话')
    return
  }
  const url = `${window.location.origin}${window.location.pathname}?session=${encodeURIComponent(lastSavedSessionId.value)}`
  try {
    await navigator.clipboard.writeText(url)
    ElMessage.success('分享链接已复制')
  } catch (err) {
    ElMessage.warning(`复制失败，请手动复制：${url}`)
  }
}

const clearAssistantSession = () => {
  assistantMessages.value = []
  assistantInput.value = ''
  lastSavedSessionId.value = ''
  localStorage.removeItem('acg_last_session_id')
  const url = new URL(window.location.href)
  url.searchParams.delete('session')
  window.history.replaceState({}, '', `${url.pathname}${url.search}${url.hash}`)
  ElMessage.success('会话已清除')
}

const clearSimilarPanelResult = () => {
  gameDetail.value = null
  gameRecommendData.value = null
  animeDetail.value = null
  animeRecommendData.value = null
  mangaDetail.value = null
  mangaRecommendData.value = null
}

const onSearchInputChanged = () => {
  // 输入新关键词时，立即清空上一次详情和推荐，避免旧结果残留。
  clearSimilarPanelResult()
}

const handleSearch = async () => {
  const keyword = searchKeyword.value.trim()
  if (!keyword) {
    if (normalizedUiLang.value === 'en') ElMessage.warning(`Please enter a ${currentLabel.value} title`)
    else if (normalizedUiLang.value === 'ja') ElMessage.warning(`${currentLabel.value}名を入力してください`)
    else ElMessage.warning(`请输入${currentLabel.value}名称`)
    return
  }

  searching.value = true
  const t0 = performance.now()
  try {
    clearSimilarPanelResult()
    const res = await axios.get(`${API_BASE}/search`, {
      params: { type: contentType.value, q: keyword, limit: 10 }
    })

    if (!res.data?.success) {
      throw new Error(localizeApiMessage(res.data?.message || '搜索失败'))
    }

    searchResults.value = res.data.results || []
    if (!searchResults.value.length) {
      ElMessage.warning(localizeApiMessage('未找到匹配结果'))
    }
  } catch (err) {
    console.error('[handleSearch error]', err)
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '搜索失败'))
  } finally {
    similarSearchElapsedMs.value = performance.now() - t0
    searching.value = false
  }
}

const selectSuggestion = async (item) => {
  searchResults.value = []
  if (!item) return

  if (contentType.value === 'game') {
    searchKeyword.value = pickLocalizedTitle(item) || item.name || ''
    await loadGame(item.app_id)
  } else if (contentType.value === 'anime') {
    searchKeyword.value = pickLocalizedTitle(item) || item.title_display || ''
    await loadAnime(item.anime_uid)
  } else {
    searchKeyword.value = pickLocalizedTitle(item) || item.title_display || ''
    await loadManga(item.manga_uid)
  }
}

const loadByKeyword = async (keyword) => {
  searchKeyword.value = keyword
  searching.value = true
  const t0 = performance.now()
  try {
    const res = await axios.get(`${API_BASE}/search`, {
      params: { type: contentType.value, q: keyword, limit: 8 }
    })

    if (!res.data?.success) {
      throw new Error(localizeApiMessage(res.data?.message || '快速加载失败'))
    }

    const results = res.data?.results || []
    searchResults.value = []

    if (!results.length) {
      ElMessage.warning(localizeApiMessage('未找到匹配条目'))
      return
    }

    const bestMatch = pickBestSearchMatch(results, keyword)
    await selectSuggestion(bestMatch)
  } catch (err) {
    console.error('[loadByKeyword error]', err)
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '快速加载失败'))
  } finally {
    similarSearchElapsedMs.value = performance.now() - t0
    searching.value = false
  }
}

const loadGame = async (appId) => {
  if (!appId) return
  loading.value = true
  const t0 = performance.now()
  try {
    const [detailRes, recRes] = await Promise.all([
      axios.get(`${API_BASE}/game/${appId}`),
      axios.get(`${API_BASE}/recommend/${appId}`, {
        params: { topn: currentConfig.value.topn, model: currentConfig.value.model }
      })
    ])

    if (!detailRes.data?.success || !recRes.data?.success) {
      throw new Error('加载游戏详情或推荐失败')
    }

    gameDetail.value = detailRes.data.game
    gameRecommendData.value = recRes.data
    animeDetail.value = null
    animeRecommendData.value = null
    mangaDetail.value = null
    mangaRecommendData.value = null
    activeRegion.value = 'cn'
  } catch (err) {
    console.error('[loadGame error]', err)
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '加载游戏推荐失败'))
  } finally {
    similarLoadElapsedMs.value = performance.now() - t0
    loading.value = false
  }
}

const loadAnime = async (animeUid) => {
  if (!animeUid) return
  loading.value = true
  const t0 = performance.now()
  try {
    const [detailRes, recRes] = await Promise.all([
      axios.get(`${API_BASE}/anime/item/${animeUid}`),
      axios.get(`${API_BASE}/anime/recommend/${animeUid}`, {
        params: { topn: currentConfig.value.topn, model: currentConfig.value.model }
      })
    ])

    if (!detailRes.data?.success || !recRes.data?.success) {
      throw new Error('加载动画详情或推荐失败')
    }

    animeDetail.value = detailRes.data.anime
    animeRecommendData.value = recRes.data
    gameDetail.value = null
    gameRecommendData.value = null
    mangaDetail.value = null
    mangaRecommendData.value = null
    activeRegion.value = 'cn'
  } catch (err) {
    console.error('[loadAnime error]', err)
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '加载动画推荐失败'))
  } finally {
    similarLoadElapsedMs.value = performance.now() - t0
    loading.value = false
  }
}

const loadManga = async (mangaUid) => {
  if (!mangaUid) return
  loading.value = true
  const t0 = performance.now()
  try {
    const [detailRes, recRes] = await Promise.all([
      axios.get(`${API_BASE}/manga/item/${mangaUid}`),
      axios.get(`${API_BASE}/manga/recommend/${mangaUid}`, {
        params: { topn: currentConfig.value.topn, model: currentConfig.value.model }
      })
    ])

    if (!detailRes.data?.success || !recRes.data?.success) {
      throw new Error('加载漫画详情或推荐失败')
    }

    mangaDetail.value = detailRes.data.manga
    mangaRecommendData.value = recRes.data
    gameDetail.value = null
    gameRecommendData.value = null
    animeDetail.value = null
    animeRecommendData.value = null
    activeRegion.value = 'cn'
  } catch (err) {
    console.error('[loadManga error]', err)
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '加载漫画推荐失败'))
  } finally {
    similarLoadElapsedMs.value = performance.now() - t0
    loading.value = false
  }
}

const loadSteamPersonalized = async () => {
  const steamInput = String(steamAccountInput.value || '').trim() || String(currentUser.value?.steam_id || '').trim()
  if (!/^\d{17}$/.test(steamInput)) {
    ElMessage.warning('请输入 17 位 Steam64 ID，或先在个人中心绑定后再直接生成')
    return
  }
  steamAccountInput.value = steamInput

  steamLoading.value = true
  steamPersonalElapsedMs.value = null
  const t0 = performance.now()
  try {
    const res = await axios.get(`${API_BASE}/game/personal/steam`, {
      params: { steam_input: steamInput, topn: 12, model: 'final' },
      timeout: STEAM_PERSONAL_TIMEOUT_MS
    })

    if (!res.data?.success) {
      throw new Error(localizeApiMessage(res.data?.message || '个性推荐生成失败'))
    }

    steamRecommendData.value = res.data
    const runtime = res.data?.runtime || {}
    const source = String(runtime?.source || '').toLowerCase()
    const requestMs = Number(runtime?.request_elapsed_ms || 0)
    const computeMs = Number(runtime?.compute_elapsed_ms || 0)
    const measuredMs = performance.now() - t0
    const displayMs = source === 'cache'
      ? (computeMs > 0 ? computeMs : (requestMs > 0 ? requestMs : measuredMs))
      : (requestMs > 0 ? requestMs : (computeMs > 0 ? computeMs : measuredMs))
    steamPersonalElapsedMs.value = displayMs
    steamSeedExpanded.value = false
    personalRegion.value = 'cn'
    ElMessage.success('Steam 游戏个性推荐已生成')
  } catch (err) {
    console.error('[loadSteamPersonalized error]', err)
    const message = err?.code === 'ECONNABORTED'
      ? `Steam 个性推荐请求超时（${Math.round(STEAM_PERSONAL_TIMEOUT_MS / 1000)}s），请稍后重试或检查代理/网络。`
      : localizeApiMessage(err?.response?.data?.message || err?.message || 'Steam 个性推荐失败')
    ElMessage.error(message)
  } finally {
    if (!Number.isFinite(Number(steamPersonalElapsedMs.value)) || Number(steamPersonalElapsedMs.value) <= 0) {
      steamPersonalElapsedMs.value = performance.now() - t0
    }
    steamLoading.value = false
  }
}

const loadBangumiPersonalized = async () => {
  const username = String(bangumiUserInput.value || '').trim() || String(currentUser.value?.bangumi_user || '').trim()
  if (!username) {
    ElMessage.warning('请输入 Bangumi 用户名或 ID，或先在个人中心绑定后再直接生成')
    return
  }
  bangumiUserInput.value = username

  bangumiLoading.value = true
  bangumiPersonalElapsedMs.value = null
  const t0 = performance.now()
  try {
    const res = await axios.get(`${API_BASE}/personal/bangumi`, {
      params: { bangumi_user: username, model: 'final', topn: 12 },
      timeout: 45000
    })

    if (!res.data?.success) {
      throw new Error(localizeApiMessage(res.data?.message || 'Bangumi 接入失败'))
    }

    bangumiRecommendData.value = res.data
    personalRegion.value = 'cn'
    ElMessage.success('Bangumi 动画/漫画个性推荐已生成')
  } catch (err) {
    console.error('[loadBangumiPersonalized error]', err)
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || 'Bangumi 接口调用失败'))
  } finally {
    bangumiPersonalElapsedMs.value = performance.now() - t0
    bangumiLoading.value = false
  }
}

const fillAssistantPrompt = (text) => {
  assistantInput.value = String(text || '')
}

const applyAssistantAction = async (action) => {
  if (!action || action.kind !== 'load_similar') return
  const content = action.content_type
  const sourceId = action.source_id
  if (!content || !sourceId) return

  currentTab.value = 'similar'
  contentType.value = content
  searchKeyword.value = action.source_title || searchKeyword.value

  if (content === 'game') {
    await loadGame(sourceId)
  } else if (content === 'manga') {
    await loadManga(sourceId)
  } else {
    await loadAnime(sourceId)
  }
}

const selectAssistantEngine = async (engine) => {
  if (engine === 'openai' && !openaiEnabled.value) {
    try {
      const health = await axios.get(`${API_BASE}/health`, { timeout: 6000 })
      openaiEnabled.value = Boolean(health?.data?.agent?.openai_enabled)
    } catch (_) {
      // ignore
    }
    if (!openaiEnabled.value) {
      ElMessage.warning('未检测到 OPENAI_API_KEY，请先在后端进程配置后再使用 OpenAI 引擎')
      assistantEngine.value = 'rule'
      return
    }
  }
  assistantEngine.value = engine
}

const sendAssistantMessage = async () => {
  const text = assistantInput.value.trim()
  if (!text) {
    ElMessage.warning('请输入需求')
    return
  }
  if (assistantEngine.value === 'openai' && !openaiEnabled.value) {
    ElMessage.warning('当前未配置 OPENAI_API_KEY，暂不可使用 OpenAI 引擎')
    assistantEngine.value = 'rule'
    return
  }
  assistantLoading.value = true
  const t0 = performance.now()
  assistantMessages.value.push({
    role: 'user',
    text,
    recommendations: [],
    actions: []
  })
  assistantInput.value = ''
  try {
    const isOpenai = assistantEngine.value === 'openai'
    const path = isOpenai ? '/agent/chat/openai' : '/agent/chat'
    const timeout = isOpenai ? ASSISTANT_TIMEOUT_MS_OPENAI : ASSISTANT_TIMEOUT_MS_RULE
    const res = await axios.post(`${API_BASE}${path}`, { message: text }, { timeout })
    if (!res.data?.success) {
      throw new Error(res.data?.message || '助手请求失败')
    }
    assistantMessages.value.push({
      role: 'assistant',
      text: res.data?.reply || '已处理你的请求。',
      recommendations: res.data?.recommendations || [],
      actions: res.data?.actions || []
    })
  } catch (err) {
    console.error('[sendAssistantMessage error]', err)
    assistantMessages.value.push({
      role: 'assistant',
      text: localizeApiMessage(err?.response?.data?.message || err?.message || '助手请求失败'),
      recommendations: [],
      actions: []
    })
    ElMessage.error(localizeApiMessage(err?.response?.data?.message || err?.message || '助手请求失败'))
  } finally {
    assistantElapsedMs.value = performance.now() - t0
    assistantLoading.value = false
  }
}

const resultKey = (item) => item.app_id || item.anime_uid || item.manga_uid || item.title_display || item.name
const recommendationKey = (item) => item.app_id || item.anime_uid || item.manga_uid || item.name || item.title_display
const suggestionTitle = (item) => pickLocalizedTitle(item)

const seedCardGenre = (item) =>
  shortText(
    pickLocalizedField(item, ['genres_zh', 'categories_zh'], ['genres', 'categories']),
    54
  )

const seedCardDescription = (item) =>
  shortText(
    pickLocalizedField(
      item,
      ['short_description_zh', 'about_the_game_zh', 'description_zh'],
      ['short_description', 'about_the_game', 'description']
    ),
    92
  )

const seedPlaytimeMeta = (item) => {
  const total = Number(item?.playtime_forever || 0)
  const recent = Number(item?.playtime_2weeks || 0)
  if (normalizedUiLang.value === 'en') return `Total ${total}m · Last 2 weeks ${recent}m`
  if (normalizedUiLang.value === 'ja') return `合計 ${total}m · 直近2週間 ${recent}m`
  return `总时长 ${total}m · 近两周 ${recent}m`
}

const suggestionMeta = (item) => {
  const type = inferItemType(item)
  if (type === 'game') {
    return shortText(
      pickLocalizedField(
        item,
        ['short_description_zh', 'genres_zh', 'categories_zh'],
        ['short_description', 'genres', 'categories']
      ),
      56
    )
  }
  if (type === 'anime') {
    return shortText(
      pickLocalizedField(
        item,
        ['description_zh', 'theme_text_zh', 'genres_text_zh'],
        ['description', 'theme_text', 'genres_text']
      ),
      56
    )
  }
  return shortText(
    pickLocalizedField(
      item,
      ['description_zh', 'tags_text_zh', 'authors_text_zh'],
      ['description', 'tags_text', 'authors_text']
    ),
    56
  )
}

const formatElapsedMs = (value) => {
  const n = Number(value)
  if (!Number.isFinite(n) || n <= 0) return '--'
  return `${Math.round(n)} ms`
}

const looksChineseText = (value) => /[\u4e00-\u9fff]/.test(String(value || ''))

const zhSourceLabel = (item) => {
  const obj = item || {}
  const type = inferItemType(obj)
  const sourceCandidates = [
    obj.zh_display_source,
    obj.description_zh_source,
    obj.short_description_zh_source,
    obj.about_the_game_zh_source,
    obj.theme_text_zh_source,
    obj.tags_text_zh_source,
    obj.genres_text_zh_source,
    obj.genres_zh_source,
    obj.authors_text_zh_source,
    obj.creator_text_zh_source,
    obj.studio_text_zh_source,
    obj.categories_zh_source
  ]
  const sources = sourceCandidates.map((x) => String(x || '').toLowerCase()).filter(Boolean)
  const hasApi = sources.includes('translation_api')
  const hasPartial = sources.includes('translation_partial')
  const hasFailed = sources.includes('translation_failed')
  const zhCandidates = [
    obj.short_description_zh,
    obj.about_the_game_zh,
    obj.description_zh,
    obj.tags_text_zh,
    obj.theme_text_zh,
    obj.creator_text_zh,
    obj.authors_text_zh,
    obj.genres_zh,
    obj.categories_zh
  ]
  const hasChineseZh = zhCandidates.some(looksChineseText)
  const coreZhCandidates = type === 'game'
    ? [obj.short_description_zh, obj.about_the_game_zh]
    : [obj.description_zh]
  const hasCoreChineseZh = coreZhCandidates.some(looksChineseText)
  if (!hasChineseZh && (hasApi || hasPartial)) return '翻译排队中（原文）'
  if (hasApi && !hasCoreChineseZh) return '翻译 API（部分）'
  if ((hasApi || hasPartial) && hasFailed) return '翻译 API（部分）'
  if (hasApi && hasChineseZh) return '翻译 API'
  if (hasPartial && hasChineseZh) return '翻译 API（部分）'
  if (hasFailed) return '翻译失败（原文）'
  if (!hasChineseZh) return '翻译失败（原文）'
  return '原文字段'
}

const recommendationTitle = (item) => {
  return pickLocalizedTitle(item)
}
const recommendationImage = (item) => buildImageCandidates(item)[0] || ''

const bangumiSubjectUrlFromAny = (...values) => {
  for (const value of values) {
    const text = String(value || '').trim()
    if (!text) continue
    const match = text.match(/(\d{1,12})/)
    if (!match) continue
    return `https://bgm.tv/subject/${match[1]}`
  }
  return ''
}

const recommendationPrimaryLink = (item) => {
  if (!item) return ''
  const type = inferItemType(item)
  if (type === 'game' && item.app_id) {
    return `https://store.steampowered.com/app/${item.app_id}`
  }
  return (
    item.bangumi_url ||
    item.bgm_url ||
    bangumiSubjectUrlFromAny(
      item.bangumi_id,
      item.bgm_id,
      item.subject_id,
      item.bangumi_subject_id,
      type === 'manga' ? item.manga_uid : ''
    ) ||
    item.mal_url ||
    item.anikore_url ||
    item.cs_url ||
    ''
  )
}

const recommendationMetaLine1 = (item) => {
  const type = inferItemType(item)
  if (type === 'game') {
    return shortText(
      pickLocalizedField(item, ['genres_zh', 'categories_zh'], ['genres', 'categories']),
      40
    )
  }
  if (type === 'anime') {
    const epLabel = item.episodes
      ? normalizedUiLang.value === 'en'
        ? `${item.episodes} eps`
        : normalizedUiLang.value === 'ja'
          ? `${item.episodes}話`
          : `${item.episodes} 集`
      : ''
    return [
      item.year,
      epLabel,
      shortText(
        pickLocalizedField(item, ['theme_text_zh', 'genres_text_zh'], ['theme_text', 'genres_text']),
        28
      )
    ]
      .filter(Boolean)
      .join(' · ')
  }
  const volLabel = item.volumes
    ? normalizedUiLang.value === 'en'
      ? `${item.volumes} vols`
      : normalizedUiLang.value === 'ja'
        ? `${item.volumes}巻`
        : `${item.volumes} 卷`
    : ''
  return [
    item.year,
    volLabel,
    shortText(pickLocalizedField(item, ['tags_text_zh', 'genres_text_zh'], ['tags_text', 'genres_text']), 24)
  ]
    .filter(Boolean)
    .join(' · ')
}

const recommendationMetaLine2 = (item) => {
  const type = inferItemType(item)
  if (type === 'game') {
    return shortText(pickLocalizedField(item, ['categories_zh'], ['categories']), 48)
  }
  if (type === 'anime') {
    return shortText(
      pickLocalizedField(item, ['studio_text_zh', 'creator_text_zh'], ['studio_text', 'creator_text']),
      48
    )
  }
  return shortText(
    pickLocalizedField(item, ['authors_text_zh', 'genres_text_zh'], ['authors_text', 'genres_text']),
    48
  )
}

const recommendationDescription = (item) => {
  const type = inferItemType(item)
  if (type === 'game') {
    return shortText(
      pickLocalizedField(
        item,
        ['short_description_zh', 'about_the_game_zh', 'description_zh'],
        ['short_description', 'about_the_game', 'description']
      ),
      88
    )
  }
  return shortText(
    pickLocalizedField(
      item,
      ['short_description_zh', 'description_zh'],
      ['short_description', 'description']
    ),
    88
  )
}

const toSafeText = (v) => (v === undefined || v === null ? '' : String(v))

const openFullInfo = (item) => {
  fullInfoDialogItem.value = item || null
  fullInfoDialogVisible.value = Boolean(item)
}

const fullInfoDialogTitle = computed(() => {
  if (recommendationTitle(fullInfoDialogItem.value)) return recommendationTitle(fullInfoDialogItem.value)
  if (normalizedUiLang.value === 'en') return 'Item Detail'
  if (normalizedUiLang.value === 'ja') return '項目詳細'
  return '条目详情'
})
const displayPercentOrNA = (v) => {
  const n = Number(v)
  if (!Number.isFinite(n) || n <= 0) return uiNA.value
  return `${(n * 100).toFixed(1)}%`
}

const fullInfoDialogFields = computed(() => {
  const item = fullInfoDialogItem.value || {}
  const rows = []
  const pushIf = (label, ...vals) => {
    for (const v of vals) {
      const s = toSafeText(v).trim()
      if (s) {
        rows.push({ label, value: s })
        return
      }
    }
  }
  const type = inferItemType(item)
  const typeLabel = type === 'game' ? '游戏' : type === 'anime' ? '动画' : type === 'manga' ? '漫画' : ''
  const lang = normalizedUiLang.value
  const labels = lang === 'en'
    ? {
        type: 'Type',
        title: 'Title',
        year: 'Year',
        epVol: 'Episodes / Volumes',
        introZh: 'Intro (CN)',
        introRaw: 'Intro (Original)',
        tag: 'Genres / Tags',
        creator: 'Creator',
        approval: 'Approval Rate',
        approvalCn: 'CN Approval',
        approvalEn: 'EN Approval',
        bgm: 'Bangumi Score',
        mal: 'MAL Score',
        quality: 'Quality Score',
        source: 'CN Source',
        link: 'External Link'
      }
    : lang === 'ja'
      ? {
          type: '種類',
          title: 'タイトル',
          year: '年',
          epVol: '話数 / 巻数',
          introZh: '概要（中国語）',
          introRaw: '概要（原文）',
          tag: 'ジャンル / タグ',
          creator: '制作 / 作者',
          approval: '高評価率',
          approvalCn: '中国圏高評価率',
          approvalEn: '英語圏高評価率',
          bgm: 'Bangumi评分',
          mal: 'MAL评分',
          quality: '品質スコア',
          source: '中国語ソース',
          link: '外部リンク'
        }
      : {
          type: '条目类型',
          title: '标题',
          year: '年份',
          epVol: '集数/卷数',
          introZh: '简介（中文）',
          introRaw: '简介（原文）',
          tag: '题材/标签',
          creator: '创作者',
          approval: '好评率',
          approvalCn: '中文区好评率',
          approvalEn: '英文区好评率',
          bgm: 'Bangumi评分',
          mal: 'MAL评分',
          quality: '质量分',
          source: '中文来源',
          link: '外部链接'
        }
  const typedLabel = lang === 'en' ? (type === 'game' ? 'Game' : type === 'anime' ? 'Anime' : type === 'manga' ? 'Manga' : '') : lang === 'ja' ? (type === 'game' ? 'ゲーム' : type === 'anime' ? 'アニメ' : type === 'manga' ? 'マンガ' : '') : typeLabel
  pushIf(labels.type, typedLabel)
  pushIf(labels.title, recommendationTitle(item))
  pushIf(labels.year, item.year)
  pushIf(
    labels.epVol,
    item.episodes ? (lang === 'en' ? `${item.episodes} eps` : lang === 'ja' ? `${item.episodes}話` : `${item.episodes} 集`) : '',
    item.volumes ? (lang === 'en' ? `${item.volumes} vols` : lang === 'ja' ? `${item.volumes}巻` : `${item.volumes} 卷`) : ''
  )
  pushIf(labels.introZh, item.short_description_zh, item.about_the_game_zh, item.description_zh)
  pushIf(labels.introRaw, item.short_description, item.description, item.about_the_game)

  // Only keep original language for tags/creator as requested.
  if (type === 'game') {
    pushIf(labels.tag, item.genres, item.categories)
    pushIf(labels.creator, item.developers, item.publishers)
    pushIf(labels.approval, displayPercentOrNA(item.global_approval_rate))
    pushIf(labels.approvalCn, displayPercentOrNA(item.cn_approval_rate))
    pushIf(labels.approvalEn, displayPercentOrNA(item.en_approval_rate))
  } else if (type === 'anime') {
    pushIf(labels.tag, item.theme_text, item.genres_text)
    pushIf(labels.creator, item.creator_text, item.studio_text)
    pushIf(labels.bgm, safeDisplayScore(item.rating_bangumi))
    pushIf(labels.mal, safeDisplayScore(item.rating_mal))
  } else if (type === 'manga') {
    pushIf(labels.tag, item.tags_text, item.genres_text)
    pushIf(labels.creator, item.authors_text)
    pushIf(labels.bgm, safeDisplayScore(item.rating_bangumi))
    pushIf(labels.mal, safeDisplayScore(item.rating_mal))
  }

  pushIf(labels.quality, safeDisplayScore(item.quality_score))
  pushIf(labels.source, zhSourceLabel(item))
  pushIf(labels.link, recommendationPrimaryLink(item))
  return rows
})

const buildReason = (item) => {
  const type = inferItemType(item)

  if (type === 'game') {
    if (Array.isArray(item.support_games) && item.support_games.length) {
      const names = item.support_games.map((x) => x.name).filter(Boolean)
      if (names.length) {
        const joiner = normalizedUiLang.value === 'en' ? ', ' : '、'
        return `${langText('相似来源：', 'Similar seeds: ', '類似ソース：')}${names.join(joiner)}`
      }
    }
    const flags = []
    if (Number(item.meta_similarity_norm || item.meta_similarity || 0) >= 0.6) {
      flags.push(langText('元数据相近', 'Metadata aligned', 'メタデータ一致'))
    }
    if (Number(item.nlp_similarity_norm || item.nlp_similarity || 0) >= 0.6) {
      flags.push(langText('评论语义接近', 'Review semantics close', 'レビュー意味が近い'))
    }
    if (Number(item.region_stat_alignment || item.avg_sentiment_alignment || 0) >= 0.65) {
      flags.push(langText('区域反馈一致', 'Cross-region feedback aligned', '地域反応が一致'))
    }
    return flags.length ? flags.join(' / ') : langText('整体内容相似', 'Overall content similarity', '全体内容が類似')
  }

  if (type === 'anime') {
    const flags = []
    const theme = firstNum(item.theme_similarity_norm, item.theme_similarity, item.clean_theme_jaccard)
    const creator = firstNum(item.effective_creator_similarity_norm, item.effective_creator_similarity, item.creator_similarity)
    const quality = firstNum(item.raw_score_alignment, item.quality_score)
    if (theme !== null && theme >= 0.35) flags.push(langText('题材相似', 'Theme similarity', 'テーマ類似'))
    if (creator !== null && creator >= 0.2) flags.push(langText('创作者重合', 'Creator overlap', '制作者重複'))
    if (quality !== null && quality >= 0.25) flags.push(langText('质量接近', 'Quality close', '品質が近い'))
    return flags.length ? flags.join(' / ') : langText('整体题材相似', 'Overall thematic similarity', '全体テーマが類似')
  }

  const flags = []
  const tag = firstNum(item.clean_tag_jaccard, item.tag_jaccard, item.content_tag_jaccard)
  const author = firstNum(item.clean_author_jaccard, item.author_jaccard)
  const quality = firstNum(item.raw_score_alignment, item.quality_score)
  if (tag !== null && tag >= 0.25) flags.push(langText('标签相似', 'Tag similarity', 'タグ類似'))
  if (author !== null && author >= 0.2) flags.push(langText('作者重合', 'Author overlap', '作者重複'))
  if (quality !== null && quality >= 0.25) flags.push(langText('质量接近', 'Quality close', '品質が近い'))
  return flags.length ? flags.join(' / ') : langText('整体标签相似', 'Overall tag similarity', '全体タグが類似')
}

const toPct = (v) => {
  if (v === undefined || v === null || v === '') return '--'
  const n = Number(v)
  if (!Number.isFinite(n)) return '--'
  return `${(n * 100).toFixed(0)}%`
}

const firstNum = (...vals) => {
  for (const v of vals) {
    if (v === undefined || v === null || v === '') continue
    const n = Number(v)
    if (Number.isFinite(n)) return n
  }
  return null
}

const explainWeights = (item) => {
  const type = inferItemType(item)
  if (type === 'game') {
    return [
      { label: langText('元数据', 'Meta', 'メタ'), value: toPct(item.meta_similarity_norm || item.meta_similarity) },
      { label: langText('评论语义', 'Semantics', '意味'), value: toPct(item.nlp_similarity_norm || item.nlp_similarity) },
      { label: langText('区域一致', 'Region', '地域一致'), value: toPct(item.region_stat_alignment || item.avg_sentiment_alignment) }
    ]
  }
  if (type === 'anime') {
    return [
      { label: langText('题材', 'Theme', 'テーマ'), value: toPct(firstNum(item.theme_similarity_norm, item.theme_similarity, item.clean_theme_jaccard)) },
      { label: langText('创作者', 'Creator', '制作者'), value: toPct(firstNum(item.effective_creator_similarity_norm, item.effective_creator_similarity, item.creator_similarity)) },
      { label: langText('质量', 'Quality', '品質'), value: toPct(firstNum(item.raw_score_alignment, item.quality_score)) }
    ]
  }
  return [
    { label: langText('标签', 'Tag', 'タグ'), value: toPct(firstNum(item.clean_tag_jaccard, item.tag_jaccard, item.content_tag_jaccard)) },
    { label: langText('作者', 'Author', '作者'), value: toPct(firstNum(item.clean_author_jaccard, item.author_jaccard)) },
    { label: langText('质量', 'Quality', '品質'), value: toPct(firstNum(item.raw_score_alignment, item.quality_score)) }
  ]
}

const explainMatchText = (item) => {
  const type = inferItemType(item)
  if (type === 'game') {
    return shortText(
      pickLocalizedField(item, ['genres_zh', 'categories_zh'], ['genres', 'categories']),
      60
    )
  }
  if (type === 'anime') {
    return shortText(
      pickLocalizedField(item, ['theme_text_zh', 'creator_text_zh'], ['theme_text', 'creator_text']),
      60
    )
  }
  return shortText(
    pickLocalizedField(item, ['tags_text_zh', 'authors_text_zh'], ['tags_text', 'authors_text']),
    60
  )
}

const pickBestSearchMatch = (results, keyword) => {
  const list = Array.isArray(results) ? results : []
  if (!list.length) return null
  const target = String(keyword || '').trim().toLowerCase()
  if (!target) return list[0]

  const getName = (it) =>
    String(it?.name || it?.title_display || it?.name_zh || it?.title || it?.name_en || '')
      .trim()
      .toLowerCase()

  const exact = list.find((it) => getName(it) === target)
  if (exact) return exact

  const include = list.find((it) => getName(it).includes(target))
  return include || list[0]
}

const inferItemType = (item) => {
  if (!item) return contentType.value
  if (item.app_id || item.header_image || item.global_approval_rate !== undefined) return 'game'
  if (item.anime_uid || item.studio_text || item.creator_text || item.theme_text) return 'anime'
  if (item.manga_uid || item.authors_text || item.tags_text) return 'manga'
  return contentType.value
}

const formatPercent = (v) => `${(Number(v || 0) * 100).toFixed(1)}%`
const safeDisplayScore = (v) => (Number(v || 0) > 0 ? Number(v).toFixed(2) : uiNA.value)

const shortText = (text, maxLen = 80) => {
  if (!text) return uiNA.value
  const value = String(text).trim()
  return value.length > maxLen ? `${value.slice(0, maxLen)}...` : value
}

const handleImgError = (e, item) => {
  const el = e?.target
  if (!el) return

  const candidates = buildImageCandidates(item)
  const currentSrc = String(el.currentSrc || el.src || el.getAttribute('src') || '').trim()
  const failedRaw = String(el.dataset.failedSrcs || '')
  const failed = new Set(failedRaw.split('|').filter(Boolean))
  if (currentSrc) failed.add(currentSrc)
  const nextSrc = candidates.find((url) => !failed.has(url))

  if (nextSrc && nextSrc !== currentSrc) {
    el.dataset.failedSrcs = Array.from(failed).join('|')
    el.src = nextSrc
    return
  }

  delete el.dataset.failedSrcs
  el.src = PLACEHOLDER_IMAGE
}
</script>

<style scoped>
:global(*),
:global(*::before),
:global(*::after) {
  box-sizing: border-box;
}

:global(body) {
  margin: 0;
  background: #eef1f5;
  color: #243042;
  font-family: Inter, 'PingFang SC', 'Microsoft YaHei', sans-serif;
}

:global(.dark-theme body) {
  background: #131722;
}

:global(#app > .app-shell:not(:first-child)) {
  display: none !important;
}

.app-shell {
  min-height: 100vh;
  background: #eef1f5;
}

.topbar {
  --topbar-search-width: 560px;
  min-height: 64px;
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(220px, var(--topbar-search-width)) auto;
  grid-template-areas: "left search actions";
  align-items: center;
  gap: 12px;
  padding: 6px 12px;
  border-top: 4px solid #9ab7d4;
  border-bottom: 1px solid #d8e0ea;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(8px);
  position: sticky;
  top: 0;
  z-index: 220;
}

.topbar-left {
  grid-area: left;
  display: flex;
  align-items: center;
  gap: 16px;
  min-width: 0;
}

.brand-icon {
  width: 26px;
  height: 26px;
  border: 2px solid #7ea0c6;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #7ea0c6;
  font-size: 14px;
  flex: 0 0 auto;
}

.top-nav {
  display: flex;
  justify-content: flex-start;
  gap: 16px;
  flex: 1 1 auto;
  min-width: 0;
  overflow-x: auto;
  overflow-y: hidden;
  scrollbar-width: thin;
  scroll-behavior: smooth;
  padding-inline: 6px;
}

.topbar-search {
  grid-area: search;
  position: relative;
  display: flex;
  align-items: center;
  gap: 6px;
  justify-self: stretch;
  min-width: 0;
  width: 100%;
  max-width: none;
  z-index: 260;
}

.topbar.lang-en .topbar-search,
.topbar.lang-ja .topbar-search {
  min-width: 0;
}

.topbar-search-input {
  width: 100%;
  height: 32px;
  border: 1px solid #c9d6e7;
  border-radius: 14px;
  background: #ffffff;
  color: #334860;
  padding: 0 10px;
  font-size: 17px;
  outline: none;
}

.topbar.lang-en .topbar-search-input,
.topbar.lang-ja .topbar-search-input,
.topbar.lang-en .topbar-search-btn,
.topbar.lang-ja .topbar-search-btn {
  font-size: 16px;
}

.topbar-search-input:focus {
  border-color: #8fb0d8;
  box-shadow: 0 0 0 3px rgba(129, 161, 201, 0.15);
}

.topbar-search-btn {
  height: 32px;
  min-width: 68px;
  padding: 0 9px;
  flex: 0 0 auto;
  white-space: nowrap;
  font-size: 17px;
}

.site-search-cta-btn {
  border-color: #7e9ec3;
  background: linear-gradient(180deg, #ecf4ff 0%, #dfeeff 100%);
  color: #2f4f78;
  font-weight: 800;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.95),
    0 1px 3px rgba(86, 122, 166, 0.24);
}

.site-search-cta-btn:hover:not(:disabled) {
  border-color: #6d90bb;
  background: linear-gradient(180deg, #e3efff 0%, #d3e5fb 100%);
}

.site-search-dropdown {
  position: absolute;
  left: 0;
  right: 0;
  top: calc(100% + 8px);
  z-index: 400;
  border: 1px solid #d2deed;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.98);
  box-shadow: 0 14px 36px rgba(44, 70, 102, 0.15);
  padding: 10px;
  display: grid;
  gap: 8px;
}

.site-correction-row {
  font-size: 13px;
  color: #5f7490;
}

.site-suggest-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.site-suggest-chip {
  border: 1px solid #c8d7ea;
  border-radius: 999px;
  background: #f1f6fd;
  color: #486b95;
  font-size: 13px;
  font-weight: 700;
  padding: 5px 10px;
  cursor: pointer;
}

.site-result-list {
  display: grid;
  gap: 8px;
  max-height: 52vh;
  overflow: auto;
}

.site-result-item {
  width: 100%;
  border: 1px solid #dbe5f2;
  border-radius: 10px;
  background: #fff;
  text-align: left;
  padding: 8px 10px;
  cursor: pointer;
}

.site-result-title {
  color: #2a405a;
  font-weight: 800;
  line-height: 1.35;
}

.site-result-meta {
  margin-top: 3px;
  color: #6d819a;
  font-size: 13px;
}

.site-result-excerpt {
  margin-top: 4px;
  color: #536a85;
  font-size: 13px;
  line-height: 1.5;
}

.site-empty {
  color: #7588a3;
  font-size: 13px;
  padding: 8px 4px;
}

.topbar-actions {
  grid-area: actions;
  justify-self: end;
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: nowrap;
  white-space: nowrap;
  justify-content: flex-end;
  min-width: 0;
  overflow: visible;
}

.topbar.lang-en .topbar-mini-btn,
.topbar.lang-ja .topbar-mini-btn,
.topbar.lang-en .user-chip,
.topbar.lang-ja .user-chip {
  font-size: 16px;
}

.topbar.lang-en .nav-btn,
.topbar.lang-ja .nav-btn {
  font-size: 16px;
}

.lang-btn {
  min-width: 44px;
  padding: 0 10px;
}

.lang-cycle-btn {
  min-width: 62px;
  font-weight: 800;
  letter-spacing: 0.02em;
}

.lang-btn.active {
  color: #fff;
  background: linear-gradient(135deg, #6f93c2, #557caf);
}

.user-chip {
  height: 32px;
  border: 1px solid #c7d4e3;
  border-radius: 8px;
  background: linear-gradient(180deg, #ffffff, #f4f8fc);
  color: #42546a;
  padding: 0 9px;
  font-size: 17px;
  font-weight: 700;
  cursor: pointer;
  max-width: 150px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex: 0 0 auto;
}

.user-chip.guest-auth-chip {
  min-width: 112px;
}

.user-chip.guest-auth-chip-wide {
  min-width: 176px;
  max-width: 240px;
  padding: 0 14px;
}

.topbar-mini-btn {
  height: 32px;
  min-width: 0;
  padding: 0 10px;
  flex: 0 0 auto;
  font-size: 17px;
}

.notify-btn {
  position: relative;
}

.notify-badge {
  margin-left: 6px;
  min-width: 20px;
  height: 20px;
  padding: 0 6px;
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 800;
  color: #fff;
  background: #db5c62;
}

.nav-btn {
  border: 0;
  background: transparent;
  font-size: 17px;
  font-weight: 700;
  color: #35455a;
  padding: 6px 2px;
  line-height: 1.1;
  white-space: nowrap;
  flex: 0 0 auto;
  cursor: pointer;
  border-bottom: 3px solid transparent;
}

.nav-btn.active {
  color: #7b99c4;
  border-bottom-color: #7b99c4;
}


.page-main {
  width: min(1560px, 100%);
  max-width: 1560px;
  margin: 0 auto;
  padding: 12px 12px 24px;
}

.panel-section {
  min-height: calc(100vh - 110px);
}

.compact-card {
  background: rgba(255, 255, 255, 0.75);
  border: 1px solid #d9e2ec;
  border-radius: 10px;
  box-shadow: 0 4px 14px rgba(47, 78, 120, 0.045);
}

.search-panel,
.personal-panel,
.stat-panel,
.about-panel,
.detail-card,
.recommend-panel {
  margin-bottom: 14px;
}

.search-panel,
.personal-panel,
.stat-panel,
.about-panel,
.recommend-panel {
  padding: 12px 14px;
}

.mode-row,
.search-row,
.section-head {
  display: flex;
  align-items: center;
}

.search-row {
  gap: 10px;
  flex-wrap: wrap;
}

.search-row.center {
  justify-content: center;
}

.content-switch {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.content-switch.with-gap {
  margin-bottom: 12px;
}

.type-pill {
  border: 1px solid #c7d4e3;
  background: #f7f9fc;
  color: #42546a;
  border-radius: 999px;
  padding: 6px 12px;
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
}

.type-pill.active {
  background: #7b99c4;
  color: #ffffff;
  border-color: #7b99c4;
}

.type-pill:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.type-pill.unavailable {
  opacity: 0.6;
}

.field-label {
  font-size: 16px;
  font-weight: 700;
  color: #3a4a60;
}

.search-input {
  width: min(460px, 100%);
  height: 34px;
  border: 1px solid #d4dce6;
  background: #f5f7fa;
  border-radius: 8px;
  padding: 0 12px;
  font-size: 13px;
  color: #334155;
}

.search-input:focus {
  outline: none;
  border-color: #8aa7cf;
  background: #ffffff;
}

.primary-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 34px;
  min-width: 96px;
  border: 0;
  border-radius: 8px;
  background: #7b99c4;
  color: #ffffff;
  font-weight: 700;
  font-family: inherit;
  line-height: 1;
  text-decoration: none;
  cursor: pointer;
}

.primary-btn:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.ghost-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 34px;
  min-width: 88px;
  border: 1px solid #c7d4e3;
  border-radius: 8px;
  background: #f8fafc;
  color: #4d6179;
  font-size: 15px;
  font-weight: 700;
  font-family: inherit;
  line-height: 1;
  text-decoration: none;
  cursor: pointer;
  white-space: nowrap;
}

.switch-line {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  color: #53657a;
  font-weight: 600;
}

.quick-chip {
  border: 1px solid #c7d4e3;
  background: #ffffff;
  color: #42546a;
  border-radius: 999px;
  padding: 6px 10px;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}

.quick-chip:hover {
  background: #f7f9fc;
}

.result-dropdown {
  margin-top: 10px;
  display: grid;
  gap: 6px;
}

.result-card-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.result-option {
  width: 100%;
  text-align: left;
  border: 1px solid #d7e0ea;
  background: #ffffff;
  padding: 8px 10px;
  cursor: pointer;
  border-radius: 8px;
}

.result-card {
  display: grid;
  grid-template-columns: 92px 1fr;
  align-items: stretch;
  padding: 0;
  overflow: hidden;
}

.cover-bg-wrap {
  position: relative;
  overflow: hidden;
  isolation: isolate;
}

.cover-bg-wrap::before {
  content: '';
  position: absolute;
  inset: 0;
  background-image: var(--cover-bg-image);
  background-size: cover;
  background-position: center;
  transform: scale(1.08);
  filter: blur(10px) saturate(1.08);
  opacity: 0.4;
  z-index: 0;
}

.cover-bg-wrap > img,
.cover-bg-wrap > a,
.cover-bg-wrap > .empty-cover {
  position: relative;
  z-index: 1;
}

.result-card-cover-wrap {
  border-right: 1px solid #d7e0ea;
  background: #eef3f8;
}

.result-card-cover {
  width: 100%;
  height: 100%;
  min-height: 82px;
  object-fit: contain;
  background: rgba(230, 238, 247, 0.45);
}

.result-card-cover.poster {
  min-height: 126px;
}

.result-card-body {
  padding: 8px 10px;
}

.result-title {
  font-weight: 700;
  margin-bottom: 3px;
  font-size: 14px;
  color: #25364b;
}

.result-desc {
  color: #64748b;
  font-size: 12px;
  line-height: 1.45;
}

.detail-card {
  display: grid;
  grid-template-columns: 260px 1fr;
  gap: 14px;
  padding: 12px 14px;
}

.detail-cover {
  width: 100%;
  height: 340px;
  object-fit: contain;
  background: rgba(219, 228, 238, 0.44);
}

.detail-cover.poster {
  height: 372px;
}

.card-cover {
  width: 100%;
  height: 220px;
  object-fit: contain;
  background: rgba(219, 228, 238, 0.44);
}

.card-cover.poster {
  height: 276px;
}

.card-cover-link {
  display: block;
}

.empty-cover {
  display: flex;
  align-items: center;
  justify-content: center;
  color: #7b8794;
}

.detail-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.detail-title {
  margin: 0;
  font-size: 22px;
  color: #25364b;
  line-height: 1.2;
}

.detail-tags {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 8px;
}

.detail-tag {
  display: inline-flex;
  align-items: center;
  padding: 4px 8px;
  background: #f4f7fb;
  border: 1px solid #d7e0ea;
  border-radius: 999px;
  color: #5b6b81;
  font-size: 12px;
}

.detail-score {
  min-width: 98px;
  padding: 8px 10px;
  background: #f7f9fc;
  border: 1px solid #d7e0ea;
  text-align: center;
}

.detail-score-label {
  color: #74859b;
  font-size: 12px;
}

.detail-score-value {
  font-size: 20px;
  font-weight: 800;
  color: #31465f;
  margin-top: 2px;
}

.detail-desc {
  margin-top: 10px;
  color: #4a5b70;
  line-height: 1.65;
  font-size: 14px;
}

.detail-info-grid {
  margin-top: 10px;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.info-item {
  border: 1px solid #d7e0ea;
  background: #f8fafc;
  padding: 8px 10px;
  border-radius: 8px;
}

.info-label {
  font-size: 12px;
  color: #7a889b;
  margin-bottom: 4px;
}

.info-value {
  color: #334155;
  line-height: 1.45;
  font-size: 14px;
}

.section-head {
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.section-head.simple {
  justify-content: flex-start;
}

.section-head h3 {
  margin: 0;
  font-size: 19px;
  color: #31465f;
}

.section-top-gap {
  margin-top: 18px;
}

.region-tabs {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.region-btn {
  border: 1px solid #c7d4e3;
  background: #f8fafc;
  color: #516173;
  border-radius: 999px;
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}

.region-btn.active {
  color: #ffffff;
}

.region-btn.cn.active {
  background: #5b8fd1;
  border-color: #5b8fd1;
}

.region-btn.jp.active {
  background: #8b7cc8;
  border-color: #8b7cc8;
}

.region-btn.en.active {
  background: #5f9f86;
  border-color: #5f9f86;
}

.recommend-grid,
.seed-grid,
.stats-grid {
  display: grid;
  gap: 10px;
}

.recommend-grid {
  grid-template-columns: repeat(5, minmax(0, 1fr));
}

.seed-grid {
  grid-template-columns: repeat(5, minmax(0, 1fr));
}

.recommend-card {
  border: 1px solid #d7e0ea;
  background: #ffffff;
  border-radius: 8px;
  overflow: hidden;
}

.card-cover-wrap {
  position: relative;
}

.rank-badge {
  position: absolute;
  top: 6px;
  left: 6px;
  background: rgba(48, 66, 95, 0.88);
  color: #ffffff;
  font-weight: 700;
  font-size: 12px;
  padding: 3px 7px;
  border-radius: 999px;
}

.rank-badge.seed {
  background: #7b99c4;
}

.card-body {
  padding: 10px;
}

.card-title {
  display: block;
  color: #24364c;
  font-size: 15px;
  font-weight: 800;
  line-height: 1.35;
  text-decoration: none;
}

.card-title.static {
  text-decoration: none;
}

.card-meta {
  margin-top: 6px;
  color: #56677c;
  font-size: 13px;
  line-height: 1.45;
}

.card-meta.muted {
  color: #7a8899;
}

.card-desc {
  margin-top: 8px;
  color: #425365;
  font-size: 13px;
  line-height: 1.55;
  min-height: 52px;
}

.tiny-link-btn {
  margin-top: 4px;
  border: 0;
  background: transparent;
  color: #5b84b5;
  font-weight: 700;
  font-family: inherit;
  font-size: 13px;
  padding: 0;
  cursor: pointer;
}

.reason-box {
  margin-top: 8px;
  padding: 7px 8px;
  background: #f7f9fc;
  border: 1px solid #d7e0ea;
  color: #536579;
  font-size: 13px;
  line-height: 1.45;
}

.profile-bar,
.notice-line,
.compact-note {
  margin-top: 10px;
  border: 1px solid #d7e0ea;
  background: #f8fafc;
  padding: 10px 12px;
}

.profile-bar {
  display: flex;
  align-items: center;
  gap: 10px;
}

.profile-avatar {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  object-fit: cover;
}

.profile-name {
  font-size: 16px;
  font-weight: 800;
  color: #2a3d54;
}

.profile-meta {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  color: #667789;
  font-size: 13px;
  margin-top: 4px;
}

.notice-line,
.compact-note {
  color: #516173;
  line-height: 1.7;
}

.timing-line {
  margin-top: 8px;
  color: #5f6f82;
  font-size: 12px;
  line-height: 1.6;
}

.source-line {
  margin-top: 4px;
  color: #607287;
  font-size: 12px;
}

.detail-source {
  margin-bottom: 10px;
}

.stats-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.stat-card {
  border: 1px solid #d7e0ea;
  background: #ffffff;
  padding: 12px;
  border-radius: 8px;
}

.stat-label {
  color: #738196;
  font-size: 12px;
}

.stat-value {
  margin-top: 6px;
  font-size: 24px;
  font-weight: 800;
  color: #2d425a;
}

.stat-desc {
  margin-top: 6px;
  color: #637489;
  font-size: 13px;
}

.about-panel h3 {
  margin-top: 0;
}

.about-panel p {
  color: #4f6278;
  line-height: 1.65;
  font-size: 14px;
}

.about-lead {
  margin-bottom: 10px;
}

.about-note {
  margin: 0 0 12px;
  color: #61738a;
  line-height: 1.7;
}

.about-kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 10px;
}

.about-section-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.about-subcard {
  border: 1px solid #d7e0ea;
  border-radius: 8px;
  padding: 10px;
  background: #fbfdff;
}

.about-subcard h4 {
  margin: 0 0 8px;
  font-size: 14px;
  color: #2a3d54;
}

.about-subcard ul {
  margin: 0;
  padding-left: 18px;
  color: #4f6278;
  line-height: 1.55;
  font-size: 13px;
}

.about-subcard-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}

.about-subcard-head h4 {
  margin: 0;
}

.about-refresh-btn {
  min-width: 92px;
  height: 30px;
  font-size: 12px;
  padding: 0 10px;
}

.about-conn-list {
  display: grid;
  gap: 6px;
}

.about-conn-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.about-conn-label {
  color: #445a72;
  font-size: 13px;
  font-weight: 700;
}

.about-status-badge {
  display: inline-flex;
  align-items: center;
  border-radius: 999px;
  border: 1px solid transparent;
  padding: 2px 8px;
  font-size: 12px;
  font-weight: 700;
  white-space: nowrap;
}

.about-status-badge.is-ok {
  color: #216947;
  background: #e4f5ec;
  border-color: #afd8be;
}

.about-status-badge.is-warn {
  color: #8a5a15;
  background: #fff2dc;
  border-color: #f0cd94;
}

.about-status-badge.is-error {
  color: #8f2e2e;
  background: #fde8e8;
  border-color: #efb0b0;
}

.about-status-badge.is-muted {
  color: #576a80;
  background: #edf2f8;
  border-color: #cdd8e7;
}

.about-status-badge.is-info {
  color: #2f567e;
  background: #e9f1fc;
  border-color: #b9cfe9;
}

.about-conn-detail {
  color: #5c6f85;
  line-height: 1.55;
  font-size: 12px;
}

.about-conn-note {
  margin-top: 8px;
  color: #6f8197;
  font-size: 12px;
}

.about-conn-error {
  margin-top: 8px;
  color: #a34a4a;
  font-size: 12px;
}

.auth-panel {
  display: grid;
  gap: 14px;
}

.auth-form-grid {
  display: grid;
  gap: 12px;
}

.auth-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.auth-user-card {
  padding: 14px;
  border-radius: 12px;
  background: linear-gradient(135deg, rgba(123, 153, 196, 0.09), rgba(92, 143, 201, 0.04));
}

.auth-user-name {
  margin-bottom: 8px;
  font-size: 18px;
  font-weight: 700;
  color: #2f425a;
}

.auth-user-meta,
.auth-hint {
  color: #61738a;
  line-height: 1.7;
}

.decision-flow-panel {
  margin-top: 10px;
  border: 1px solid #d7e0ea;
  background: #f8fafc;
  padding: 10px;
}

.decision-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.decision-grid select,
.decision-grid input {
  height: 32px;
  border: 1px solid #d4dce6;
  border-radius: 8px;
  background: #ffffff;
  padding: 0 8px;
  color: #334155;
}

.range-inline {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
  align-items: center;
  gap: 6px;
}

.range-inline span {
  color: #73839a;
  font-size: 13px;
}

.decision-actions {
  margin-top: 8px;
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}

.decision-note {
  color: #64748b;
  font-size: 12px;
}

.home-shell {
  display: grid;
  gap: 14px;
}

.home-hero {
  position: relative;
  overflow: hidden;
  border: 1px solid #b8c8dc;
  border-radius: 14px;
  min-height: 230px;
  background:
    radial-gradient(circle at 12% 18%, rgba(125, 162, 212, 0.33), transparent 42%),
    radial-gradient(circle at 88% 16%, rgba(74, 129, 204, 0.28), transparent 46%),
    linear-gradient(130deg, #f6f9fd 0%, #e6eef8 52%, #d8e4f2 100%);
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  align-items: stretch;
}

.home-hero-main {
  padding: 20px 20px;
  z-index: 2;
}

.home-title {
  margin: 0;
  font-size: clamp(24px, 2.2vw, 34px);
  line-height: 1.15;
  letter-spacing: -0.02em;
  font-weight: 900;
  font-family: "Space Grotesk", "Noto Sans SC", "PingFang SC", sans-serif;
  color: #26374d;
  text-shadow: 0 2px 0 rgba(255, 255, 255, 0.65);
  white-space: normal;
}

.home-subtitle {
  margin: 12px 0 0;
  font-size: clamp(16px, 1.5vw, 22px);
  line-height: 1.35;
  font-weight: 700;
  color: #3d5471;
  max-width: 860px;
}


.home-hero-art {
  position: relative;
  overflow: hidden;
}

.home-orb {
  position: absolute;
  border-radius: 999px;
  filter: blur(2px);
  opacity: 0.84;
  animation: homeFloat 7s ease-in-out infinite;
}

.home-orb.orb-a {
  width: 180px;
  height: 180px;
  right: 56px;
  top: 36px;
  background: radial-gradient(circle at 35% 35%, rgba(114, 167, 227, 0.78), rgba(68, 123, 196, 0.2));
}

.home-orb.orb-b {
  width: 130px;
  height: 130px;
  right: 154px;
  bottom: 28px;
  background: radial-gradient(circle at 35% 35%, rgba(153, 182, 228, 0.8), rgba(89, 144, 210, 0.25));
  animation-delay: 0.8s;
}

.home-orb.orb-c {
  width: 86px;
  height: 86px;
  right: 42px;
  bottom: 22px;
  background: radial-gradient(circle at 35% 35%, rgba(205, 228, 255, 0.85), rgba(113, 158, 218, 0.24));
  animation-delay: 1.3s;
}

.home-grid {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(to right, rgba(103, 136, 180, 0.16) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(103, 136, 180, 0.16) 1px, transparent 1px);
  background-size: 34px 34px;
  mask-image: linear-gradient(to left, rgba(0, 0, 0, 1), transparent 70%);
}

.home-assistant-panel {
  border-radius: 12px;
  border-color: #c8d7e9;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.9), rgba(247, 251, 255, 0.9));
}

@keyframes homeFloat {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-8px); }
}

.assistant-panel {
  padding: 16px 18px;
}

.assistant-engine-row {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
  margin-bottom: 10px;
}


.assistant-input-row {
  margin-top: 14px;
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
}

.assistant-input {
  flex: 1;
  min-width: 360px;
}

.assistant-session-actions {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}


.assistant-message-list {
  margin-top: 14px;
  display: grid;
  gap: 10px;
  max-height: 58vh;
  overflow: auto;
  padding-right: 4px;
}

.assistant-turn {
  border: 1px solid #d7e0ea;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.86);
  padding: 8px;
  display: grid;
  gap: 8px;
}

.assistant-message {
  border: 1px solid #e3eaf2;
  background: #ffffff;
  padding: 12px;
  border-radius: 10px;
}

.assistant-message.user {
  border-left: 4px solid #7b99c4;
}

.assistant-message.assistant {
  border-left: 4px solid #5f9f86;
}

.assistant-role {
  font-size: 12px;
  color: #6e7e92;
  font-weight: 700;
}

.assistant-text {
  margin-top: 4px;
  color: #334155;
  line-height: 1.7;
}

.assistant-action-row {
  margin-top: 10px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.assistant-recommend-grid {
  margin-top: 12px;
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.weight-row {
  margin-top: 8px;
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.full-info-dialog {
  display: grid;
  grid-template-columns: 220px 1fr;
  gap: 14px;
}

.full-info-cover-wrap {
  border: 1px solid #d7e0ea;
  border-radius: 8px;
  overflow: hidden;
  background: #e2eaf3;
}

.full-info-cover {
  width: 100%;
  aspect-ratio: 3 / 4;
  object-fit: contain;
  display: block;
  background: #e2eaf3;
}

.full-info-content {
  max-height: 62vh;
  overflow: auto;
  border: 1px solid #d7e0ea;
  border-radius: 8px;
}

.full-info-row {
  border-bottom: 1px solid #ebf0f6;
  padding: 10px 12px;
}

.full-info-row:last-child {
  border-bottom: none;
}

.full-info-label {
  color: #51647b;
  font-size: 12px;
  font-weight: 700;
  margin-bottom: 4px;
}

.full-info-value {
  color: #334155;
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.weight-chip {
  border: 1px solid #c7d4e3;
  background: #eef4fb;
  color: #41566f;
  font-size: 12px;
  border-radius: 999px;
  padding: 3px 8px;
  font-weight: 700;
}

.distribution-search-row {
  margin-top: 14px;
}

.distribution-filter-grid {
  margin-top: 14px;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}

.dist-filter-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
  color: #53657a;
  font-size: 13px;
  font-weight: 700;
}

.dist-filter-item input {
  height: 34px;
  border: 1px solid #d4dce6;
  border-radius: 8px;
  background: #ffffff;
  padding: 0 10px;
  color: #334155;
}

.axis-inline {
  min-width: 220px;
}

.axis-inline select {
  height: 34px;
  border: 1px solid #d4dce6;
  border-radius: 8px;
  background: #ffffff;
  padding: 0 10px;
  color: #334155;
}

.distribution-stats-grid {
  margin-top: 14px;
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.distribution-guide {
  margin-top: 10px;
  border: 1px solid #d7e0ea;
  background: #f8fbff;
  border-radius: 10px;
  padding: 10px 12px;
}

.distribution-guide-title {
  color: #2c4564;
  font-size: 14px;
  font-weight: 800;
  margin-bottom: 4px;
}

.distribution-guide-line {
  color: #52657d;
  font-size: 13px;
  line-height: 1.65;
}

.distribution-canvas-wrap {
  margin-top: 14px;
  border: 1px solid #d7e0ea;
  background: #ffffff;
  border-radius: 10px;
  padding: 8px;
  position: relative;
}

.distribution-axis-caption {
  padding: 4px 6px 8px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 13px;
  color: #5c6f88;
  font-weight: 600;
}

.distribution-axis-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.dist-filter-item.compact {
  flex-direction: row;
  align-items: center;
  gap: 6px;
}

.distribution-axis-summary {
  color: #5b6f88;
  font-weight: 700;
}

.distribution-svg {
  width: 100%;
  height: auto;
  aspect-ratio: 1000 / 620;
  max-height: 560px;
  display: block;
}

.cluster-inline {
  flex-direction: row;
  align-items: center;
  gap: 8px;
}

.cluster-inline input {
  width: 86px;
}

.cluster-list {
  margin-top: 10px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.plot-frame {
  fill: #fbfcfe;
  stroke: #aac0d8;
  stroke-width: 1.2;
}

.axis-zero-line {
  stroke: #aeb8c5;
  stroke-dasharray: 5 5;
  stroke-width: 1;
}

.axis-main-line {
  stroke: #7990ab;
  stroke-width: 1.2;
}

.axis-tick-line {
  stroke: #8da2bb;
  stroke-width: 1;
}

.axis-tick-text {
  fill: #4f637b;
  font-size: 12px;
  font-weight: 600;
}

.axis-name-text {
  fill: #425873;
  font-size: 13px;
  font-weight: 700;
}

.dist-dot {
  fill: rgba(115, 152, 205, 0.62);
  stroke: rgba(43, 72, 107, 0.45);
  stroke-width: 0.7;
}

.dist-dot.target {
  fill: #ef4444 !important;
  stroke: #ffffff;
  stroke-width: 2.2;
}

.dist-target-ring {
  fill: none;
  stroke: #ef4444;
  stroke-width: 2.4;
  stroke-dasharray: 4 3;
}

.dist-hover-card {
  position: absolute;
  z-index: 9;
  width: 170px;
  border: 1px solid #d7e0ea;
  background: rgba(255, 255, 255, 0.96);
  border-radius: 10px;
  box-shadow: 0 8px 18px rgba(39, 65, 95, 0.2);
  padding: 8px;
  pointer-events: none;
}

.dist-hover-cover-wrap {
  width: 100%;
  border-radius: 8px;
  overflow: hidden;
  background: #dbe4ee;
}

.dist-hover-cover {
  width: 100%;
  aspect-ratio: 16 / 9;
  object-fit: contain;
  display: block;
  background: #dbe4ee;
}

.dist-hover-cover.poster {
  aspect-ratio: 3 / 4;
}

.dist-hover-cover.game {
  /* Steam header images are much wider; use near-native ratio to avoid big white bands. */
  aspect-ratio: 460 / 215;
  object-fit: cover;
  object-position: center;
  background: transparent;
}

.dist-hover-title {
  margin-top: 8px;
  color: #23374d;
  font-size: 12px;
  font-weight: 700;
  line-height: 1.4;
}

.dist-dot.cluster-0 { fill: rgba(86, 145, 214, 0.72); }
.dist-dot.cluster-1 { fill: rgba(226, 118, 169, 0.72); }
.dist-dot.cluster-2 { fill: rgba(106, 177, 116, 0.72); }
.dist-dot.cluster-3 { fill: rgba(245, 166, 75, 0.72); }
.dist-dot.cluster-4 { fill: rgba(139, 122, 210, 0.72); }
.dist-dot.cluster-5 { fill: rgba(80, 171, 184, 0.72); }
.dist-dot.cluster-6 { fill: rgba(214, 132, 132, 0.72); }
.dist-dot.cluster-7 { fill: rgba(132, 169, 92, 0.72); }

@media (max-width: 1400px) {
  .topbar {
    grid-template-columns: minmax(0, 1fr) minmax(220px, var(--topbar-search-width)) minmax(0, auto);
    gap: 8px;
    padding: 8px 10px;
  }

  .user-chip {
    max-width: 144px;
  }

  .user-chip.guest-auth-chip-wide {
    min-width: 158px;
    max-width: 200px;
  }

  .topbar-mini-btn {
    min-width: 54px;
    padding: 0 8px;
  }

  .lang-btn {
    min-width: 34px;
    padding: 0 7px;
  }

  .recommend-grid,
  .seed-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }

  .detail-info-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .result-card-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 1180px) {
  .topbar {
    grid-template-columns: minmax(0, 1fr) auto;
    grid-template-areas:
      "left actions"
      "search search";
    align-items: start;
  }

  .topbar-search {
    margin-top: 2px;
  }

  .topbar-actions {
    max-width: 100%;
  }

  .user-chip {
    max-width: 128px;
  }

  .recommend-grid,
  .seed-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .distribution-filter-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .decision-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .assistant-recommend-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .distribution-axis-caption {
    justify-content: flex-start;
  }

  .full-info-dialog {
    grid-template-columns: 1fr;
  }

  .result-card-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .home-hero {
    grid-template-columns: 1fr;
  }

  .home-hero-art {
    min-height: 170px;
  }
}

@media (max-width: 960px) {
  .topbar {
    grid-template-columns: 1fr;
    grid-template-areas:
      "left"
      "search"
      "actions";
    gap: 10px;
    height: auto;
    padding: 12px;
  }

  .top-nav {
    justify-content: flex-start;
    flex-wrap: wrap;
  }

  .topbar-actions {
    justify-self: stretch;
    justify-content: flex-start;
  }

  .topbar-search {
    width: 100%;
  }

  .site-search-dropdown {
    left: 0;
    right: 0;
  }

  .user-chip {
    max-width: none;
  }

  .detail-card {
    grid-template-columns: 1fr;
  }

  .detail-info-grid,
  .stats-grid,
  .recommend-grid,
  .seed-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .about-kpi-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .distribution-filter-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .decision-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .result-card-grid {
    grid-template-columns: 1fr;
  }

  .home-title {
    font-size: clamp(22px, 5vw, 32px);
    white-space: normal;
  }

  .full-info-dialog {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .page-main {
    padding: 10px;
  }

  .detail-info-grid,
  .stats-grid,
  .recommend-grid,
  .seed-grid {
    grid-template-columns: 1fr;
  }

  .about-kpi-grid,
  .about-section-grid {
    grid-template-columns: 1fr;
  }

  .distribution-filter-grid {
    grid-template-columns: 1fr;
  }

  .decision-grid {
    grid-template-columns: 1fr;
  }

  .assistant-input-row {
    flex-direction: column;
    align-items: flex-start;
  }

  .assistant-input {
    min-width: 100%;
    width: 100%;
  }

  .assistant-recommend-grid {
    grid-template-columns: 1fr;
  }


  .home-hero-main {
    padding: 20px 16px;
  }

  .search-row.center,
  .section-head {
    align-items: flex-start;
    justify-content: flex-start;
  }
}
</style>

