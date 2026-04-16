# CSV Digest: region_recommendations_nlp_v5_filtered.csv   

- 文件路径: E:\【资料】\毕设\Main\pythonProject\3. Game\region_recommendations_nlp_v5_filtered.csv   
- 扫描行数: 50000
- 总列数: 35
- 建议保留列: rec_app_id, source_app_id, rec_game_name, source_game_name, region, region_stat_alignment, regional_quality, aspect_sentiment_similarity, avg_sentiment_alignment, final_score, guardrail_score, mention_similarity, meta_similarity, meta_similarity_norm, nlp_similarity, nlp_similarity_norm, popularity_score, rank
- 分层键: source_app_id, region

## 1. 全部表头

source_app_id, source_game_name, region, rank, rec_app_id, rec_game_name, final_score, meta_similarity, meta_similarity_norm, nlp_similarity, nlp_similarity_norm, mention_similarity, aspect_sentiment_similarity, avg_sentiment_alignment, region_stat_alignment, regional_quality, popularity_score, genres, categories, short_description, genre_jaccard, category_jaccard, struct_overlap, nlp_meta_gap, guardrail_penalty, guardrail_bonus, guardrail_score, suspicious_cross_topic, guardrail_reasons, rank_old, rank_delta, hard_filter_flag, hard_filter_reason, hard_filter_rescue_reason, rank_old_v4_guardrail

## 2. 列概览（按重要度排序）

- rec_app_id: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=80 | 20 | 60
- source_app_id: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=10 | 1000010 | 1042490
- rec_game_name: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=Counter-Strike: Condition Zero | Team Fortress Classic | Ricochet
- source_game_name: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=Counter-Strike | Crown Trick | Call of the Sea
- region: non_null=1.0, nunique_seen=3, avg_text_len=0.0, examples=cn | en | jp
- region_stat_alignment: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.7903129461883893 | 0.9715957453807612 | 0.8746057187330053
- regional_quality: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.851089841014724 | 0.842815811146378 | 0.6549313485171525
- aspect_sentiment_similarity: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.9090020060539246 | 0.5756855607032776 | 0.2973614037036896
- avg_sentiment_alignment: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.9240678463307528 | 0.9648832165423328 | 0.9391641201864775
- final_score: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.9393577442951352 | 0.8419359866692779 | 0.7212432306426813
- guardrail_score: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.999358 | 0.906936 | 0.771243
- mention_similarity: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.9285768270492554 | 0.8422878980636597 | 0.7038353085517883
- meta_similarity: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.255003273487091 | 0.2289426326751709 | 0.2338637560606002
- meta_similarity_norm: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=1.0 | 0.8570428175929621 | 0.8840379302049506
- nlp_similarity: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.9198451025074226 | 0.7601660268152415 | 0.5883115089394867
- nlp_similarity_norm: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.9844086795406172 | 0.7891331522154881 | 0.578967972739583
- popularity_score: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.9007580226692318 | 0.756321617845513 | 0.7468655776329518
- rank: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=1 | 2 | 3
- rank_delta: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0 | 1 | -1
- rank_old: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=1 | 2 | 3

## 3. 推荐你发给 ChatGPT 的列

rec_app_id, source_app_id, rec_game_name, source_game_name, region, region_stat_alignment, regional_quality, aspect_sentiment_similarity, avg_sentiment_alignment, final_score, guardrail_score, mention_similarity, meta_similarity, meta_similarity_norm, nlp_similarity, nlp_similarity_norm, popularity_score, rank

## 4. 样例行（已截断长文本）

### sample_row_1
```json
{
  "rec_app_id": "960690",
  "source_app_id": "1135230",
  "rec_game_name": "One Step From Eden",
  "source_game_name": "Ember Knights",
  "region": "jp",
  "region_stat_alignment": "0.8049827081701759",
  "regional_quality": "0.8792855206833853",
  "aspect_sentiment_similarity": "0.7749062776565552",
  "avg_sentiment_alignment": "0.953457353373016",
  "final_score": "0.6830362310642151",
  "guardrail_score": "0.713036",
  "mention_similarity": "0.7950105667114258",
  "meta_similarity": "0.128899484872818",
  "meta_similarity_norm": "0.2405085788891861",
  "nlp_similarity": "0.8186582084217957",
  "nlp_similarity_norm": "0.823198309715995",
  "popularity_score": "0.9307529461104578",
  "rank": "12"
}
```

### sample_row_2
```json
{
  "rec_app_id": "400180",
  "source_app_id": "1163600",
  "rec_game_name": "Okhlos: Omega",
  "source_game_name": "Omega Labyrinth Life",
  "region": "jp",
  "region_stat_alignment": "0.8768359180775177",
  "regional_quality": "0.5582562644766265",
  "aspect_sentiment_similarity": "0.1633059978485107",
  "avg_sentiment_alignment": "0.7318809287433798",
  "final_score": "0.584242677311258",
  "guardrail_score": "0.604243",
  "mention_similarity": "0.8180234432220459",
  "meta_similarity": "0.1004154160618782",
  "meta_similarity_norm": "0.3089847884858225",
  "nlp_similarity": "0.5389079621768986",
  "nlp_similarity_norm": "0.6223855538407725",
  "popularity_score": "0.6108003637342858",
  "rank": "12"
}
```

### sample_row_3
```json
{
  "rec_app_id": "263060",
  "source_app_id": "1227690",
  "rec_game_name": "Blockstorm",
  "source_game_name": "Severed Steel",
  "region": "cn",
  "region_stat_alignment": "0.9199614191244708",
  "regional_quality": "0.8165225790035919",
  "aspect_sentiment_similarity": "0.9357491731643676",
  "avg_sentiment_alignment": "0.7122349332874012",
  "final_score": "0.7848505048046978",
  "guardrail_score": "0.834851",
  "mention_similarity": "0.8581387996673584",
  "meta_similarity": "0.1215277984738349",
  "meta_similarity_norm": "0.4639067512492241",
  "nlp_similarity": "0.8600021757901707",
  "nlp_similarity_norm": "0.9030327898938716",
  "popularity_score": "0.7898549944364341",
  "rank": "10"
}
```

### sample_row_4
```json
{
  "rec_app_id": "1190970",
  "source_app_id": "1273400",
  "rec_game_name": "House Flipper 2",
  "source_game_name": "Construction Simulator",
  "region": "cn",
  "region_stat_alignment": "0.9660191274119556",
  "regional_quality": "0.7737875762315479",
  "aspect_sentiment_similarity": "0.3989051282405853",
  "avg_sentiment_alignment": "0.8742539577503974",
  "final_score": "0.6709704584447342",
  "guardrail_score": "0.70097",
  "mention_similarity": "0.9085873961448668",
  "meta_similarity": "0.1230204328894615",
  "meta_similarity_norm": "0.2004004576475936",
  "nlp_similarity": "0.6978478013042604",
  "nlp_similarity_norm": "0.7780612250967182",
  "popularity_score": "0.8739085926659198",
  "rank": "3"
}
```

### sample_row_5
```json
{
  "rec_app_id": "1307710",
  "source_app_id": "1233800",
  "rec_game_name": "GRID Legends",
  "source_game_name": "Kandagawa Jet Girls",
  "region": "cn",
  "region_stat_alignment": "0.9635808575730608",
  "regional_quality": "0.6442708575964793",
  "aspect_sentiment_similarity": "0.8089926242828369",
  "avg_sentiment_alignment": "0.9762050739652696",
  "final_score": "0.7029437087604726",
  "guardrail_score": "0.622944",
  "mention_similarity": "0.9410646557807922",
  "meta_similarity": "0.0904796794056892",
  "meta_similarity_norm": "0.0646859868030357",
  "nlp_similarity": "0.8952639268185056",
  "nlp_similarity_norm": "0.9549198057698836",
  "popularity_score": "0.8018019123099178",
  "rank": "17"
}
```

### sample_row_6
```json
{
  "rec_app_id": "35700",
  "source_app_id": "1049410",
  "rec_game_name": "Trine Enchanted Edition",
  "source_game_name": "Superliminal",
  "region": "cn",
  "region_stat_alignment": "0.9522082124416508",
  "regional_quality": "0.940511181168842",
  "aspect_sentiment_similarity": "0.9250526428222656",
  "avg_sentiment_alignment": "0.9467548011908976",
  "final_score": "0.7180347990902096",
  "guardrail_score": "0.643035",
  "mention_similarity": "0.8106915354728699",
  "meta_similarity": "0.0865238457918167",
  "meta_similarity_norm": "0.0430011954398565",
  "nlp_similarity": "0.8836486315562337",
  "nlp_similarity_norm": "0.9432786444407126",
  "popularity_score": "0.9042684374730076",
  "rank": "19"
}
```

### sample_row_7
```json
{
  "rec_app_id": "1808680",
  "source_app_id": "1144770",
  "rec_game_name": "Snufkin: Melody of Moominvalley",
  "source_game_name": "SLUDGE LIFE",
  "region": "cn",
  "region_stat_alignment": "0.8473933264951418",
  "regional_quality": "0.9159543931102916",
  "aspect_sentiment_similarity": "0.8360157012939453",
  "avg_sentiment_alignment": "0.8476882132920271",
  "final_score": "0.7147500188621654",
  "guardrail_score": "0.63475",
  "mention_similarity": "0.8832325339317322",
  "meta_similarity": "0.0766534283757209",
  "meta_similarity_norm": "0.0672462721777391",
  "nlp_similarity": "0.8572369367486765",
  "nlp_similarity_norm": "0.9801211591182448",
  "popularity_score": "0.7769194749142929",
  "rank": "20"
}
```

### sample_row_8
```json
{
  "rec_app_id": "463150",
  "source_app_id": "1062160",
  "rec_game_name": "BARRIER X",
  "source_game_name": "Poly Bridge 2",
  "region": "en",
  "region_stat_alignment": "0.9786294734582386",
  "regional_quality": "0.755400227085134",
  "aspect_sentiment_similarity": "0.93683522939682",
  "avg_sentiment_alignment": "0.9045683019746148",
  "final_score": "0.696565927644843",
  "guardrail_score": "0.586566",
  "mention_similarity": "0.9406245946884156",
  "meta_similarity": "0.0641154050827026",
  "meta_similarity_norm": "0.0245521802340638",
  "nlp_similarity": "0.9318975900290172",
  "nlp_similarity_norm": "0.9411147685912816",
  "popularity_score": "0.7585228332739156",
  "rank": "13"
}
```

### sample_row_9
```json
{
  "rec_app_id": "2058190",
  "source_app_id": "12140",
  "rec_game_name": "Lost Judgment",
  "source_game_name": "Max Payne",
  "region": "cn",
  "region_stat_alignment": "0.9701335943462236",
  "regional_quality": "0.8707221532278958",
  "aspect_sentiment_similarity": "0.9197829961776732",
  "avg_sentiment_alignment": "0.9399549756069274",
  "final_score": "0.7072791975544321",
  "guardrail_score": "0.602279",
  "mention_similarity": "0.8556667566299438",
  "meta_similarity": "0.0497009605169296",
  "meta_similarity_norm": "0.0209429932961498",
  "nlp_similarity": "0.8981708962444325",
  "nlp_similarity_norm": "0.9349073457052112",
  "popularity_score": "0.9263331105624442",
  "rank": "10"
}
```

### sample_row_10
```json
{
  "rec_app_id": "584400",
  "source_app_id": "1044620",
  "rec_game_name": "Sonic Mania",
  "source_game_name": "Aokana - Four Rhythms Across the Blue",
  "region": "en",
  "region_stat_alignment": "0.9579616258885898",
  "regional_quality": "0.798353806375175",
  "aspect_sentiment_similarity": "0.9146577715873718",
  "avg_sentiment_alignment": "0.8115927756939234",
  "final_score": "0.8063877255550733",
  "guardrail_score": "0.866388",
  "mention_similarity": "0.88204026222229",
  "meta_similarity": "0.1408166140317917",
  "meta_similarity_norm": "0.6725704671562898",
  "nlp_similarity": "0.8809977686626494",
  "nlp_similarity_norm": "0.8245329025359389",
  "popularity_score": "0.7725976363717051",
  "rank": "6"
}
```

### sample_row_11
```json
{
  "rec_app_id": "502280",
  "source_app_id": "1103210",
  "rec_game_name": "BERSERK and the Band of the Hawk",
  "source_game_name": "We Become What We Behold [Fan-Made Port]",
  "region": "en",
  "region_stat_alignment": "0.9022003669306632",
  "regional_quality": "0.8346882359626594",
  "aspect_sentiment_similarity": "0.7483779788017273",
  "avg_sentiment_alignment": "0.953821247223232",
  "final_score": "0.7064667471890599",
  "guardrail_score": "0.676467",
  "mention_similarity": "0.8937371969223022",
  "meta_similarity": "0.1133767515420913",
  "meta_similarity_norm": "0.2764943734879914",
  "nlp_similarity": "0.8476103197342584",
  "nlp_similarity_norm": "0.8367191659993136",
  "popularity_score": "0.7912101048209681",
  "rank": "5"
}
```

### sample_row_12
```json
{
  "rec_app_id": "204360",
  "source_app_id": "1160330",
  "rec_game_name": "Castle Crashers®",
  "source_game_name": "Fight of Animals",
  "region": "en",
  "region_stat_alignment": "0.9559441091984106",
  "regional_quality": "0.8685485927357403",
  "aspect_sentiment_similarity": "0.8179214000701904",
  "avg_sentiment_alignment": "0.942344810444663",
  "final_score": "0.7176378862746821",
  "guardrail_score": "0.782638",
  "mention_similarity": "0.7103866338729858",
  "meta_similarity": "0.1556684523820877",
  "meta_similarity_norm": "0.3394934751740955",
  "nlp_similarity": "0.7997921756662032",
  "nlp_similarity_norm": "0.7873438358669105",
  "popularity_score": "0.9226491066618828",
  "rank": "5"
}
```

## 5. 分层样例

### group: {"source_app_id": "10", "region": "cn"}
```json
{
  "rec_app_id": "323850",
  "source_app_id": "10",
  "rec_game_name": "Move or Die",
  "source_game_name": "Counter-Strike",
  "region": "cn",
  "region_stat_alignment": "0.7800034782272186",
  "regional_quality": "0.7666588019450772",
  "aspect_sentiment_similarity": "0.9141793847084044",
  "avg_sentiment_alignment": "0.9530966237000412",
  "final_score": "0.6738969954373293",
  "guardrail_score": "0.583897",
  "mention_similarity": "0.8427971601486206",
  "meta_similarity": "0.0783412232995033",
  "meta_similarity_norm": "0.0309099029707449",
  "nlp_similarity": "0.8934099426828184",
  "nlp_similarity_norm": "0.952080462757694",
  "popularity_score": "0.8999995304293804",
  "rank": "18"
}
```
```json
{
  "rec_app_id": "581320",
  "source_app_id": "10",
  "rec_game_name": "Insurgency: Sandstorm",
  "source_game_name": "Counter-Strike",
  "region": "cn",
  "region_stat_alignment": "0.7839457064662727",
  "regional_quality": "0.5289320096226656",
  "aspect_sentiment_similarity": "0.916347861289978",
  "avg_sentiment_alignment": "0.9233546643633976",
  "final_score": "0.6870143487859804",
  "guardrail_score": "0.597014",
  "mention_similarity": "0.9534605741500854",
  "meta_similarity": "0.0841439813375473",
  "meta_similarity_norm": "0.0627412744744388",
  "nlp_similarity": "0.9325943070487048",
  "nlp_similarity_norm": "1.0",
  "popularity_score": "0.9476060558407112",
  "rank": "17"
}
```

### group: {"source_app_id": "10", "region": "en"}
```json
{
  "rec_app_id": "274190",
  "source_app_id": "10",
  "rec_game_name": "Broforce",
  "source_game_name": "Counter-Strike",
  "region": "en",
  "region_stat_alignment": "0.9221892192412026",
  "regional_quality": "0.9317303113573971",
  "aspect_sentiment_similarity": "0.9567338824272156",
  "avg_sentiment_alignment": "0.989973870967742",
  "final_score": "0.7005921921646479",
  "guardrail_score": "0.585592",
  "mention_similarity": "0.8845075368881226",
  "meta_similarity": "0.0751841887831687",
  "meta_similarity_norm": "0.0135918039080957",
  "nlp_similarity": "0.9344913419196836",
  "nlp_similarity_norm": "0.9336197093385504",
  "popularity_score": "0.9133221903316966",
  "rank": "18"
}
```
```json
{
  "rec_app_id": "209080",
  "source_app_id": "10",
  "rec_game_name": "Guns of Icarus Online",
  "source_game_name": "Counter-Strike",
  "region": "en",
  "region_stat_alignment": "0.8364089130687002",
  "regional_quality": "0.6449937563008734",
  "aspect_sentiment_similarity": "0.938257336616516",
  "avg_sentiment_alignment": "0.9967159198974056",
  "final_score": "0.679361579424459",
  "guardrail_score": "0.639362",
  "mention_similarity": "0.8782007694244385",
  "meta_similarity": "0.0968710780143737",
  "meta_similarity_norm": "0.1325565140256044",
  "nlp_similarity": "0.925926426395863",
  "nlp_similarity_norm": "0.9185549109008522",
  "popularity_score": "0.7679909039059594",
  "rank": "17"
}
```

### group: {"source_app_id": "10", "region": "jp"}
```json
{
  "rec_app_id": "21090",
  "source_app_id": "10",
  "rec_game_name": "F.E.A.R.",
  "source_game_name": "Counter-Strike",
  "region": "jp",
  "region_stat_alignment": "0.8687150830364847",
  "regional_quality": "0.9138674378157828",
  "aspect_sentiment_similarity": "0.6894880533218384",
  "avg_sentiment_alignment": "0.7172974606081698",
  "final_score": "0.6287889357458097",
  "guardrail_score": "0.528789",
  "mention_similarity": "0.8035527467727661",
  "meta_similarity": "0.0786945447325706",
  "meta_similarity_norm": "0.0328480685331288",
  "nlp_similarity": "0.7406758121594758",
  "nlp_similarity_norm": "0.7928931323011996",
  "popularity_score": "0.857422477628947",
  "rank": "18"
}
```
```json
{
  "rec_app_id": "444090",
  "source_app_id": "10",
  "rec_game_name": "Paladins®",
  "source_game_name": "Counter-Strike",
  "region": "jp",
  "region_stat_alignment": "0.8746881067611589",
  "regional_quality": "0.7126947237934409",
  "aspect_sentiment_similarity": "0.4292542338371277",
  "avg_sentiment_alignment": "0.934847790696386",
  "final_score": "0.6170348122359859",
  "guardrail_score": "0.542035",
  "mention_similarity": "0.9411607384681702",
  "meta_similarity": "0.0812389776110649",
  "meta_similarity_norm": "0.046805705176008",
  "nlp_similarity": "0.7351355470613964",
  "nlp_similarity_norm": "0.7848593038287583",
  "popularity_score": "0.9421815524639696",
  "rank": "17"
}
```

### group: {"source_app_id": "1000010", "region": "cn"}
```json
{
  "rec_app_id": "2088570",
  "source_app_id": "1000010",
  "rec_game_name": "Tiny Rogues",
  "source_game_name": "Crown Trick",
  "region": "cn",
  "region_stat_alignment": "0.7622354161103329",
  "regional_quality": "0.882328961313794",
  "aspect_sentiment_similarity": "0.8079128265380859",
  "avg_sentiment_alignment": "0.9871634459746244",
  "final_score": "0.6905663950877077",
  "guardrail_score": "0.640566",
  "mention_similarity": "0.9646281599998474",
  "meta_similarity": "0.096316248178482",
  "meta_similarity_norm": "0.0903651265889948",
  "nlp_similarity": "0.9064490838100984",
  "nlp_similarity_norm": "0.9455102832893592",
  "popularity_score": "0.867669853882097",
  "rank": "18"
}
```
```json
{
  "rec_app_id": "546430",
  "source_app_id": "1000010",
  "rec_game_name": "Pathway",
  "source_game_name": "Crown Trick",
  "region": "cn",
  "region_stat_alignment": "0.7742561623777001",
  "regional_quality": "0.7647940343634769",
  "aspect_sentiment_similarity": "0.8355334401130676",
  "avg_sentiment_alignment": "0.9635949737913612",
  "final_score": "0.6917184113252569",
  "guardrail_score": "0.661718",
  "mention_similarity": "0.911310076713562",
  "meta_similarity": "0.1114965602755546",
  "meta_similarity_norm": "0.1683921024162483",
  "nlp_similarity": "0.8914564014889241",
  "nlp_similarity_norm": "0.9280383544935686",
  "popularity_score": "0.7863373555506212",
  "rank": "17"
}
```

### group: {"source_app_id": "1000010", "region": "en"}
```json
{
  "rec_app_id": "722730",
  "source_app_id": "1000010",
  "rec_game_name": "Cogmind",
  "source_game_name": "Crown Trick",
  "region": "en",
  "region_stat_alignment": "0.9473347191106612",
  "regional_quality": "0.95097277096637",
  "aspect_sentiment_similarity": "0.9288791418075562",
  "avg_sentiment_alignment": "0.957331356645836",
  "final_score": "0.7245928507900521",
  "guardrail_score": "0.649593",
  "mention_similarity": "0.954401195049286",
  "meta_similarity": "0.0878009349107742",
  "meta_similarity_norm": "0.0465963201077987",
  "nlp_similarity": "0.944778406071904",
  "nlp_similarity_norm": "0.971430749930498",
  "popularity_score": "0.7300465544287424",
  "rank": "18"
}
```
```json
{
  "rec_app_id": "451020",
  "source_app_id": "1000010",
  "rec_game_name": "Battle Chasers: Nightwar",
  "source_game_name": "Crown Trick",
  "region": "en",
  "region_stat_alignment": "0.8343093688169538",
  "regional_quality": "0.6571066295158002",
  "aspect_sentiment_similarity": "0.9223940968513488",
  "avg_sentiment_alignment": "0.9978760471088284",
  "final_score": "0.7199866337318674",
  "guardrail_score": "0.689987",
  "mention_similarity": "0.9502574801445008",
  "meta_similarity": "0.1097098588943481",
  "meta_similarity_norm": "0.1592084371140833",
  "nlp_similarity": "0.9486358402201056",
  "nlp_similarity_norm": "0.9805879789435128",
  "popularity_score": "0.9043929295112548",
  "rank": "17"
}
```

### group: {"source_app_id": "1000010", "region": "jp"}
```json
{
  "rec_app_id": "1488200",
  "source_app_id": "1000010",
  "rec_game_name": "Symphony of War: The Nephilim Saga",
  "source_game_name": "Crown Trick",
  "region": "jp",
  "region_stat_alignment": "0.9767252772786152",
  "regional_quality": "0.8999707685521315",
  "aspect_sentiment_similarity": "0.8350748419761658",
  "avg_sentiment_alignment": "0.9023001184414065",
  "final_score": "0.6777454345221953",
  "guardrail_score": "0.602745",
  "mention_similarity": "0.8214582204818726",
  "meta_similarity": "0.0934014618396759",
  "meta_similarity_norm": "0.0753830918491758",
  "nlp_similarity": "0.8430732486714967",
  "nlp_similarity_norm": "0.8333349253506681",
  "popularity_score": "0.9022683439444844",
  "rank": "18"
}
```
```json
{
  "rec_app_id": "1534980",
  "source_app_id": "1000010",
  "rec_game_name": "Terminus: Zombie Survivors",
  "source_game_name": "Crown Trick",
  "region": "jp",
  "region_stat_alignment": "0.935477119135229",
  "regional_quality": "0.881863925944583",
  "aspect_sentiment_similarity": "0.85575932264328",
  "avg_sentiment_alignment": "0.9878846007462686",
  "final_score": "0.7091521507618868",
  "guardrail_score": "0.634152",
  "mention_similarity": "0.9102092385292052",
  "meta_similarity": "0.0918036997318267",
  "meta_similarity_norm": "0.0671705765484603",
  "nlp_similarity": "0.903964344618248",
  "nlp_similarity_norm": "0.927308219736585",
  "popularity_score": "0.9033953055850136",
  "rank": "17"
}
```

### group: {"source_app_id": "1000030", "region": "cn"}
```json
{
  "rec_app_id": "1862520",
  "source_app_id": "1000030",
  "rec_game_name": "Just Go",
  "source_game_name": "Cook, Serve, Delicious! 3?!",
  "region": "cn",
  "region_stat_alignment": "0.7788580971324118",
  "regional_quality": "0.9243111397920348",
  "aspect_sentiment_similarity": "0.3819063305854797",
  "avg_sentiment_alignment": "0.9650430452797704",
  "final_score": "0.6253337172275253",
  "guardrail_score": "0.515334",
  "mention_similarity": "0.9010407328605652",
  "meta_similarity": "0.0914342701435089",
  "meta_similarity_norm": "0.005423266902384",
  "nlp_similarity": "0.706187434434372",
  "nlp_similarity_norm": "0.8397128277623136",
  "popularity_score": "0.7991944835422822",
  "rank": "18"
}
```
```json
{
  "rec_app_id": "35700",
  "source_app_id": "1000030",
  "rec_game_name": "Trine Enchanted Edition",
  "source_game_name": "Cook, Serve, Delicious! 3?!",
  "region": "cn",
  "region_stat_alignment": "0.8715642976180964",
  "regional_quality": "0.940511181168842",
  "aspect_sentiment_similarity": "0.3114329576492309",
  "avg_sentiment_alignment": "0.9175559202918168",
  "final_score": "0.6055764138832382",
  "guardrail_score": "0.525576",
  "mention_similarity": "0.8870717883110046",
  "meta_similarity": "0.0913136228919029",
  "meta_similarity_norm": "0.005212973966389",
  "nlp_similarity": "0.6629130824424576",
  "nlp_similarity_norm": "0.7466221440621243",
  "popularity_score": "0.9042684374730076",
  "rank": "17"
}
```

### group: {"source_app_id": "1000030", "region": "en"}
```json
{
  "rec_app_id": "2418520",
  "source_app_id": "1000030",
  "rec_game_name": "Farm Together 2",
  "source_game_name": "Cook, Serve, Delicious! 3?!",
  "region": "en",
  "region_stat_alignment": "0.9480473450213052",
  "regional_quality": "0.941933851759432",
  "aspect_sentiment_similarity": "0.9758358001708984",
  "avg_sentiment_alignment": "0.8511514864182306",
  "final_score": "0.6860318956325554",
  "guardrail_score": "0.581032",
  "mention_similarity": "0.90497088432312",
  "meta_similarity": "0.0908948481082916",
  "meta_similarity_norm": "0.0044830329391878",
  "nlp_similarity": "0.9225529710812536",
  "nlp_similarity_norm": "0.9013791407084296",
  "popularity_score": "0.8321823458593927",
  "rank": "18"
}
```
```json
{
  "rec_app_id": "268990",
  "source_app_id": "1000030",
  "rec_game_name": "The Dishwasher: Vampire Smile",
  "source_game_name": "Cook, Serve, Delicious! 3?!",
  "region": "en",
  "region_stat_alignment": "0.9529163970127976",
  "regional_quality": "0.942587665078021",
  "aspect_sentiment_similarity": "0.981972634792328",
  "avg_sentiment_alignment": "0.948549849313116",
  "final_score": "0.6889993203329163",
  "guardrail_score": "0.583999",
  "mention_similarity": "0.8566869497299194",
  "meta_similarity": "0.0962623879313469",
  "meta_similarity_norm": "0.0138388673526106",
  "nlp_similarity": "0.9251738036715222",
  "nlp_similarity_norm": "0.907931578230482",
  "popularity_score": "0.7509607155625393",
  "rank": "17"
}
```
