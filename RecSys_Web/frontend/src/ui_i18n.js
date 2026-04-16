import { ref } from 'vue'

const STORAGE_KEY = 'acg_ui_lang'
const DEFAULT_LANG = 'zh'

export const UI_LANG_OPTIONS = [
  { code: 'zh', label: '中文', short: '中文' },
  { code: 'en', label: 'English', short: 'EN' },
  { code: 'ja', label: '日本語', short: '日' }
]

function normalizeLang(value) {
  const raw = String(value || '').trim().toLowerCase()
  if (raw === 'en' || raw === 'ja' || raw === 'zh') return raw
  return DEFAULT_LANG
}

function readInitialLang() {
  try {
    return normalizeLang(window.localStorage.getItem(STORAGE_KEY) || DEFAULT_LANG)
  } catch {
    return DEFAULT_LANG
  }
}

export const uiLang = ref(readInitialLang())

export function setUiLang(langCode) {
  const next = normalizeLang(langCode)
  uiLang.value = next
  try {
    window.localStorage.setItem(STORAGE_KEY, next)
  } catch {
    // ignore storage failure
  }
}

export function cycleUiLang() {
  const idx = UI_LANG_OPTIONS.findIndex((x) => x.code === uiLang.value)
  const next = UI_LANG_OPTIONS[(idx + 1 + UI_LANG_OPTIONS.length) % UI_LANG_OPTIONS.length]
  setUiLang(next.code)
}

export function uiLangLabel(code) {
  const found = UI_LANG_OPTIONS.find((x) => x.code === normalizeLang(code))
  return found ? found.label : UI_LANG_OPTIONS[0].label
}

const EXACT_TEXTS = {
  '跨地域 ACG 智能推荐与社区新闻门户': {
    en: 'Cross-Region ACG Smart Recommendation, Community & News Portal',
    ja: '越境ACGスマート推薦・コミュニティ＆ニュースポータル'
  },
  '跨地域 ACG 推荐系统': { en: 'Cross-Region ACG Recommendation System', ja: '越境ACG推薦システム' },
  '全站搜索：论坛、新闻、推荐库': { en: 'Search all: forum, news, recommendation library', ja: '全体検索：フォーラム・ニュース・推薦ライブラリ' },
  '搜索中...': { en: 'Searching...', ja: '検索中...' },
  '全站搜': { en: 'Search All', ja: '全体検索' },
  '你是否想搜索：': { en: 'Did you mean:', ja: 'もしかして：' },
  '无摘要': { en: 'No summary', ja: '要約なし' },
  '没有找到匹配结果': { en: 'No matching results found', ja: '一致する結果が見つかりません' },
  '登录 / 注册': { en: 'Sign In / Sign Up', ja: 'ログイン / 登録' },
  '提醒': { en: 'Alerts', ja: '通知' },
  '个人中心': { en: 'Profile', ja: 'マイページ' },
  '退出': { en: 'Logout', ja: 'ログアウト' },
  '交互式决策流': { en: 'Interactive Decision Flow', ja: 'インタラクティブ意思決定フロー' },
  '类型': { en: 'Type', ja: 'タイプ' },
  '题材': { en: 'Theme', ja: '題材' },
  '偏好类型': { en: 'Preference Type', ja: '嗜好タイプ' },
  '题材关键词': { en: 'Theme Keywords', ja: 'テーマキーワード' },
  '如：科幻、校园、悬疑': { en: 'e.g. sci-fi, campus, mystery', ja: '例：SF・学園・ミステリー' },
  '年份区间': { en: 'Year Range', ja: '年の範囲' },
  '评分区间': { en: 'Score Range', ja: '評価範囲' },
  '年份下限': { en: 'Min Year', ja: '年の下限' },
  '评分下限': { en: 'Min Score', ja: '評価下限' },
  '生成中...': { en: 'Generating...', ja: '生成中...' },
  '根据偏好生成推荐': { en: 'Generate by Preference', ja: '嗜好で推薦生成' },
  '不知道看什么（随机）': { en: "Don't Know What to Watch (Random)", ja: '何を見るか迷ったら（ランダム）' },
  '会先选一个种子条目，再进入相似推荐列表': { en: 'A seed item is selected first, then similar recommendations are generated.', ja: 'まずシード項目を選び、次に類似推薦を生成します。' },
  '搜索': { en: 'Search', ja: '検索' },
  '暂无图片': { en: 'No Image', ja: '画像なし' },
  '中文来源：': { en: 'Chinese source: ', ja: '中国語ソース：' },
  '暂无': { en: 'N/A', ja: 'なし' },
  '查看完整信息': { en: 'View Full Info', ja: '詳細を見る' },
  '使用已绑定账号': { en: 'Use Bound Account', ja: '連携アカウントを使用' },
  '加载中...': { en: 'Loading...', ja: '読み込み中...' },
  '接入': { en: 'Connect', ja: '連携' },
  '未知': { en: 'Unknown', ja: '不明' },
  '智能推荐工作台': { en: 'Smart Recommendation Console', ja: 'スマート推薦ワークベンチ' },
  '规则引擎': { en: 'Rule Engine', ja: 'ルールエンジン' },
  '发送': { en: 'Send', ja: '送信' },
  '保存会话': { en: 'Save Session', ja: 'セッション保存' },
  '读取会话': { en: 'Load Session', ja: 'セッション読込' },
  '复制分享链接': { en: 'Copy Share Link', ja: '共有リンクをコピー' },
  '清除会话': { en: 'Clear Session', ja: 'セッション消去' },
  '你': { en: 'You', ja: 'あなた' },
  '助手': { en: 'Assistant', ja: 'アシスタント' },
  '打开对应相似推荐': { en: 'Open Related Similar Recs', ja: '該当する類似推薦を開く' },
  '散点视图': { en: 'Scatter View', ja: '散布図' },
  '数据地图': { en: 'Data Map', ja: 'データマップ' },
  '聚类数': { en: 'Clusters', ja: 'クラスタ数' },
  '搜索候选': { en: 'Search Candidates', ja: '候補検索' },
  '重算聚类': { en: 'Recluster', ja: 'クラスタ再計算' },
  '刷新分布': { en: 'Refresh Distribution', ja: '分布更新' },
  '总条目': { en: 'Total Items', ja: '総件数' },
  '筛选后': { en: 'After Filter', ja: '絞り込み後' },
  '展示点数': { en: 'Displayed Points', ja: '表示点数' },
  '定位状态': { en: 'Locate Status', ja: '位置特定状態' },
  '已定位': { en: 'Located', ja: '特定済み' },
  '未定位': { en: 'Not Located', ja: '未特定' },
  '过滤 0 值点': { en: 'Hide Zero-Value Points', ja: '0値ポイントを除外' },
  '横轴': { en: 'X Axis', ja: 'X軸' },
  '纵轴': { en: 'Y Axis', ja: 'Y軸' },
  '全部': { en: 'All', ja: 'すべて' },
  '当前筛选下无数据点': { en: 'No points under current filters', ja: '現在の条件ではデータ点がありません' },
  '关于本项目': { en: 'About This Project', ja: '本プロジェクトについて' },
  '账号中心': { en: 'Account Center', ja: 'アカウントセンター' },
  '登录系统': { en: 'Sign In', ja: 'ログイン' },
  '注册用户': { en: 'Sign Up', ja: 'ユーザー登録' },
  '当前账号还没有简介。': { en: 'This account has no profile bio yet.', ja: 'このアカウントの自己紹介は未設定です。' },
  '退出登录': { en: 'Sign Out', ja: 'ログアウト' },
  '用户名': { en: 'Username', ja: 'ユーザー名' },
  '仅支持小写字母、数字、下划线': { en: 'Lowercase letters, numbers and underscores only', ja: '英小文字・数字・アンダースコアのみ' },
  '密码': { en: 'Password', ja: 'パスワード' },
  '至少 6 位': { en: 'At least 6 characters', ja: '6文字以上' },
  '显示名': { en: 'Display Name', ja: '表示名' },
  '用于论坛与新闻显示': { en: 'Displayed in forum and news modules', ja: 'フォーラムとニュースで表示されます' },
  '提交中...': { en: 'Submitting...', ja: '送信中...' },
  '确认登录': { en: 'Confirm Login', ja: 'ログイン確認' },
  '确认注册': { en: 'Confirm Sign Up', ja: '登録確認' },
  '管理员面板': { en: 'Admin Panel', ja: '管理者パネル' },
  '进行社区审核与内容治理': { en: 'Moderate community and govern content', ja: 'コミュニティ審査とコンテンツ管理' },
  '刷新面板': { en: 'Refresh Panel', ja: 'パネル更新' },
  '刷新中...': { en: 'Refreshing...', ja: '更新中...' },
  '尚未登录，请先登录管理员账号。': { en: 'Not signed in. Please log in as an administrator.', ja: '未ログインです。管理者アカウントでログインしてください。' },
  '去登录': { en: 'Go to Login', ja: 'ログインへ' },
  '当前账号不是管理员，无法访问管理功能。': { en: 'Current account is not an administrator.', ja: '現在のアカウントは管理者ではありません。' },
  '活跃用户': { en: 'Active Users', ja: 'アクティブユーザー' },
  '待审核用户': { en: 'Users Pending Review', ja: '審査待ちユーザー' },
  '帖子总数': { en: 'Total Posts', ja: '投稿総数' },
  '待处理帖子': { en: 'Pending Posts', ja: '対応待ち投稿' },
  '数据集管理': { en: 'Dataset Management', ja: 'データセット管理' },
  '更新算法结果文件': { en: 'Update Algorithm Result Files', ja: 'アルゴリズム結果ファイル更新' },
  '重载内存数据': { en: 'Reload In-Memory Data', ja: 'メモリデータ再読込' },
  '重载中...': { en: 'Reloading...', ja: '再読込中...' },
  '目标文件': { en: 'Target File', ja: '対象ファイル' },
  '上传文件': { en: 'Upload File', ja: 'アップロードファイル' },
  '上传并重载': { en: 'Upload and Reload', ja: 'アップロードして再読込' },
  '上传中...': { en: 'Uploading...', ja: 'アップロード中...' },
  '上传后会覆盖目标文件，并自动重载当前后端内存中的推荐数据。': { en: 'Uploaded file will overwrite the target and automatically reload recommendation data in memory.', ja: 'アップロード後、対象ファイルを上書きし、メモリ上の推薦データを自動再読込します。' },
  '已就绪': { en: 'Ready', ja: '準備完了' },
  '缺失': { en: 'Missing', ja: '欠損' },
  '大小': { en: 'Size', ja: 'サイズ' },
  '更新时间': { en: 'Updated At', ja: '更新時刻' },
  '暂无数据集状态': { en: 'No dataset status', ja: 'データセット状態なし' },
  '用户管理': { en: 'User Management', ja: 'ユーザー管理' },
  '最近账号': { en: 'Recent Accounts', ja: '最近のアカウント' },
  '普通用户': { en: 'Regular User', ja: '一般ユーザー' },
  '状态：': { en: 'Status: ', ja: '状態：' },
  '启用中': { en: 'Active', ja: '有効' },
  '已禁用': { en: 'Disabled', ja: '無効' },
  '设为普通用户': { en: 'Set as User', ja: '一般ユーザーに設定' },
  '设为管理员': { en: 'Set as Admin', ja: '管理者に設定' },
  '通过': { en: 'Approve', ja: '承認' },
  '待审核': { en: 'Pending', ja: '審査待ち' },
  '恢复': { en: 'Restore', ja: '復元' },
  '暂停': { en: 'Suspend', ja: '停止' },
  '禁用': { en: 'Disable', ja: '無効化' },
  '启用': { en: 'Enable', ja: '有効化' },
  '暂无用户数据': { en: 'No user data', ja: 'ユーザーデータなし' },
  '帖子管理': { en: 'Post Management', ja: '投稿管理' },
  '最近帖子': { en: 'Recent Posts', ja: '最近の投稿' },
  '浏览': { en: 'Views', ja: '閲覧' },
  '评论': { en: 'Comments', ja: 'コメント' },
  '点赞': { en: 'Likes', ja: 'いいね' },
  '打开详情': { en: 'Open Detail', ja: '詳細を開く' },
  '取消置顶': { en: 'Unpin', ja: '固定解除' },
  '设为置顶': { en: 'Pin', ja: '固定する' },
  '取消精选': { en: 'Unfeature', ja: '注目解除' },
  '设为精选': { en: 'Feature', ja: '注目に設定' },
  '解锁': { en: 'Unlock', ja: 'ロック解除' },
  '锁帖': { en: 'Lock', ja: 'ロック' },
  '发布': { en: 'Publish', ja: '公開' },
  '隐藏': { en: 'Hide', ja: '非表示' },
  '删除': { en: 'Delete', ja: '削除' },
  '暂无帖子数据': { en: 'No post data', ja: '投稿データなし' },
  '用户中心': { en: 'User Center', ja: 'ユーザーセンター' },
  '管理个人资料与密码': { en: 'Manage profile and password', ja: 'プロフィールとパスワード管理' },
  '账号': { en: 'Account', ja: 'アカウント' },
  '角色': { en: 'Role', ja: 'ロール' },
  '审核状态': { en: 'Review Status', ja: '審査状態' },
  '已通过': { en: 'Approved', ja: '承認済み' },
  '已停用': { en: 'Suspended', ja: '停止中' },
  '已删除': { en: 'Deleted', ja: '削除済み' },
  '注册时间': { en: 'Registered At', ja: '登録日時' },
  '加入时间': { en: 'Joined At', ja: '参加日時' },
  '个人简介': { en: 'Bio', ja: '自己紹介' },
  '当前密码（仅改密码时必填）': { en: 'Current Password (required only when changing password)', ja: '現在のパスワード（変更時のみ必須）' },
  '留空则不修改密码': { en: 'Leave blank to keep current password', ja: '空欄で変更しません' },
  '新密码（至少 6 位）': { en: 'New Password (min 6 chars)', ja: '新しいパスワード（6文字以上）' },
  '绑定 Steam64 ID': { en: 'Bind Steam64 ID', ja: 'Steam64 ID連携' },
  '17 位数字，绑定后可直接生成游戏个性推荐': { en: '17-digit number. After binding, you can generate game recommendations directly.', ja: '17桁の数字。連携後はゲーム推薦を直接生成できます。' },
  '不填写表示不绑定；已绑定后在个性推荐页可一键使用。': { en: 'Leave empty to skip binding. Bound account can be used with one click.', ja: '空欄なら未連携。連携後はワンクリックで利用できます。' },
  '绑定 Bangumi 用户': { en: 'Bind Bangumi User', ja: 'Bangumiユーザー連携' },
  '用户名或数字 ID，绑定后可直接生成动画/漫画个性推荐': { en: 'Username or numeric ID. After binding, generate anime/manga recommendations directly.', ja: 'ユーザー名または数値ID。連携後はアニメ/漫画推薦を直接生成できます。' },
  '可随时更新或清空，游客模式仍支持手动输入他人账号。': { en: 'Can be updated/cleared anytime. Guest mode still supports manual input.', ja: 'いつでも更新・解除可能。ゲストモードでも手入力可能です。' },
  '提醒订阅': { en: 'Notification Preferences', ja: '通知設定' },
  '@提及通知': { en: '@ Mention Notifications', ja: '@メンション通知' },
  '回复与新评论提醒': { en: 'Reply and New Comment Alerts', ja: '返信・新規コメント通知' },
  '站内实时提醒': { en: 'Realtime In-Site Alerts', ja: 'サイト内リアルタイム通知' },
  '邮件订阅（预留）': { en: 'Email Subscription (reserved)', ja: 'メール通知（予約）' },
  '推送订阅（预留）': { en: 'Push Subscription (reserved)', ja: 'プッシュ通知（予約）' },
  '保存设置': { en: 'Save Settings', ja: '設定を保存' },
  '保存中...': { en: 'Saving...', ja: '保存中...' },
  '重置': { en: 'Reset', ja: 'リセット' },
  '品味分析': { en: 'Taste Analysis', ja: '嗜好分析' },
  '账号种子锐评': { en: 'Seed Profile Review', ja: 'シード評価' },
  '本地画像分析': { en: 'Local Profile Analysis', ja: 'ローカル分析' },
  'AI 锐评（消耗额度）': { en: 'AI Review (Consumes Quota)', ja: 'AI評価（枠消費）' },
  '数据来源：当前账号已绑定的 Steam64 与 Bangumi 种子条目，不会在后台自动调用。': { en: 'Data source: seed items from Steam64/Bangumi bound to current account. No background auto-calls.', ja: 'データ元：現在アカウントに連携したSteam64/Bangumiのシード項目。バックグラウンド自動呼び出しは行いません。' },
  '数据来源：当前账号已绑定的 Steam64 与 Bangumi 种子条目；保存绑定后会在后台自动预计算个性推荐。': { en: 'Data source: seed items from Steam64/Bangumi bound to current account; after saving binding, personalized recommendations are precomputed in background.', ja: 'データ元：現在アカウントに連携したSteam64/Bangumiのシード項目。保存後はバックグラウンドで個性推薦を事前計算します。' },
  '引擎：': { en: 'Engine: ', ja: 'エンジン：' },
  '种子总数：': { en: 'Total Seeds: ', ja: 'シード総数：' },
  '论坛收藏': { en: 'Forum Favorites', ja: 'フォーラムお気に入り' },
  '我的收藏帖子': { en: 'My Favorite Posts', ja: 'お気に入り投稿' },
  '还没有收藏帖子': { en: 'No favorites yet', ja: 'お気に入り投稿はありません' },
  '收藏加载中...': { en: 'Loading favorites...', ja: 'お気に入り読込中...' },
  '取消收藏': { en: 'Remove Favorite', ja: 'お気に入り解除' },
  '站内邮箱': { en: 'Internal Mail', ja: 'サイト内メール' },
  '私信与互动提醒': { en: 'Private Messages and Activity Alerts', ja: '私信と通知' },
  '私信与举报通知': { en: 'Private Messages and Report Notices', ja: '私信と通報通知' },
  '收件箱': { en: 'Inbox', ja: '受信箱' },
  '发件箱': { en: 'Sent', ja: '送信箱' },
  '收件人用户名': { en: 'Recipient Username', ja: '宛先ユーザー名' },
  '输入用户名，例如 admin': { en: 'Enter username, e.g. admin', ja: 'ユーザー名を入力（例：admin）' },
  '标题': { en: 'Subject', ja: '件名' },
  '私信标题': { en: 'Message subject', ja: 'メッセージ件名' },
  '内容': { en: 'Content', ja: '内容' },
  '请输入私信内容': { en: 'Enter message content', ja: 'メッセージ内容を入力してください' },
  '发送私信': { en: 'Send Message', ja: 'メッセージ送信' },
  '无标题': { en: 'No Subject', ja: '件名なし' },
  '未读': { en: 'Unread', ja: '未読' },
  '已读': { en: 'Read', ja: '既読' },
  '已发送': { en: 'Sent', ja: '送信済み' },
  '来自：': { en: 'From: ', ja: '差出人：' },
  '发给：': { en: 'To: ', ja: '宛先：' },
  '标记已读': { en: 'Mark as Read', ja: '既読にする' },
  '一键已读': { en: 'Mark All Read', ja: 'すべて既読' },
  '处理中...': { en: 'Processing...', ja: '処理中...' },
  '发送中...': { en: 'Sending...', ja: '送信中...' },
  '当前信箱暂无消息': { en: 'No messages in current mailbox', ja: '現在のメールボックスにメッセージはありません' },
  '帖子数': { en: 'Posts', ja: '投稿数' },
  '评论数': { en: 'Comments', ja: 'コメント数' },
  '精选帖': { en: 'Featured Posts', ja: '注目投稿' },
  '全部讨论': { en: 'All Discussions', ja: 'すべての議論' },
  '最新': { en: 'Latest', ja: '最新' },
  '热门': { en: 'Hot', ja: '人気' },
  '最近活跃': { en: 'Recently Active', ja: '最近アクティブ' },
  '搜索帖子标题、正文或标签': { en: 'Search post title, content or tags', ja: '投稿タイトル・本文・タグを検索' },
  '搜索帖子': { en: 'Search Posts', ja: '投稿検索' },
  '发布新帖': { en: 'New Post', ja: '新規投稿' },
  '收起发帖': { en: 'Collapse Composer', ja: '投稿フォームを閉じる' },
  '写下你的观点或实验观察': { en: 'Share your insights or experiment observations', ja: '考察や実験観察を書いて共有しましょう' },
  '例如：如何做推荐算法的统一对照实验？': { en: 'e.g. How to design a unified controlled experiment for recommendation algorithms?', ja: '例：推薦アルゴリズムの統一比較実験をどう設計するか？' },
  '分类': { en: 'Category', ja: 'カテゴリ' },
  '标签': { en: 'Tags', ja: 'タグ' },
  '例如：LightGCN, 消融实验, 论坛': { en: 'e.g. LightGCN, ablation study, forum', ja: '例：LightGCN、アブレーション実験、フォーラム' },
  '关联类型': { en: 'Reference Type', ja: '関連タイプ' },
  '无': { en: 'None', ja: 'なし' },
  '关联标题': { en: 'Reference Title', ja: '関連タイトル' },
  '可填写作品名或实验名': { en: 'Optional work title or experiment name', ja: '作品名や実験名を入力可' },
  '正文': { en: 'Body', ja: '本文' },
  '写下你的想法、问题、方案或实验结论': { en: 'Write your ideas, questions, plans or conclusions', ja: '考え・質問・案・実験結論を書いてください' },
  '发布中...': { en: 'Posting...', ja: '投稿中...' },
  '确认发布': { en: 'Publish', ja: '投稿する' },
  '取消收藏': { en: 'Unfavorite', ja: 'お気に入り解除' },
  '收藏帖子': { en: 'Favorite Post', ja: '投稿をお気に入り' },
  '举报帖子': { en: 'Report Post', ja: '投稿を通報' },
  '当前筛选下还没有帖子': { en: 'No posts under current filters', ja: '現在の条件では投稿がありません' },
  '帖子详情': { en: 'Post Detail', ja: '投稿詳細' },
  '返回论坛列表': { en: 'Back to Forum List', ja: 'フォーラム一覧へ戻る' },
  '评论区': { en: 'Comments', ja: 'コメント欄' },
  '保存修改': { en: 'Save Changes', ja: '変更を保存' },
  '新闻源': { en: 'Sources', ja: 'ニュースソース' },
  '当前列表': { en: 'Current List', ja: '現在の一覧' },
  '已选来源': { en: 'Selected Sources', ja: '選択中ソース' },
  '精选数': { en: 'Featured Count', ja: '注目件数' },
  '刷新当前列表': { en: 'Refresh Current List', ja: '現在の一覧を更新' },
  '重新采集新闻': { en: 'Recrawl News', ja: 'ニュース再収集' },
  '采集中...': { en: 'Collecting...', ja: '収集中...' },
  '异常': { en: 'Abnormal', ja: '異常' },
  '正常': { en: 'Normal', ja: '正常' },
  '条目': { en: 'Items', ja: '件' },
  '清空来源筛选': { en: 'Clear Source Filter', ja: 'ソース絞り込み解除' },
  '搜索新闻标题、摘要或标签': { en: 'Search title, summary or tags', ja: 'タイトル・要約・タグを検索' },
  '搜索新闻': { en: 'Search News', ja: 'ニュース検索' },
  '新闻列表': { en: 'News List', ja: 'ニュース一覧' },
  '搜索结果': { en: 'Search Results', ja: '検索結果' },
  '全部来源': { en: 'All Sources', ja: '全ソース' },
  '列表翻译': { en: 'List Translation', ja: '一覧翻訳' },
  '请选择母语': { en: 'Please choose your language', ja: '母語を選択してください' },
  '关闭列表翻译': { en: 'Disable List Translation', ja: '一覧翻訳を閉じる' },
  '当前来源未返回摘要，可进入详情页查看更多内容。': { en: 'No summary returned. Open detail for more.', ja: '要約がありません。詳細ページをご覧ください。' },
  '当前没有匹配的新闻条目': { en: 'No matching news items', ja: '一致するニュースがありません' },
  '同源新闻': { en: 'Same Source News', ja: '同一ソースニュース' },
  '同源新闻加载中...': { en: 'Loading same-source news...', ja: '同一ソースニュースを読み込み中...' },
  '返回新闻列表': { en: 'Back to News List', ja: 'ニュース一覧へ戻る' },
  '查看原页面': { en: 'Open Original Page', ja: '原ページを見る' },
  '查看译文': { en: 'View Translation', ja: '翻訳を見る' },
  '查看原文': { en: 'View Original', ja: '原文を見る' },
  '原文展示中': { en: 'Showing original text', ja: '原文表示中' },
  '当前来源未返回正文内容。': { en: 'No body content returned by this source.', ja: 'このソースは本文を返していません。' },
  '新闻详情加载中...': { en: 'Loading news detail...', ja: 'ニュース詳細を読み込み中...' },
  '图片预览': { en: 'Image Preview', ja: '画像プレビュー' },
  '关闭': { en: 'Close', ja: '閉じる' },
  '用户主页': { en: 'User Profile', ja: 'ユーザープロフィール' },
  '账号已禁用': { en: 'Account Disabled', ja: 'アカウント無効' },
  '账号已封禁': { en: 'Account Suspended', ja: 'アカウント停止' },
  '账号已删除': { en: 'Account Deleted', ja: 'アカウント削除' },
  '封禁用户': { en: 'Suspend User', ja: 'ユーザー停止' },
  '删除用户': { en: 'Delete User', ja: 'ユーザー削除' },
  '发帖数': { en: 'Post Count', ja: '投稿数' },
  '最近帖子': { en: 'Recent Posts', ja: '最近の投稿' },
  '最近评论': { en: 'Recent Comments', ja: '最近のコメント' },
  '暂无帖子': { en: 'No posts', ja: '投稿なし' },
  '暂无评论': { en: 'No comments', ja: 'コメントなし' },
  '删除帖子': { en: 'Delete Post', ja: '投稿削除' },
  '用于论坛与评论展示': { en: 'Shown in forum and comment modules', ja: 'フォーラムとコメントで表示されます' },
  '介绍你的 ACG 偏好与研究方向': { en: 'Describe your ACG preferences and research interests', ja: 'あなたのACG嗜好と研究関心を書いてください' },
  '尚未登录，请先登录后管理个人资料。': { en: 'Not signed in. Please sign in first to manage your profile.', ja: '未ログインです。先にログインしてプロフィールを管理してください。' },
  '收藏于': { en: 'Favorited at ', ja: 'お気に入り日時：' },
  '站内私信': { en: 'Internal Message', ja: 'サイト内私信' },
  '把推荐结果沉淀成可讨论、可回流的社区反馈': { en: 'Turn recommendation outcomes into discussable, reusable community feedback.', ja: '推薦結果を議論可能で再利用できるコミュニティフィードバックにします。' },
  '支持按分类浏览、关键词检索、发帖评论。': { en: 'Supports category browsing, keyword search, posting and comments.', ja: 'カテゴリ閲覧・キーワード検索・投稿・コメントに対応。' },
  '发帖': { en: 'Post', ja: '投稿' },
  '置顶': { en: 'Pinned', ja: '固定' },
  '精选': { en: 'Featured', ja: '注目' },
  '已取消置顶': { en: 'Unpinned', ja: '固定解除済み' },
  '已设为置顶': { en: 'Pinned', ja: '固定しました' },
  '已取消精选': { en: 'Unfeatured', ja: '注目解除済み' },
  '已设为精选': { en: 'Featured', ja: '注目に設定しました' },
  '已解除锁帖': { en: 'Post unlocked', ja: 'スレッドロック解除済み' },
  '已锁定帖子': { en: 'Post locked', ja: 'スレッドをロックしました' },
  '帖子更多操作': { en: 'More post actions', ja: '投稿のその他操作' },
  '关联：': { en: 'Reference: ', ja: '関連：' },
  '已编辑': { en: 'Edited', ja: '編集済み' },
  '更多操作': { en: 'More actions', ja: 'その他操作' },
  '回复': { en: 'Reply', ja: '返信' },
  '修改': { en: 'Edit', ja: '編集' },
  '还没有评论，来抢沙发吧。': { en: 'No comments yet. Be the first to comment.', ja: 'まだコメントがありません。最初のコメントをどうぞ。' },
  '当前帖子已锁定，无法评论': { en: 'This post is locked. Commenting is disabled.', ja: 'この投稿はロック中のためコメントできません。' },
  '写下你的评论（支持 BBCode）': { en: 'Write your comment (BBCode supported)', ja: 'コメントを入力（BBCode対応）' },
  '支持 BBCode / 图床链接，按 Ctrl + Enter 发表': { en: 'Supports BBCode / image links. Press Ctrl + Enter to submit.', ja: 'BBCode / 画像リンク対応。Ctrl + Enter で投稿。' },
  '帖子详情加载中...': { en: 'Loading post detail...', ja: '投稿詳細を読み込み中...' },
  '内容举报': { en: 'Content Report', ja: 'コンテンツ通報' },
  '举报评论': { en: 'Report Comment', ja: 'コメントを通報' },
  '补充说明（选填）': { en: 'Additional Details (Optional)', ja: '補足説明（任意）' },
  '可补充具体上下文、触发时间或截图说明': { en: 'Add context, timestamp, or screenshot notes if needed', ja: '必要に応じて文脈・時刻・スクリーンショット説明を追加' },
  '提交举报': { en: 'Submit Report', ja: '通報を送信' },
  'ACG 资讯流': { en: 'ACG News Feed', ja: 'ACGニュースフィード' },
  '正在翻译列表为': { en: 'Translating list to ', ja: '一覧を翻訳中：' },
  '列表翻译中': { en: 'List translating', ja: '一覧翻訳中' },
  '已译为': { en: 'Translated to ', ja: '翻訳先：' },
  '正文配图': { en: 'Article Image', ja: '本文画像' },
  '配图': { en: 'Image', ja: '画像' },
  '评论加载中...': { en: 'Loading comments...', ja: 'コメント読み込み中...' },
  '当前新闻还没有评论': { en: 'No comments for this news item yet', ja: 'このニュースにはまだコメントがありません' },
  '写下你的看法（2-1600字）': { en: 'Share your opinion (2-1600 chars)', ja: '意見を書く（2〜1600文字）' },
  '登录后可发表评论': { en: 'Sign in to post a comment', ja: 'ログイン後にコメント可能' },
  '新闻刷新调度': { en: 'News Refresh Scheduler', ja: 'ニュース更新スケジューラ' },
  '自动定时刷新配置': { en: 'Automatic Refresh Settings', ja: '自動定期更新設定' },
  '启用自动刷新': { en: 'Enable Auto Refresh', ja: '自動更新を有効化' },
  '停用': { en: 'Disable', ja: '無効化' },
  '刷新间隔（分钟）': { en: 'Refresh Interval (minutes)', ja: '更新間隔（分）' },
  '每源抓取上限': { en: 'Per-source Fetch Limit', ja: 'ソースごとの取得上限' },
  '保存调度配置': { en: 'Save Scheduler Settings', ja: 'スケジュール設定を保存' },
  '立即手动刷新一次': { en: 'Run One Manual Refresh Now', ja: '今すぐ手動更新を1回実行' },
  '最近执行：': { en: 'Last run: ', ja: '前回実行：' },
  '触发方式：': { en: 'Trigger: ', ja: 'トリガー：' },
  '最近结果：': { en: 'Last result: ', ja: '前回結果：' },
  '新增': { en: 'Inserted', ja: '追加' },
  '更新': { en: 'Updated', ja: '更新' },
  '清理': { en: 'Deleted', ja: '削除' },
  '错误': { en: 'Errors', ja: 'エラー' },
  '恢复账号审核状态': { en: 'Restore account review status', ja: 'アカウント審査状態を復元' },
  '暂停账号': { en: 'Suspend account', ja: 'アカウント停止' },
  '禁用账号': { en: 'Disable account', ja: 'アカウント無効化' },
  '启用账号': { en: 'Enable account', ja: 'アカウント有効化' },
  '锁定帖子': { en: 'Lock post', ja: '投稿をロック' },
  '解除封禁': { en: 'Unsuspend User', ja: '停止解除' },
  '输入 Steam64 ID 后生成游戏个性推荐，或在个人中心绑定账号。': { en: 'Enter Steam64 ID to generate game recommendations, or bind account in Profile.', ja: 'Steam64 ID入力でゲーム推薦を生成、またはマイページで連携してください。' },
  '输入 Bangumi 用户名或 ID 后生成动画个性推荐，或在个人中心绑定账号。': { en: 'Enter Bangumi username/ID to generate anime recommendations, or bind account in Profile.', ja: 'Bangumiユーザー名/ID入力でアニメ推薦を生成、またはマイページで連携してください。' },
  '输入 Bangumi 用户名或 ID 后生成漫画个性推荐，或在个人中心绑定账号。': { en: 'Enter Bangumi username/ID to generate manga recommendations, or bind account in Profile.', ja: 'Bangumiユーザー名/ID入力で漫画推薦を生成、またはマイページで連携してください。' },
  '已生成游戏个性推荐。': { en: 'Game personalized recommendations generated.', ja: 'ゲーム個性推薦を生成しました。' },
  '分布查询耗时：': { en: 'Distribution latency: ', ja: '分布検索時間：' },
  '数据库中该类型总量': { en: 'Total amount in database', ja: 'DB内の総件数' },
  '当前筛选条件命中': { en: 'Matched by current filters', ja: '現在の条件でヒット' },
  '散点图实际渲染数量': { en: 'Rendered points in scatter chart', ja: '散布図の描画点数' },
  '热度下限': { en: 'Popularity Min', ja: '人気度下限' },
  '热度上限': { en: 'Popularity Max', ja: '人気度上限' },
  '热度区间': { en: 'Popularity Range', ja: '人気度範囲' },
  '中文区': { en: 'CN Region', ja: '中国語圏' },
  '英文区': { en: 'EN Region', ja: '英語圏' },
  '日文区': { en: 'JP Region', ja: '日本語圏' },
  '仅管理员可进入管理面板': { en: 'Only administrators can access the admin panel.', ja: '管理者のみ管理パネルに入れます。' },
  '全站搜索失败': { en: 'Site-wide search failed', ja: '全体検索に失敗しました' },
  '提醒加载失败': { en: 'Failed to load alerts', ja: '通知の読み込みに失敗しました' },
  '登录成功': { en: 'Sign in successful', ja: 'ログインしました' },
  '注册成功': { en: 'Sign up successful', ja: '登録しました' },
  '已退出登录': { en: 'Signed out', ja: 'ログアウトしました' },
  '账号操作失败': { en: 'Account action failed', ja: 'アカウント操作に失敗しました' },
  '请输入需求': { en: 'Please enter your request', ja: '要望を入力してください' },
  '请先保存会话': { en: 'Please save session first', ja: '先にセッションを保存してください' },
  '会话不存在或已失效。': { en: 'Session does not exist or has expired.', ja: 'セッションが存在しないか期限切れです。' },
  '会话保存失败': { en: 'Failed to save session', ja: 'セッション保存に失敗しました' },
  '读取会话失败': { en: 'Failed to load session', ja: 'セッション読込に失敗しました' },
  '会话已恢复': { en: 'Session restored', ja: 'セッションを復元しました' },
  '会话已清除': { en: 'Session cleared', ja: 'セッションを消去しました' },
  '请先输入或绑定 Steam64 ID。': { en: 'Please enter or bind a Steam64 ID first.', ja: '先にSteam64 IDを入力または連携してください。' },
  'Steam64 ID 格式不正确（应为 17 位数字）。': { en: 'Invalid Steam64 ID format (must be 17 digits).', ja: 'Steam64 IDの形式が不正です（17桁の数字）。' },
  'Steam64 ID 格式错误，请输入 17 位数字。': { en: 'Steam64 ID format error, please enter 17 digits.', ja: 'Steam64 ID形式エラーです。17桁を入力してください。' },
  'Steam 个性推荐失败': { en: 'Steam personalized recommendation failed', ja: 'Steam個性推薦に失敗しました' },
  'Steam 游戏个性推荐已生成': { en: 'Steam game recommendations generated', ja: 'Steamゲーム推薦を生成しました' },
  'Bangumi 接入失败': { en: 'Bangumi connect failed', ja: 'Bangumi連携に失敗しました' },
  'Bangumi 接口请求失败，请稍后重试。': { en: 'Bangumi request failed, please retry later.', ja: 'Bangumiリクエストに失敗しました。後でもう一度お試しください。' },
  'Bangumi 接口调用失败': { en: 'Bangumi API call failed', ja: 'Bangumi API呼び出しに失敗しました' },
  'Bangumi 用户名或 ID 格式无效。': { en: 'Invalid Bangumi username or ID.', ja: 'Bangumiユーザー名またはIDが無効です。' },
  'Bangumi 账号格式不正确。': { en: 'Bangumi account format is invalid.', ja: 'Bangumiアカウント形式が不正です。' },
  '个性推荐生成失败': { en: 'Failed to generate personalized recommendations', ja: '個性推薦の生成に失敗しました' },
  '定位搜索失败': { en: 'Locate search failed', ja: '位置特定検索に失敗しました' },
  '定位完成': { en: 'Located', ja: '位置特定完了' },
  '定位失败': { en: 'Locate failed', ja: '位置特定失敗' },
  '条目不在当前筛选范围内，可调整筛选后重试': { en: 'Item is outside current filters. Adjust filters and retry.', ja: '項目は現在の絞り込み範囲外です。条件を調整して再試行してください。' },
  '当前筛选条件下没有可随机的条目。': { en: 'No random candidates under current filters.', ja: '現在の条件ではランダム候補がありません。' },
  '已生成随机推荐': { en: 'Random recommendation generated', ja: 'ランダム推薦を生成しました' },
  '随机推荐失败': { en: 'Random recommendation failed', ja: 'ランダム推薦に失敗しました' },
  '分布数据加载失败': { en: 'Failed to load distribution data', ja: '分布データの読み込みに失敗しました' },
  '加载数据地图失败': { en: 'Failed to load data map', ja: 'データマップの読み込みに失敗しました' },
  '搜索失败': { en: 'Search failed', ja: '検索に失敗しました' },
  '快速加载失败': { en: 'Quick load failed', ja: '高速読み込みに失敗しました' },
  '请求失败': { en: 'Request failed', ja: 'リクエストに失敗しました' },
  '调用异常': { en: 'Service call error', ja: 'サービス呼び出しエラー' },
  '请求超时': { en: 'Request timed out', ja: 'リクエストがタイムアウトしました' },
  '确定': { en: 'Confirm', ja: '確認' },
  'TAG 加载中...': { en: 'Loading tags...', ja: 'タグ読み込み中...' },
  '标签加载失败': { en: 'Failed to load tags', ja: 'タグの読み込みに失敗しました' },
  '标签加载失败，已使用默认标签': { en: 'Failed to load tags, fallback to default tags.', ja: 'タグ読み込みに失敗したため、既定タグを使用します。' },
  '未找到匹配条目': { en: 'No matching items found', ja: '一致する項目が見つかりません' },
  '未找到可定位的条目': { en: 'No locatable items found', ja: '位置特定可能な項目が見つかりません' },
  '散点分布已刷新': { en: 'Scatter distribution refreshed', ja: '散布分布を更新しました' },
  '分享链接已复制': { en: 'Share link copied', ja: '共有リンクをコピーしました' },
  '请输入会话 ID（留空则加载最近一次）': { en: 'Please enter session ID (leave blank to load the latest one).', ja: 'セッションIDを入力してください（空欄で最新を読み込み）。' },
  '请输入 17 位 Steam64 ID，或先在个人中心绑定后再直接生成': { en: 'Please enter a 17-digit Steam64 ID, or bind it in Profile first.', ja: '17桁のSteam64 IDを入力するか、先にプロフィールで連携してください。' },
  '请输入 Bangumi 用户名或 ID，或先在个人中心绑定后再直接生成': { en: 'Please enter Bangumi username/ID, or bind it in Profile first.', ja: 'Bangumiユーザー名/IDを入力するか、先にプロフィールで連携してください。' },
  '已根据偏好生成推荐': { en: 'Recommendations generated by preference', ja: '嗜好に基づく推薦を生成しました' },
  '当前筛选条件过严，已自动放宽后生成推荐': { en: 'Filters were too strict. Relaxed automatically and generated recommendations.', ja: '条件が厳しすぎたため、自動で緩和して推薦を生成しました。' },
  '当前筛选条件下可选条目仅 1 个，随机结果无法变化': { en: 'Only one candidate under current filters, random result cannot change.', ja: '現在の条件では候補が1件のみのため、ランダム結果は変化しません。' },
  '加载游戏推荐失败': { en: 'Failed to load game recommendations', ja: 'ゲーム推薦の読み込みに失敗しました' },
  '加载动画推荐失败': { en: 'Failed to load anime recommendations', ja: 'アニメ推薦の読み込みに失敗しました' },
  '加载漫画推荐失败': { en: 'Failed to load manga recommendations', ja: '漫画推薦の読み込みに失敗しました' },
  '加载游戏详情或推荐失败': { en: 'Failed to load game detail or recommendations', ja: 'ゲーム詳細または推薦の読み込みに失敗しました' },
  '加载动画详情或推荐失败': { en: 'Failed to load anime detail or recommendations', ja: 'アニメ詳細または推薦の読み込みに失敗しました' },
  '加载漫画详情或推荐失败': { en: 'Failed to load manga detail or recommendations', ja: '漫画詳細または推薦の読み込みに失敗しました' },
  '发表评论': { en: 'Post Comment', ja: 'コメント投稿' },
  '下划线': { en: 'Underline', ja: '下線' },
  '斜体': { en: 'Italic', ja: '斜体' },
  '粗体': { en: 'Bold', ja: '太字' },
  '删除线': { en: 'Strikethrough', ja: '取り消し線' },
  '引用': { en: 'Quote', ja: '引用' },
  '代码块': { en: 'Code Block', ja: 'コードブロック' },
  '居中': { en: 'Center', ja: '中央揃え' },
  '文本': { en: 'Text', ja: 'テキスト' },
  '插入链接': { en: 'Insert Link', ja: 'リンク挿入' },
  '输入链接地址（http/https）': { en: 'Enter URL (http/https)', ja: 'URLを入力（http/https）' },
  '链接格式无效': { en: 'Invalid URL format', ja: 'URL形式が無効です' },
  '链接文字': { en: 'Link Text', ja: 'リンク文字' },
  '插入图片': { en: 'Insert Image', ja: '画像挿入' },
  '输入图床图片地址（http/https）': { en: 'Enter image URL (http/https)', ja: '画像URLを入力（http/https）' },
  '图片地址无效': { en: 'Invalid image URL', ja: '画像URLが無効です' },
  '帖子列表加载失败': { en: 'Failed to load post list', ja: '投稿一覧の読み込みに失敗しました' },
  '帖子详情加载失败': { en: 'Failed to load post detail', ja: '投稿詳細の読み込みに失敗しました' },
  '帖子已发布': { en: 'Post published', ja: '投稿を公開しました' },
  '帖子已提交，等待管理员审核后展示': { en: 'Post submitted. It will be visible after admin review.', ja: '投稿を送信しました。管理者審査後に表示されます。' },
  '发帖失败，请稍后重试': { en: 'Posting failed, please try again later', ja: '投稿に失敗しました。後でもう一度お試しください。' },
  '发帖失败：标题至少 2 个字': { en: 'Posting failed: title must be at least 2 characters', ja: '投稿失敗：タイトルは2文字以上必要です' },
  '发帖失败：正文至少 2 个字': { en: 'Posting failed: body must be at least 2 characters', ja: '投稿失敗：本文は2文字以上必要です' },
  '发帖失败：分类不存在，请刷新页面后重试': { en: 'Posting failed: category does not exist. Refresh and retry.', ja: '投稿失敗：カテゴリが存在しません。ページ更新後に再試行してください。' },
  '账号受限，暂时无法发帖': { en: 'Account is restricted. Posting is temporarily unavailable.', ja: 'アカウント制限中のため、現在投稿できません。' },
  '评论至少 2 个字': { en: 'Comment must be at least 2 characters', ja: 'コメントは2文字以上必要です' },
  '评论已发布': { en: 'Comment posted', ja: 'コメントを投稿しました' },
  '评论提交失败': { en: 'Failed to submit comment', ja: 'コメント投稿に失敗しました' },
  '评论已更新': { en: 'Comment updated', ja: 'コメントを更新しました' },
  '评论修改失败': { en: 'Failed to edit comment', ja: 'コメント編集に失敗しました' },
  '确认删除这条评论吗？删除后会保留楼层位置用于追溯。': { en: 'Delete this comment? The floor position will be kept for traceability.', ja: 'このコメントを削除しますか？追跡のため階層位置は保持されます。' },
  '删除确认': { en: 'Delete Confirmation', ja: '削除確認' },
  '确认删除': { en: 'Confirm Delete', ja: '削除を確認' },
  '评论已删除': { en: 'Comment deleted', ja: 'コメントを削除しました' },
  '评论删除失败': { en: 'Failed to delete comment', ja: 'コメント削除に失敗しました' },
  '评论投票失败': { en: 'Failed to vote comment', ja: 'コメント投票に失敗しました' },
  '点赞操作失败': { en: 'Like action failed', ja: 'いいね操作に失敗しました' },
  '已加入收藏': { en: 'Added to favorites', ja: 'お気に入りに追加しました' },
  '已取消收藏': { en: 'Removed from favorites', ja: 'お気に入りを解除しました' },
  '收藏操作失败': { en: 'Favorite action failed', ja: 'お気に入り操作に失敗しました' },
  '管理员操作失败': { en: 'Admin action failed', ja: '管理者操作に失敗しました' },
  '选择“其他”时，请补充至少 2 个字的说明': { en: 'When selecting "Other", add at least 2 characters of details.', ja: '「その他」を選択した場合は2文字以上の補足を入力してください。' },
  '举报已提交，管理员已收到站内信': { en: 'Report submitted. Admin has been notified via internal mail.', ja: '通報を送信しました。管理者へサイト内メールで通知済みです。' },
  '举报提交失败': { en: 'Failed to submit report', ja: '通報の送信に失敗しました' },
  '不实信息 / 误导结论': { en: 'Misinformation / Misleading conclusion', ja: '不実情報・誤解を招く結論' },
  '剧透未标注': { en: 'Unmarked spoilers', ja: 'ネタバレ未表示' },
  '刷屏 / 无关内容': { en: 'Spam / Irrelevant content', ja: 'スパム・無関係内容' },
  '广告 / 引流': { en: 'Advertising / Traffic bait', ja: '広告・誘導' },
  '违法或违规内容': { en: 'Illegal or policy-violating content', ja: '違法または規約違反コンテンツ' },
  '辱骂 / 人身攻击': { en: 'Abuse / Personal attack', ja: '侮辱・人格攻撃' },
  '帖子状态已更新': { en: 'Post status updated', ja: '投稿状態を更新しました' },
  '解除锁帖': { en: 'Unlock Thread', ja: 'スレッドロック解除' },
  '禁言中用户': { en: 'Muted Users', ja: 'ミュート中ユーザー' },
  '置顶帖子': { en: 'Pinned Post', ja: '固定投稿' },
  '精选帖子': { en: 'Featured Post', ja: '注目投稿' },
  '待审核帖子': { en: 'Pending Post', ja: '審査待ち投稿' },
  '审核后正常帖子': { en: 'Reviewed Normal Post', ja: '審査済み通常投稿' },
  '被删除帖子': { en: 'Deleted Post', ja: '削除済み投稿' },
  '隐藏帖子': { en: 'Hidden Post', ja: '非表示投稿' },
  '已驳回帖子': { en: 'Rejected Post', ja: '却下済み投稿' },
  '通过发布': { en: 'Approve & Publish', ja: '承認して公開' },
  '管理员账号受保护，不能被禁言或停用': { en: 'Administrator accounts are protected and cannot be muted or suspended.', ja: '管理者アカウントは保護されており、ミュート/停止できません。' },
  '已解除禁言': { en: 'Unmuted', ja: 'ミュート解除済み' },
  '该用户当前未被禁言': { en: 'This user is not muted currently.', ja: 'このユーザーは現在ミュートされていません。' },
  '禁言天数格式无效': { en: 'Invalid mute-day format', ja: 'ミュート日数の形式が無効です' },
  '禁言天数不能小于 0': { en: 'Mute days cannot be less than 0', ja: 'ミュート日数は0未満にできません' },
  '请先输入禁言天数（至少 1 天）': { en: 'Please enter mute days first (at least 1 day).', ja: '先にミュート日数を入力してください（最低1日）。' },
  '请输入正数或负数来增减禁言天数': { en: 'Please enter a positive or negative number to adjust mute days.', ja: 'ミュート日数の増減には正数または負数を入力してください。' },
  '请填写大于 0 的禁言天数': { en: 'Please enter mute days greater than 0', ja: '0より大きいミュート日数を入力してください' },
  '禁言账号 N 天': { en: 'Mute account for N days', ja: 'アカウントをN日ミュート' },
  '增减禁言 N 天': { en: 'Adjust mute days by N', ja: 'ミュート日数をN日増減' },
  '停用账号': { en: 'Suspend Account', ja: 'アカウント停止' },
  '解封账号': { en: 'Unsuspend Account', ja: '停止解除' },
  '禁言': { en: 'Mute', ja: 'ミュート' },
  '增减': { en: 'Adjust', ja: '増減' },
  '用户状态已更新': { en: 'User status updated', ja: 'ユーザー状態を更新しました' },
  '用户更新失败': { en: 'Failed to update user', ja: 'ユーザー更新に失敗しました' },
  '帖子更新失败': { en: 'Failed to update post', ja: '投稿更新に失敗しました' },
  '管理员面板加载失败': { en: 'Failed to load admin panel', ja: '管理パネルの読み込みに失敗しました' },
  '新闻刷新配置加载失败': { en: 'Failed to load news refresh settings', ja: 'ニュース更新設定の読み込みに失敗しました' },
  '新闻刷新配置保存失败': { en: 'Failed to save news refresh settings', ja: 'ニュース更新設定の保存に失敗しました' },
  '新闻自动刷新配置已保存': { en: 'News auto-refresh settings saved', ja: 'ニュース自動更新設定を保存しました' },
  '新闻已完成一次手动刷新': { en: 'A manual news refresh has completed', ja: 'ニュースの手動更新を実行しました' },
  '手动刷新新闻失败': { en: 'Manual news refresh failed', ja: 'ニュース手動更新に失敗しました' },
  '数据集状态加载失败': { en: 'Failed to load dataset status', ja: 'データセット状態の読み込みに失敗しました' },
  '数据集已重载': { en: 'Dataset reloaded', ja: 'データセットを再読込しました' },
  '数据集重载失败': { en: 'Dataset reload failed', ja: 'データセット再読込に失敗しました' },
  '请先选择目标文件': { en: 'Please select a target file first', ja: '先に対象ファイルを選択してください' },
  '请先选择要上传的文件': { en: 'Please select a file to upload first', ja: '先にアップロードするファイルを選択してください' },
  '数据集上传并重载完成': { en: 'Dataset uploaded and reloaded', ja: 'データセットのアップロードと再読込が完了しました' },
  '数据集上传失败': { en: 'Dataset upload failed', ja: 'データセットのアップロードに失敗しました' },
  '个人资料已更新': { en: 'Profile updated', ja: 'プロフィールを更新しました' },
  '更新失败': { en: 'Update failed', ja: '更新に失敗しました' },
  '信箱加载失败': { en: 'Failed to load mailbox', ja: 'メールボックス読み込みに失敗しました' },
  '收藏列表加载失败': { en: 'Failed to load favorites list', ja: 'お気に入り一覧の読み込みに失敗しました' },
  '操作失败': { en: 'Operation failed', ja: '操作に失敗しました' },
  '请先填写收件人用户名': { en: 'Please enter recipient username first', ja: '先に宛先ユーザー名を入力してください' },
  '私信发送成功': { en: 'Message sent successfully', ja: 'メッセージ送信に成功しました' },
  '私信发送失败': { en: 'Failed to send message', ja: 'メッセージ送信に失敗しました' },
  '标记失败': { en: 'Failed to mark as read', ja: '既読設定に失敗しました' },
  '已全部标记为已读': { en: 'All messages marked as read', ja: 'すべて既読にしました' },
  '一键已读失败': { en: 'Failed to mark all as read', ja: '一括既読に失敗しました' },
  'AI 品味锐评已生成': { en: 'AI taste analysis generated', ja: 'AI嗜好分析を生成しました' },
  '本地画像分析已生成': { en: 'Local profile analysis generated', ja: 'ローカル分析を生成しました' },
  '品味分析生成失败': { en: 'Failed to generate taste analysis', ja: '嗜好分析の生成に失敗しました' },
  '用户主页加载失败': { en: 'Failed to load user profile', ja: 'ユーザープロフィールの読み込みに失敗しました' },
  '用户状态已恢复': { en: 'User status restored', ja: 'ユーザー状態を復元しました' },
  '用户状态更新失败': { en: 'Failed to update user status', ja: 'ユーザー状態の更新に失敗しました' },
  '确认封禁该用户吗？封禁后该账号将无法继续正常使用。': { en: 'Suspend this user? The account will no longer be usable normally.', ja: 'このユーザーを停止しますか？停止後は通常利用できません。' },
  '确认解除该用户的封禁状态吗？': { en: 'Unsuspend this user?', ja: 'このユーザーの停止を解除しますか？' },
  '确认删除该用户吗？该用户将被标记为删除状态并强制下线。': { en: 'Delete this user? The account will be marked deleted and forced offline.', ja: 'このユーザーを削除しますか？削除状態となり強制ログアウトされます。' },
  '私信内容不能为空': { en: 'Message content cannot be empty', ja: 'メッセージ内容は空にできません' },
  '删除帖子失败': { en: 'Failed to delete post', ja: '投稿削除に失敗しました' },
  '帖子已删除': { en: 'Post deleted', ja: '投稿を削除しました' },
  '未命名帖子': { en: 'Untitled Post', ja: '無題の投稿' },
  '请在管理员面板中处理自己的账号状态': { en: 'Please manage your own account status in the admin panel.', ja: '自身のアカウント状態は管理パネルで操作してください。' },
  '返回': { en: 'Back', ja: '戻る' },
  '该用户': { en: 'This user', ja: 'このユーザー' },
  '展开新闻源卡片': { en: 'Expand Source Cards', ja: 'ニュースソースカードを展開' },
  '折叠新闻源卡片': { en: 'Collapse Source Cards', ja: 'ニュースソースカードを折りたたむ' },
  '新闻列表加载失败': { en: 'Failed to load news list', ja: 'ニュース一覧の読み込みに失敗しました' },
  '新闻源已刷新': { en: 'News sources refreshed', ja: 'ニュースソースを更新しました' },
  '新闻精选状态已更新': { en: 'News featured status updated', ja: 'ニュース注目状態を更新しました' },
  '新闻精选更新失败': { en: 'Failed to update featured news status', ja: 'ニュース注目状態の更新に失敗しました' },
  '新闻详情加载失败': { en: 'Failed to load news detail', ja: 'ニュース詳細の読み込みに失敗しました' },
  '新闻采集失败，请检查新闻源配置': { en: 'News crawl failed. Please check source configuration.', ja: 'ニュース収集に失敗しました。ソース設定を確認してください。' },
  '清空来源筛选 = 取消来源限制，恢复全部来源': { en: 'Clear source filter = remove source limits and restore all sources.', ja: 'ソース絞り込み解除＝制限を解除して全ソースに戻します。' },
  '评论至少 2 个字符': { en: 'Comment must be at least 2 characters', ja: 'コメントは2文字以上必要です' },
  '翻译服务未配置，请先在后端配置腾讯翻译 API。': { en: 'Translation service is not configured. Please configure Tencent translation on backend first.', ja: '翻訳サービスが未設定です。先にバックエンドでTencent翻訳を設定してください。' },
  '评论发布失败': { en: 'Failed to post comment', ja: 'コメント投稿に失敗しました' },
  '切换中...': { en: 'Switching...', ja: '切替中...' },
  '翻译中...': { en: 'Translating...', ja: '翻訳中...' },
  '已译': { en: 'Translated', ja: '翻訳済み' },
  '其他': { en: 'Other', ja: 'その他' },
  '账号受限，暂时无法评论': { en: 'Account is restricted. Commenting is temporarily unavailable.', ja: 'アカウント制限中のため、現在コメントできません。' },
  '展开': { en: 'Expand', ja: '展開' },
  '收起': { en: 'Collapse', ja: '折りたたむ' },
  '已是管理员': { en: 'Already an admin', ja: 'すでに管理者です' },
  '解除禁言': { en: 'Unmute', ja: 'ミュート解除' },
  '账号已停用': { en: 'Account suspended', ja: 'アカウント停止済み' },
  '账号已解封': { en: 'Account unsuspended', ja: 'アカウント停止解除済み' },
  '帖子已审核发布': { en: 'Post approved and published', ja: '投稿を承認して公開しました' },
  '用户已删除': { en: 'User deleted', ja: 'ユーザー削除済み' },
  '用户已封禁': { en: 'User suspended', ja: 'ユーザー停止中' },
  '英文': { en: 'English', ja: '英語' },
  '日文': { en: 'Japanese', ja: '日本語' },
  '中文': { en: 'Chinese', ja: '中国語' },
  '规则 + OpenAI': { en: 'Rules + OpenAI', ja: 'ルール + OpenAI' },
  '动画推荐': { en: 'Anime Recommendations', ja: 'アニメ推薦' },
  '漫画推荐': { en: 'Manga Recommendations', ja: '漫画推薦' },
  '游戏推荐': { en: 'Game Recommendations', ja: 'ゲーム推薦' },
  '输入动画名搜索': { en: 'Search anime title', ja: 'アニメ名で検索' },
  '输入漫画名搜索': { en: 'Search manga title', ja: '漫画名で検索' },
  '输入游戏名搜索': { en: 'Search game title', ja: 'ゲーム名で検索' },
  '输入条目名称进行定位': { en: 'Enter item title to locate', ja: '項目名を入力して位置特定' },
  '评分标准化（Z-Score）': { en: 'Score Standardized (Z-Score)', ja: '評価標準化（Z-Score）' },
  '热度标准化（log 后 Z-Score）': { en: 'Popularity Standardized (log then Z-Score)', ja: '人気度標準化（log後 Z-Score）' },
  '评分人数/热度（原值）': { en: 'Rating Count / Popularity (Raw)', ja: '評価数/人気度（原値）' },
  '评论语义接近': { en: 'Semantic Similarity', ja: 'コメント意味の近さ' },
  '题材相似': { en: 'Theme Similarity', ja: '題材類似' },
  '标签相似': { en: 'Tag Similarity', ja: 'タグ類似' },
  '质量接近': { en: 'Quality Similarity', ja: '品質類似' },
  '作者重合': { en: 'Creator Overlap', ja: '作者重複' },
  '区域一致': { en: 'Region Consistency', ja: '地域一致' },
  '站点覆盖': { en: 'Site Coverage', ja: 'サイトカバレッジ' },
  '代理已贯通': { en: 'Proxy Connected', ja: 'プロキシ接続済み' },
  '已配置': { en: 'Configured', ja: '設定済み' },
  '未配置': { en: 'Not Configured', ja: '未設定' },
  '未检测': { en: 'Not Checked', ja: '未検出' },
  '未启用': { en: 'Disabled', ja: '未有効' },
  '检测中': { en: 'Checking...', ja: '確認中...' },
  '原文字段': { en: 'Original Fields', ja: '原文フィールド' },
  '翻译失败（原文）': { en: 'Translation Failed (Original)', ja: '翻訳失敗（原文）' },
  '翻译排队中（原文）': { en: 'Translation Queued (Original)', ja: '翻訳待機中（原文）' },
  '翻译 API（部分）': { en: 'Translation API (Partial)', ja: '翻訳API（部分）' }
}

const FRAGMENT_TEXTS = {
  '首页': { en: 'Home', ja: 'ホーム' },
  '相似推荐': { en: 'Similar Recs', ja: '類似推薦' },
  '个性推荐': { en: 'Personalized Recs', ja: 'パーソナライズ推薦' },
  '分布统计': { en: 'Distribution', ja: '分布統計' },
  '论坛': { en: 'Forum', ja: 'フォーラム' },
  '新闻': { en: 'News', ja: 'ニュース' },
  '关于': { en: 'About', ja: '概要' },
  '动画': { en: 'Anime', ja: 'アニメ' },
  '漫画': { en: 'Manga', ja: 'マンガ' },
  '游戏': { en: 'Game', ja: 'ゲーム' },
  '管理员': { en: 'Admin', ja: '管理者' },
  '用户': { en: 'User', ja: 'ユーザー' },
  '登录': { en: 'Login', ja: 'ログイン' },
  '注册': { en: 'Sign Up', ja: '登録' },
  '刷新': { en: 'Refresh', ja: '更新' },
  '已发布': { en: 'Published', ja: '公開済み' },
  '已隐藏': { en: 'Hidden', ja: '非表示' },
  '已删除': { en: 'Deleted', ja: '削除済み' },
  '已绑定': { en: 'Bound', ja: '連携済み' },
  '个性推荐耗时：': { en: 'Personal rec latency: ', ja: '個性推薦レイテンシ：' },
  '已接入': { en: 'Connected', ja: '接続済み' },
  '来源:': { en: 'Source: ', ja: 'ソース：' },
  '动画种子:': { en: 'Anime seeds: ', ja: 'アニメシード：' },
  '漫画种子:': { en: 'Manga seeds: ', ja: '漫画シード：' },
  '当前分区': { en: 'Current region', ja: '現在のリージョン' },
  '暂无推荐结果': { en: 'No recommendations', ja: '推薦結果なし' },
  '风险操作确认': { en: 'Risk Action Confirmation', ja: '危険操作の確認' },
  '确认': { en: 'Confirm', ja: '確認' },
  '取消': { en: 'Cancel', ja: 'キャンセル' }
}

const FRAGMENT_ENTRIES = Object.entries(FRAGMENT_TEXTS).sort((a, b) => b[0].length - a[0].length)
const ATTR_NAMES = ['placeholder', 'title', 'aria-label', 'aria-placeholder']
const SKIP_TAGS = new Set(['SCRIPT', 'STYLE', 'CODE', 'PRE', 'TEXTAREA'])
const DYNAMIC_TEXT_PATTERNS = [
  {
    re: /^共\s*(\d+)\s*条$/,
    map: {
      en: (m) => `Total ${m[1]}`,
      ja: (m) => `合計 ${m[1]} 件`
    }
  },
  {
    re: /^(\d+)\s*条评论$/,
    map: {
      en: (m) => `${m[1]} comments`,
      ja: (m) => `${m[1]} 件のコメント`
    }
  },
  {
    re: /^已选\s*(\d+)\s*个来源$/,
    map: {
      en: (m) => `${m[1]} selected sources`,
      ja: (m) => `${m[1]} 件選択済み`
    }
  },
  {
    re: /^已译·(.+)$/,
    map: {
      en: (m) => `Translated · ${m[1]}`,
      ja: (m) => `翻訳済み・${m[1]}`
    }
  },
  {
    re: /^找到\s*(\d+)\s*个候选，请点击卡片定位$/,
    map: {
      en: (m) => `Found ${m[1]} candidates. Click a card to locate.`,
      ja: (m) => `候補を${m[1]}件見つけました。カードをクリックして位置特定してください。`
    }
  },
  {
    re: /^禁言账号\s*(\d+)\s*天$/,
    map: {
      en: (m) => `Mute account for ${m[1]} days`,
      ja: (m) => `アカウントを${m[1]}日ミュート`
    }
  },
  {
    re: /^已禁言\s*(\d+)\s*天$/,
    map: {
      en: (m) => `Muted for ${m[1]} days`,
      ja: (m) => `${m[1]}日ミュートしました`
    }
  },
  {
    re: /^增加禁言\s*(\d+)\s*天$/,
    map: {
      en: (m) => `Increase mute by ${m[1]} days`,
      ja: (m) => `ミュートを${m[1]}日延長`
    }
  },
  {
    re: /^减少禁言\s*(\d+)\s*天$/,
    map: {
      en: (m) => `Reduce mute by ${m[1]} days`,
      ja: (m) => `ミュートを${m[1]}日短縮`
    }
  },
  {
    re: /^禁言已调整，剩余约\s*(\d+)\s*天$/,
    map: {
      en: (m) => `Mute adjusted. About ${m[1]} days remaining.`,
      ja: (m) => `ミュートを調整しました。残り約${m[1]}日です。`
    }
  }
]

function keepOuterSpaces(original, translatedCore) {
  const text = String(original ?? '')
  const leading = (text.match(/^\s*/) || [''])[0]
  const trailing = (text.match(/\s*$/) || [''])[0]
  return `${leading}${translatedCore}${trailing}`
}

function translateDynamicText(trimmed, lang) {
  for (const rule of DYNAMIC_TEXT_PATTERNS) {
    const m = trimmed.match(rule.re)
    if (!m) continue
    const fn = rule.map?.[lang]
    if (!fn) continue
    const output = fn(m)
    if (output) return output
  }
  return ''
}

export function translateUiText(text, langCode = uiLang.value, options = {}) {
  const lang = normalizeLang(langCode)
  const source = String(text ?? '')
  if (!source || lang === 'zh') return source

  const trimmed = source.trim()
  if (!trimmed) return source

  const exact = EXACT_TEXTS[trimmed]?.[lang]
  if (exact) return keepOuterSpaces(source, exact)

  const dynamic = translateDynamicText(trimmed, lang)
  if (dynamic) return keepOuterSpaces(source, dynamic)

  if (options.allowFragments === false) return source

  let output = source
  for (const [needle, pack] of FRAGMENT_ENTRIES) {
    const replacement = pack?.[lang]
    if (!replacement) continue
    output = output.split(needle).join(replacement)
  }
  return output
}

export function translateDomTree(root, langCode = uiLang.value) {
  if (!root || typeof root.querySelectorAll !== 'function') return
  const lang = normalizeLang(langCode)
  const textKey = '__acgUiOriginalText'
  const attrKey = '__acgUiOriginalAttrs'
  const attrTranslatedKey = '__acgUiLastTranslatedAttrs'

  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
  const textNodes = []
  let current = walker.nextNode()
  while (current) {
    textNodes.push(current)
    current = walker.nextNode()
  }

  for (const node of textNodes) {
    const parent = node.parentElement
    if (!parent) continue
    if (SKIP_TAGS.has(parent.tagName)) continue
    if (parent.closest && parent.closest('[data-no-ui-i18n="1"]')) continue
    const original = node[textKey] === undefined ? node.nodeValue : node[textKey]
    node[textKey] = original
    const translated = translateUiText(original, lang)
    if (translated !== node.nodeValue) {
      node.nodeValue = translated
    }
  }

  const attrSelector = ATTR_NAMES.map((x) => `[${x}]`).join(',')
  const elements = root.querySelectorAll(attrSelector)
  for (const el of elements) {
    if (el.closest && el.closest('[data-no-ui-i18n="1"]')) continue
    if (!el[attrKey]) el[attrKey] = {}
    if (!el[attrTranslatedKey]) el[attrTranslatedKey] = {}
    const originals = el[attrKey]
    const translatedMarks = el[attrTranslatedKey]
    for (const attr of ATTR_NAMES) {
      if (!el.hasAttribute(attr)) continue
      const currentAttr = el.getAttribute(attr) || ''
      if (originals[attr] === undefined) {
        originals[attr] = currentAttr
      } else {
        const prevOriginal = String(originals[attr] || '')
        const prevTranslated = String(translatedMarks[attr] || '')
        const translatedFromOriginal = translateUiText(prevOriginal, lang, { allowFragments: true })
        // If Vue/业务逻辑改写了属性值（而非 i18n 自己改写），更新“原始文案”。
        if (currentAttr !== prevTranslated && currentAttr !== translatedFromOriginal) {
          originals[attr] = currentAttr
        }
      }
      const translatedAttr = translateUiText(originals[attr], lang, { allowFragments: true })
      if ((el.getAttribute(attr) || '') !== translatedAttr) {
        el.setAttribute(attr, translatedAttr)
      }
      translatedMarks[attr] = translatedAttr
    }
  }
}
