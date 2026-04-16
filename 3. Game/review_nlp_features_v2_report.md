# G4.1.1 清洗报告

- 输入行数: 6,101,129
- 输出行数: 5,785,178
- 保留比例: 94.82%
- 情感纠偏条数: 243,646

## 质量分概览
count    6101129
mean     0.870553
std      0.192860
min      0.000000
max      1.000000

## 常见低质量原因 Top 20
- low_character_diversity: 1,664,478
- vote_sentiment_inconsistent: 813,348
- short_text: 372,481
- high_repetition: 233,311
- very_short: 168,274
- too_many_symbols: 81,662
- almost_no_text: 80,097
- ascii_art_or_symbol_spam: 51,483
- too_short: 51,155
- points_farming: 23,983
- pure_emotion_low_info: 4,000
- store_ui_protest: 90
- connection_spam: 41
- empty_review: 3

## 情感标签分布（清洗前）
positive    3010659
neutral     2275658
negative     814812

## 情感标签分布（清洗后）
positive    3020756
neutral     1935161
negative     829261

## 被过滤示例（前 20 条）
app_id	language	region	sentiment_label	voted_up	review_quality_score	quality_flags	review
1174180	japanese	jp	neutral	True	0.0	["almost_no_text", "too_many_symbols", "very_short"]	👍️
1174180	japanese	jp	neutral	True	0.45	["very_short"]	se
1174180	japanese	jp	neutral	True	0.0	["almost_no_text", "too_short"]	1
1174180	japanese	jp	positive	True	0.45	["very_short"]	神ゲー
1174180	japanese	jp	neutral	True	0.0	["almost_no_text", "too_many_symbols", "very_short"]	^^
1174180	japanese	jp	neutral	False	0.45	["very_short"]	KS
1174180	japanese	jp	neutral	True	0.0	["almost_no_text", "too_many_symbols", "too_short"]	👍
1174180	japanese	jp	neutral	True	0.45	["very_short"]	we
1174180	japanese	jp	neutral	True	0.0	["almost_no_text", "too_short"]	神
1174180	japanese	jp	neutral	True	0.0	["almost_no_text", "too_many_symbols", "very_short"]	🐮👍️
1174180	japanese	jp	neutral	True	0.0	["almost_no_text", "too_short"]	k
1174180	japanese	jp	neutral	True	0.0	["almost_no_text", "too_many_symbols", "too_short"]	👍
1174180	japanese	jp	neutral	True	0.45	["very_short"]	rty
1174180	japanese	jp	neutral	True	0.45	["very_short"]	qq
1174180	japanese	jp	neutral	True	0.0	["almost_no_text", "ascii_art_or_symbol_spam", "high_repetition", "low_character_diversity", "too_many_symbols"]	⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠉⣹⣆⠀ ⠀⠀⠀⠀⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡤⣿⡿⠀ ⠀⡴⡟⠃⠂⠀⠀⠀⠀⠀⠀⠀⠀⢀⣔⣿⣿⣿⣯⡙⡄ ⢸⡃⣇⣀⣄⣤⡄⠀⠀⠀⠀⢀⣔⣿⠏⠁⠀⠀⠘⣿⣼ ⠸⡼⣿⣿⡿⠭⣎⡗⣆⡀⠀⣾⣿⠏⠀⠀⠀⠀⠀⣿⡟ ⢸⡜⣿⡟⠉⠀⠀⠉⠧⣵⣤⣿⡇⠀⠀⠀⠀⠀⠀⣿⠃ ⢸⡇⣿⡇⠀⠀⠀⠀⠀⠠⢹⣿⠀⠀⠀⠀⠀⣀⣾⠃⠀ ⠈⠻⣿⡗⡀⠀⠀⠀⠀⠀⢸⠇⠀⠀⠀⠀⣠⡿⠁⠀⠀ ⠀⠀⠙⣟⡷⡄⣀⠀⠀⠀⠀⠀⠀⠀⠀⣼⡟⠁⠀⠀⠀ ⠀⠀⠀⠀⠉⠉⠓⠬⣅⡱⣂⢄⠀⠀⡞⡟⠀⠀⠀⠀⠀ ⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠛⢗⣼⣁⡇⠀⠀⠀⠀⠀ ⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢹⣽⠄⠀⠀⠀ ⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⢿⡆⠀⠀⠀⠀⠀ ⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠃⠀
1174180	japanese	jp	neutral	False	0.0	["almost_no_text", "too_short"]	a
1174180	japanese	jp	neutral	True	0.45	["very_short"]	いいよ
1174180	japanese	jp	neutral	True	0.08	["almost_no_text", "short_text", "too_many_symbols"]	✦✦✦✦✦
1174180	japanese	jp	neutral	True	0.45	["very_short"]	豪丸
1174180	japanese	jp	neutral	True	0.0	["almost_no_text", "too_short"]	a
