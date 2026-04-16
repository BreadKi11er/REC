# CSV Digest: region_recommendations_nlp_v3.csv

- 文件路径: E:\【资料】\毕设\Main\pythonProject\3. Game\region_recommendations_nlp_v3.csv
- 扫描行数: 50000
- 总列数: 20
- 建议保留列: rec_app_id, source_app_id, rec_game_name, source_game_name, region, region_stat_alignment, regional_quality, aspect_sentiment_similarity, avg_sentiment_alignment, final_score, mention_similarity, meta_similarity, meta_similarity_norm, nlp_similarity, nlp_similarity_norm, popularity_score, rank, short_description
- 分层键: source_app_id, region

## 1. 全部表头

source_app_id, source_game_name, region, rank, rec_app_id, rec_game_name, final_score, meta_similarity, meta_similarity_norm, nlp_similarity, nlp_similarity_norm, mention_similarity, aspect_sentiment_similarity, avg_sentiment_alignment, region_stat_alignment, regional_quality, popularity_score, genres, categories, short_description

## 2. 列概览（按重要度排序）

- rec_app_id: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=2128480 | 1288310 | 1084640
- source_app_id: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=2676840 | 620 | 671860
- rec_game_name: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=Staffer Case: A Supernatural Mystery Adventure | Firework | Chicken Police - Paint it RED!
- source_game_name: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=No Case Should Remain Unsolved | Portal 2 | BattleBit Remastered
- region: non_null=1.0, nunique_seen=3, avg_text_len=0.0, examples=cn | jp | en
- region_stat_alignment: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.9934383841853772 | 0.975631488342994 | 0.968921689302459
- regional_quality: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.900610874916527 | 0.8766822625502498 | 0.901769574352014
- aspect_sentiment_similarity: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.8240289092063904 | 0.8184267282485962 | 0.9145936369895936
- avg_sentiment_alignment: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.963900183282162 | 0.7809568589645799 | 0.9693249804637036
- final_score: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.8458740963244804 | 0.8348660496519659 | 0.8306138074735608
- mention_similarity: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.9666478633880616 | 0.840991199016571 | 0.8898624777793884
- meta_similarity: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.2455357313156128 | 0.304886132478714 | 0.2245703041553497
- meta_similarity_norm: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.5547606764798845 | 0.726717482571887 | 0.4940172304006233
- nlp_similarity: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.9090507456942132 | 0.8199585426989829 | 0.9156474420003335
- nlp_similarity_norm: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.9403143672172298 | 0.8313155842214941 | 0.948385015882165
- popularity_score: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=0.8293670702516467 | 0.83366043008907 | 0.8447193175956775
- rank: non_null=1.0, nunique_seen=12, avg_text_len=0.0, examples=1 | 2 | 3
- short_description: non_null=1.0, nunique_seen=12, avg_text_len=221.1, examples=Staffer Case is a new sort of mystery game, asking player... | An accidental fire at a funeral forces the police to re-i... | A wild tale of love, death, chickens, and redemption! Chi...
- genres: non_null=0.0, nunique_seen=0, avg_text_len=0.0, examples=
- categories: non_null=0.0, nunique_seen=0, avg_text_len=0.0, examples=

## 3. 推荐你发给 ChatGPT 的列

rec_app_id, source_app_id, rec_game_name, source_game_name, region, region_stat_alignment, regional_quality, aspect_sentiment_similarity, avg_sentiment_alignment, final_score, mention_similarity, meta_similarity, meta_similarity_norm, nlp_similarity, nlp_similarity_norm, popularity_score, rank, short_description

## 4. 样例行（已截断长文本）

### sample_row_1
```json
{
  "rec_app_id": "418460",
  "source_app_id": "409710",
  "rec_game_name": "Rising Storm 2: Vietnam",
  "source_game_name": "BioShock™ Remastered",
  "region": "jp",
  "region_stat_alignment": "0.9245331866178552",
  "regional_quality": "0.6724900172032205",
  "aspect_sentiment_similarity": "0.7905498147010803",
  "avg_sentiment_alignment": "0.8740628273610689",
  "final_score": "0.6501551894533947",
  "mention_similarity": "0.8088595271110535",
  "meta_similarity": "0.0704905241727829",
  "meta_similarity_norm": "0.0096045814999185",
  "nlp_similarity": "0.8145763021970673",
  "nlp_similarity_norm": "0.8687849290504357",
  "popularity_score": "0.9146412759561852",
  "rank": "12",
  "short_description": "Red Orchestra Series' take on Vietnam: 64-player MP matches; 20+ maps; US Army &amp; Marines, PAVN/NVA, NLF/VC; Australians and ARVN forc..."
}
```

### sample_row_2
```json
{
  "rec_app_id": "1151640",
  "source_app_id": "1268750",
  "rec_game_name": "Horizon Zero Dawn™ Complete Edition",
  "source_game_name": "Starship Troopers: Extermination",
  "region": "jp",
  "region_stat_alignment": "0.8468363065104043",
  "regional_quality": "0.6390828020138373",
  "aspect_sentiment_similarity": "0.8478838205337524",
  "avg_sentiment_alignment": "0.9211431107662928",
  "final_score": "0.6675587791035188",
  "mention_similarity": "0.6422283053398132",
  "meta_similarity": "0.0907530561089515",
  "meta_similarity_norm": "0.39919803280497",
  "nlp_similarity": "0.7802734725026848",
  "nlp_similarity_norm": "0.7241176078964564",
  "popularity_score": "0.958729700397279",
  "rank": "12",
  "short_description": "Experience Aloy’s legendary quest to unravel the mysteries of a future Earth ruled by Machines. Use devastating tactical attacks against ..."
}
```

### sample_row_3
```json
{
  "rec_app_id": "870780",
  "source_app_id": "924980",
  "rec_game_name": "Control Ultimate Edition",
  "source_game_name": "Trials of Mana",
  "region": "jp",
  "region_stat_alignment": "0.9465968627488708",
  "regional_quality": "0.5645658266542686",
  "aspect_sentiment_similarity": "0.918022394180298",
  "avg_sentiment_alignment": "0.964998322556391",
  "final_score": "0.6921607171336326",
  "mention_similarity": "0.915399432182312",
  "meta_similarity": "0.0563966035842895",
  "meta_similarity_norm": "0.002487614388118",
  "nlp_similarity": "0.9263683950563222",
  "nlp_similarity_norm": "0.9761391957797994",
  "popularity_score": "0.9180868502138784",
  "rank": "12",
  "short_description": "Winner of over 80 awards, Control is a visually stunning third-person action-adventure that will keep you on the edge of your seat."
}
```

### sample_row_4
```json
{
  "rec_app_id": "860510",
  "source_app_id": "555950",
  "rec_game_name": "Little Nightmares II",
  "source_game_name": "Danganronpa Another Episode: Ultra Despair Girls",
  "region": "jp",
  "region_stat_alignment": "0.9533121114353312",
  "regional_quality": "0.729172782082603",
  "aspect_sentiment_similarity": "0.5695317387580872",
  "avg_sentiment_alignment": "0.8422190193175246",
  "final_score": "0.7378364531700732",
  "mention_similarity": "0.7192877531051636",
  "meta_similarity": "0.1407286524772644",
  "meta_similarity_norm": "0.4382641362774794",
  "nlp_similarity": "0.6839716006088052",
  "nlp_similarity_norm": "0.8040060466982385",
  "popularity_score": "0.913442386538202",
  "rank": "4",
  "short_description": "Little Nightmares II is the second game in a series that has thrilled and captivated millions of players worldwide since 2017. Now it’s y..."
}
```

### sample_row_5
```json
{
  "rec_app_id": "1504500",
  "source_app_id": "825630",
  "rec_game_name": "OPUS: Echo of Starsong - Full Bloom Edition",
  "source_game_name": "STEINS;GATE 0",
  "region": "jp",
  "region_stat_alignment": "0.9682736110627912",
  "regional_quality": "0.8287504377051172",
  "aspect_sentiment_similarity": "0.6437597274780273",
  "avg_sentiment_alignment": "0.964981019213663",
  "final_score": "0.650222164230078",
  "mention_similarity": "0.7990781664848328",
  "meta_similarity": "0.0678000524640083",
  "meta_similarity_norm": "0.0066448379884298",
  "nlp_similarity": "0.7701313614278767",
  "nlp_similarity_norm": "0.8260918537705997",
  "popularity_score": "0.9057583882122224",
  "rank": "19",
  "short_description": "Echo of Starsong is a visual novel style adventure game. Eda, a girl who can hear mysterious sound waves known as starsong, crosses paths..."
}
```

### sample_row_6
```json
{
  "rec_app_id": "264710",
  "source_app_id": "1284190",
  "rec_game_name": "Subnautica",
  "source_game_name": "The Planet Crafter",
  "region": "cn",
  "region_stat_alignment": "0.9378898860702124",
  "regional_quality": "0.9158291019486312",
  "aspect_sentiment_similarity": "0.7818698883056641",
  "avg_sentiment_alignment": "0.9655567477435578",
  "final_score": "0.7810388729943211",
  "mention_similarity": "0.8579411506652832",
  "meta_similarity": "0.1405650228261947",
  "meta_similarity_norm": "0.2024638387192477",
  "nlp_similarity": "0.8490357651370906",
  "nlp_similarity_norm": "0.996326039590975",
  "popularity_score": "0.9997421962510408",
  "rank": "12",
  "short_description": "Descend into the depths of an alien underwater world filled with wonder and peril. Craft equipment, pilot submarines and out-smart wildli..."
}
```

### sample_row_7
```json
{
  "rec_app_id": "510420",
  "source_app_id": "553640",
  "rec_game_name": "The Hex",
  "source_game_name": "ICEY",
  "region": "en",
  "region_stat_alignment": "0.8958668517150515",
  "regional_quality": "0.8568088400324377",
  "aspect_sentiment_similarity": "0.7145270705223083",
  "avg_sentiment_alignment": "0.719387347795287",
  "final_score": "0.6631852882763072",
  "mention_similarity": "0.8676638007164001",
  "meta_similarity": "0.0963814780116081",
  "meta_similarity_norm": "0.4850476094618232",
  "nlp_similarity": "0.7767538180545408",
  "nlp_similarity_norm": "0.6177652857513696",
  "popularity_score": "0.853206670285769",
  "rank": "20",
  "short_description": "In a creaky old tavern, in a forgotten corner of the video-game universe, a storm is raging. An anonymous caller suggests that there is a..."
}
```

### sample_row_8
```json
{
  "rec_app_id": "108600",
  "source_app_id": "365590",
  "rec_game_name": "Project Zomboid",
  "source_game_name": "Tom Clancy’s The Division™",
  "region": "jp",
  "region_stat_alignment": "0.8074464943314128",
  "regional_quality": "0.7784110084976211",
  "aspect_sentiment_similarity": "0.8985539674758911",
  "avg_sentiment_alignment": "0.954209407135332",
  "final_score": "0.6542292413855285",
  "mention_similarity": "0.8705069422721863",
  "meta_similarity": "0.1138166040182113",
  "meta_similarity_norm": "0.0478584310743059",
  "nlp_similarity": "0.8984662453262974",
  "nlp_similarity_norm": "0.8780257220696074",
  "popularity_score": "0.9884952256541176",
  "rank": "6",
  "short_description": "Project Zomboid is the ultimate in zombie survival. Alone or in MP: you loot, build, craft, fight, farm and fish in a struggle to survive..."
}
```

### sample_row_9
```json
{
  "rec_app_id": "590380",
  "source_app_id": "1637320",
  "rec_game_name": "Into the Breach",
  "source_game_name": "Dome Keeper",
  "region": "jp",
  "region_stat_alignment": "0.9416551827265928",
  "regional_quality": "0.863189786654177",
  "aspect_sentiment_similarity": "0.8201034069061279",
  "avg_sentiment_alignment": "0.9350434789413118",
  "final_score": "0.6917460782324917",
  "mention_similarity": "0.8228499293327332",
  "meta_similarity": "0.0678865611553192",
  "meta_similarity_norm": "0.0406145508659921",
  "nlp_similarity": "0.8441900302838069",
  "nlp_similarity_norm": "0.9031560821634412",
  "popularity_score": "0.9154771929831036",
  "rank": "12",
  "short_description": "Control powerful mechs from the future to defeat an alien threat. Each attempt to save the world presents a new randomly generated challe..."
}
```

### sample_row_10
```json
{
  "rec_app_id": "1671210",
  "source_app_id": "1718570",
  "rec_game_name": "DELTARUNE",
  "source_game_name": "ASTLIBRA Revision",
  "region": "cn",
  "region_stat_alignment": "0.8590427315917177",
  "regional_quality": "0.981196551606254",
  "aspect_sentiment_similarity": "0.803366482257843",
  "avg_sentiment_alignment": "0.932048190866148",
  "final_score": "0.7116462966600948",
  "mention_similarity": "0.9404181838035583",
  "meta_similarity": "0.0941765233874321",
  "meta_similarity_norm": "0.1481863985724009",
  "nlp_similarity": "0.8839235045977902",
  "nlp_similarity_norm": "0.8977917150598579",
  "popularity_score": "0.9367502356262304",
  "rank": "19",
  "short_description": "Dive into the parallel story to UNDERTALE! Fight or spare your way through action-packed battles as you explore a mysterious world alongs..."
}
```

### sample_row_11
```json
{
  "rec_app_id": "1718570",
  "source_app_id": "1671210",
  "rec_game_name": "ASTLIBRA Revision",
  "source_game_name": "DELTARUNE",
  "region": "cn",
  "region_stat_alignment": "0.8590427315917177",
  "regional_quality": "0.7846235788992688",
  "aspect_sentiment_similarity": "0.803366482257843",
  "avg_sentiment_alignment": "0.932048190866148",
  "final_score": "0.7314567869431429",
  "mention_similarity": "0.9404181838035583",
  "meta_similarity": "0.0941765233874321",
  "meta_similarity_norm": "0.2524775781655934",
  "nlp_similarity": "0.8839235045977902",
  "nlp_similarity_norm": "0.9157233092764402",
  "popularity_score": "0.9716081307223938",
  "rank": "5",
  "short_description": "Confront time and fate in the 2D action RPG, Astlibra Revision. Explore meticulously crafted worlds, fight brutal boss battles, and upgra..."
}
```

### sample_row_12
```json
{
  "rec_app_id": "558100",
  "source_app_id": "1473480",
  "rec_game_name": "Art of War: Red Tides",
  "source_game_name": "A.V.A Global",
  "region": "cn",
  "region_stat_alignment": "0.7227990580215888",
  "regional_quality": "0.6511782028298538",
  "aspect_sentiment_similarity": "0.7071168422698975",
  "avg_sentiment_alignment": "0.7888541382864456",
  "final_score": "0.6465738693021609",
  "mention_similarity": "0.861823320388794",
  "meta_similarity": "0.1047050654888153",
  "meta_similarity_norm": "0.1059067034020957",
  "nlp_similarity": "0.7853468927207656",
  "nlp_similarity_norm": "0.8933126311303171",
  "popularity_score": "0.8977105693180003",
  "rank": "5",
  "short_description": "Art of War: Red Tides is a fair multiplayer strategy game that allows different teams on the same platform (e.g. smartphones, PC, etc.) t..."
}
```

## 5. 分层样例

### group: {"source_app_id": "10", "region": "cn"}
```json
{
  "rec_app_id": "2306590",
  "source_app_id": "10",
  "rec_game_name": "Apewar",
  "source_game_name": "Counter-Strike",
  "region": "cn",
  "region_stat_alignment": "0.7398306107279182",
  "regional_quality": "0.7578295126549263",
  "aspect_sentiment_similarity": "0.5723104476928711",
  "avg_sentiment_alignment": "0.9678155580373196",
  "final_score": "0.6494569549775058",
  "mention_similarity": "0.9661934971809388",
  "meta_similarity": "0.1038140058517456",
  "meta_similarity_norm": "0.1706423542184548",
  "nlp_similarity": "0.808964689556988",
  "nlp_similarity_norm": "0.8488102549188217",
  "popularity_score": "0.7758970191500729",
  "rank": "18",
  "short_description": "Apewar is an online tactical and action FPS/TPS monkey war game adapted from real life. Build your monkey team and fight against your ene..."
}
```
```json
{
  "rec_app_id": "4920",
  "source_app_id": "10",
  "rec_game_name": "Natural Selection 2",
  "source_game_name": "Counter-Strike",
  "region": "cn",
  "region_stat_alignment": "0.8300057789371622",
  "regional_quality": "0.7855155990875549",
  "aspect_sentiment_similarity": "0.7720058560371399",
  "avg_sentiment_alignment": "0.7602045612489493",
  "final_score": "0.6524311025125772",
  "mention_similarity": "0.9547722935676576",
  "meta_similarity": "0.0777060240507125",
  "meta_similarity_norm": "0.0274254800231458",
  "nlp_similarity": "0.8427521720917088",
  "nlp_similarity_norm": "0.8901298106612106",
  "popularity_score": "0.8193507393388095",
  "rank": "17",
  "short_description": "A fast paced multiplayer shooter that pits aliens against humans in a strategic and action-packed struggle for survival!"
}
```

### group: {"source_app_id": "10", "region": "en"}
```json
{
  "rec_app_id": "1436990",
  "source_app_id": "10",
  "rec_game_name": "Feign",
  "source_game_name": "Counter-Strike",
  "region": "en",
  "region_stat_alignment": "0.827279414586653",
  "regional_quality": "0.8144475837933655",
  "aspect_sentiment_similarity": "0.8440434336662292",
  "avg_sentiment_alignment": "0.9419592905442856",
  "final_score": "0.6845253725223888",
  "mention_similarity": "0.951326310634613",
  "meta_similarity": "0.1095212623476982",
  "meta_similarity_norm": "0.2019498463796782",
  "nlp_similarity": "0.906539755829194",
  "nlp_similarity_norm": "0.8844557672896087",
  "popularity_score": "0.5491678579519617",
  "rank": "18",
  "short_description": "Welcome to Feign, an intriguing role-based game that blends mystery, strategy, and deception. Step into a quirky, small town where Innoce..."
}
```
```json
{
  "rec_app_id": "4920",
  "source_app_id": "10",
  "rec_game_name": "Natural Selection 2",
  "source_game_name": "Counter-Strike",
  "region": "en",
  "region_stat_alignment": "0.9008364439545062",
  "regional_quality": "0.6539600271021222",
  "aspect_sentiment_similarity": "0.974151849746704",
  "avg_sentiment_alignment": "0.9918903673926652",
  "final_score": "0.6889300277717609",
  "mention_similarity": "0.9125726819038392",
  "meta_similarity": "0.0777060240507125",
  "meta_similarity_norm": "0.0274254800231458",
  "nlp_similarity": "0.9530678861387504",
  "nlp_similarity_norm": "0.9662939246943136",
  "popularity_score": "0.8193507393388095",
  "rank": "17",
  "short_description": "A fast paced multiplayer shooter that pits aliens against humans in a strategic and action-packed struggle for survival!"
}
```

### group: {"source_app_id": "10", "region": "jp"}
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
  "mention_similarity": "0.9411607384681702",
  "meta_similarity": "0.0812389776110649",
  "meta_similarity_norm": "0.046805705176008",
  "nlp_similarity": "0.7351355470613964",
  "nlp_similarity_norm": "0.7848593038287583",
  "popularity_score": "0.9421815524639696",
  "rank": "18",
  "short_description": "Paladins is the ultimate fantasy team-based shooter experience, with over 50 customizable Champions fighting in 5v5 action across a diver..."
}
```
```json
{
  "rec_app_id": "2306590",
  "source_app_id": "10",
  "rec_game_name": "Apewar",
  "source_game_name": "Counter-Strike",
  "region": "jp",
  "region_stat_alignment": "0.8321253986539937",
  "regional_quality": "0.8677183435482653",
  "aspect_sentiment_similarity": "0.5955876708030701",
  "avg_sentiment_alignment": "0.8947481690864705",
  "final_score": "0.6214727934770494",
  "mention_similarity": "0.7005895972251892",
  "meta_similarity": "0.1038140058517456",
  "meta_similarity_norm": "0.1706423542184548",
  "nlp_similarity": "0.6974205410285979",
  "nlp_similarity_norm": "0.7301695220330058",
  "popularity_score": "0.7758970191500729",
  "rank": "17",
  "short_description": "Apewar is an online tactical and action FPS/TPS monkey war game adapted from real life. Build your monkey team and fight against your ene..."
}
```

### group: {"source_app_id": "1000360", "region": "cn"}
```json
{
  "rec_app_id": "585710",
  "source_app_id": "1000360",
  "rec_game_name": "Blazing Beaks",
  "source_game_name": "Hellish Quart",
  "region": "cn",
  "region_stat_alignment": "0.888450493847358",
  "regional_quality": "0.673857561890897",
  "aspect_sentiment_similarity": "0.5220624804496765",
  "avg_sentiment_alignment": "0.9372810462468332",
  "final_score": "0.713413767439732",
  "mention_similarity": "0.7941673994064331",
  "meta_similarity": "0.1843909174203872",
  "meta_similarity_norm": "0.5494740215058836",
  "nlp_similarity": "0.7139481611918104",
  "nlp_similarity_norm": "0.7334064517403593",
  "popularity_score": "0.8045666234075786",
  "rank": "18",
  "short_description": "Roguelite - where too much greediness can be fatal. A colorful world with armed birds blazing their way through piles of mutants, monster..."
}
```
```json
{
  "rec_app_id": "1546400",
  "source_app_id": "1000360",
  "rec_game_name": "GigaBash",
  "source_game_name": "Hellish Quart",
  "region": "cn",
  "region_stat_alignment": "0.9650063350979752",
  "regional_quality": "0.892607876527593",
  "aspect_sentiment_similarity": "0.8748669028282166",
  "avg_sentiment_alignment": "0.8237548134607692",
  "final_score": "0.715008482820514",
  "mention_similarity": "0.892344057559967",
  "meta_similarity": "0.1172036677598953",
  "meta_similarity_norm": "0.0356843104614605",
  "nlp_similarity": "0.8716353468474273",
  "nlp_similarity_norm": "0.9566993401830513",
  "popularity_score": "0.7615732920733238",
  "rank": "17",
  "short_description": "GigaBash is the ultimate Kaiju Fighting Game for 1-4 players, where you battle as film-inspired Kaijus and giant Heroes in fully destruct..."
}
```

### group: {"source_app_id": "1000360", "region": "en"}
```json
{
  "rec_app_id": "577940",
  "source_app_id": "1000360",
  "rec_game_name": "Killer Instinct",
  "source_game_name": "Hellish Quart",
  "region": "en",
  "region_stat_alignment": "0.8095410471887949",
  "regional_quality": "0.7863277074464992",
  "aspect_sentiment_similarity": "0.8583006858825684",
  "avg_sentiment_alignment": "0.9733197372344866",
  "final_score": "0.7049870851600601",
  "mention_similarity": "0.9595024585723876",
  "meta_similarity": "0.1377459317445755",
  "meta_similarity_norm": "0.1927736976624577",
  "nlp_similarity": "0.9217852052288796",
  "nlp_similarity_norm": "0.9301233983801972",
  "popularity_score": "0.7403631595913482",
  "rank": "18",
  "short_description": "The legendary fighting franchise is back with over-the-top action, a wild cast of combatants, rocking reactive music, and C-C-C-COMBO BRE..."
}
```
```json
{
  "rec_app_id": "263620",
  "source_app_id": "1000360",
  "rec_game_name": "Mitsurugi Kamui Hikae",
  "source_game_name": "Hellish Quart",
  "region": "en",
  "region_stat_alignment": "0.9098548725850414",
  "regional_quality": "0.7126477830146017",
  "aspect_sentiment_similarity": "0.8719977736473083",
  "avg_sentiment_alignment": "0.8893231402335859",
  "final_score": "0.7063473870094571",
  "mention_similarity": "0.9198464751243592",
  "meta_similarity": "0.1422878801822662",
  "meta_similarity_norm": "0.2275065731287385",
  "nlp_similarity": "0.8946023275553842",
  "nlp_similarity_norm": "0.8750399990648695",
  "popularity_score": "0.872926111040141",
  "rank": "17",
  "short_description": "Take on the role of a warrior maiden forced to hunt down her best friend, who has stolen a sacred demon blade. Immerse yourself in the ta..."
}
```

### group: {"source_app_id": "1000360", "region": "jp"}
```json
{
  "rec_app_id": "452570",
  "source_app_id": "1000360",
  "rec_game_name": "Battle Chef Brigade Deluxe",
  "source_game_name": "Hellish Quart",
  "region": "jp",
  "region_stat_alignment": "0.9643835311706548",
  "regional_quality": "0.948642258063107",
  "aspect_sentiment_similarity": "0.7702398896217346",
  "avg_sentiment_alignment": "0.8193201881578948",
  "final_score": "0.6927307676782617",
  "mention_similarity": "0.7560064792633057",
  "meta_similarity": "0.1335373073816299",
  "meta_similarity_norm": "0.16058979511757",
  "nlp_similarity": "0.7743625851855951",
  "nlp_similarity_norm": "0.8238313763224533",
  "popularity_score": "0.809469582449972",
  "rank": "18",
  "short_description": "Battle Chef Brigade pairs combo-based hunting and puzzle-based cooking in a hand drawn, fantasy adventure. Cook your way into the Brigade..."
}
```
```json
{
  "rec_app_id": "626690",
  "source_app_id": "1000360",
  "rec_game_name": "Sword Art Online: Fatal Bullet",
  "source_game_name": "Hellish Quart",
  "region": "jp",
  "region_stat_alignment": "0.8975908149550579",
  "regional_quality": "0.5459388791172123",
  "aspect_sentiment_similarity": "0.8440574407577515",
  "avg_sentiment_alignment": "0.9367721598150784",
  "final_score": "0.6961670409649476",
  "mention_similarity": "0.925475299358368",
  "meta_similarity": "0.1142718121409416",
  "meta_similarity_norm": "0.0132640259744774",
  "nlp_similarity": "0.8951675280094635",
  "nlp_similarity_norm": "1.0",
  "popularity_score": "0.9402394362510222",
  "rank": "17",
  "short_description": "Experience an original story where you are the protagonist in the world of Gun Gale Online. Create your own avatar and explore devastated..."
}
```

### group: {"source_app_id": "1007040", "region": "cn"}
```json
{
  "rec_app_id": "257420",
  "source_app_id": "1007040",
  "rec_game_name": "Serious Sam 4",
  "source_game_name": "EARTH DEFENSE FORCE 5",
  "region": "cn",
  "region_stat_alignment": "0.9565913629380128",
  "regional_quality": "0.7323092882066645",
  "aspect_sentiment_similarity": "0.7353932857513428",
  "avg_sentiment_alignment": "0.9755856061573548",
  "final_score": "0.6749546804628564",
  "mention_similarity": "0.8269633650779724",
  "meta_similarity": "0.1558278053998947",
  "meta_similarity_norm": "0.0775584387167609",
  "nlp_similarity": "0.820059781563197",
  "nlp_similarity_norm": "0.8635959227063124",
  "popularity_score": "0.9043929295112548",
  "rank": "18",
  "short_description": "Serious Sam 4 reignites the classic FPS series in a high-powered prequel loaded with an explosive arsenal, intergalactic carnage, and per..."
}
```
```json
{
  "rec_app_id": "1062110",
  "source_app_id": "1007040",
  "rec_game_name": "UNSIGHTED",
  "source_game_name": "EARTH DEFENSE FORCE 5",
  "region": "cn",
  "region_stat_alignment": "0.8928155450142202",
  "regional_quality": "0.8622903395583149",
  "aspect_sentiment_similarity": "0.8992190361022949",
  "avg_sentiment_alignment": "0.8248359658795767",
  "final_score": "0.6768823533554306",
  "mention_similarity": "0.8603723645210266",
  "meta_similarity": "0.130013570189476",
  "meta_similarity_norm": "0.0098695935029236",
  "nlp_similarity": "0.868803753425244",
  "nlp_similarity_norm": "0.9209901586061152",
  "popularity_score": "0.7569839584930731",
  "rank": "17",
  "short_description": "EXPLORE YOUR WAY. Awoken to a world ruined by war, Alma must traverse the vast city of Arcadia before the life force of her friends and h..."
}
```

### group: {"source_app_id": "1007040", "region": "en"}
```json
{
  "rec_app_id": "274190",
  "source_app_id": "1007040",
  "rec_game_name": "Broforce",
  "source_game_name": "EARTH DEFENSE FORCE 5",
  "region": "en",
  "region_stat_alignment": "0.9239993162914348",
  "regional_quality": "0.9317303113573971",
  "aspect_sentiment_similarity": "0.9442373514175416",
  "avg_sentiment_alignment": "0.8980444157187176",
  "final_score": "0.6643027604847782",
  "mention_similarity": "0.8549060821533203",
  "meta_similarity": "0.1696901172399521",
  "meta_similarity_norm": "0.1139075256759158",
  "nlp_similarity": "0.8992662565720884",
  "nlp_similarity_norm": "0.7965215324699584",
  "popularity_score": "0.9133221903316966",
  "rank": "18",
  "short_description": "Broforce is an action-packed side-scrolling run ‘n’ gun ode to freedom, putting you in control of an under-funded, overpowered paramilita..."
}
```
```json
{
  "rec_app_id": "1260320",
  "source_app_id": "1007040",
  "rec_game_name": "Party Animals",
  "source_game_name": "EARTH DEFENSE FORCE 5",
  "region": "en",
  "region_stat_alignment": "0.9427869062641006",
  "regional_quality": "0.4649964021940366",
  "aspect_sentiment_similarity": "0.9294393658638",
  "avg_sentiment_alignment": "0.9985226297358278",
  "final_score": "0.6654166180538796",
  "mention_similarity": "0.8850590586662292",
  "meta_similarity": "0.1701490134000778",
  "meta_similarity_norm": "0.1151108211018225",
  "nlp_similarity": "0.9255038957591774",
  "nlp_similarity_norm": "0.8716666630606629",
  "popularity_score": "0.937188977451614",
  "rank": "17",
  "short_description": "Fight your friends as puppies, kittens and other fuzzy creatures in PARTY ANIMALS! Paw it out with your friends remotely, or huddle toget..."
}
```
