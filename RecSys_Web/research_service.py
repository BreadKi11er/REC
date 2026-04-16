from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ResearchService:
    def __init__(self, base_dir: str):
        self.base_dir = Path(base_dir)
        self.project_root = self.base_dir.parent
        self.metrics_path = self.base_dir / "research_metrics.json"

    def _read_json(self, path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _fmt_num(self, value: Any, digits: int = 4) -> str:
        try:
            return f"{float(value):.{digits}f}"
        except Exception:
            return "--"

    def _fmt_pct(self, value: Any, digits: int = 2) -> str:
        try:
            return f"{float(value):.{digits}f}%"
        except Exception:
            return "--"

    def get_summary(self) -> dict[str, Any]:
        metrics = self._read_json(self.metrics_path)
        model = metrics.get("model_benchmarks", {})
        model_highlights = metrics.get("model_highlights", {})
        hybrid = metrics.get("hybrid_ablation", {})
        hybrid_methods = hybrid.get("methods", {})
        hybrid_highlights = hybrid.get("highlights", {})
        sample = metrics.get("sample", {})

        return {
            "success": True,
            "note": (
                "关于页中的模型对比来自当前仓库内实际运行得到的 research_metrics.json。"
                "模型对比使用活跃用户采样子集；由于手工评测表中的 human_score 目前为空，混合算法部分改用 v4/v5 候选文件上的结构一致率与跨题材风险做代理评价。"
            ),
            "sampling_note": metrics.get("sampling_note", ""),
            "current_algorithms": [
                {
                    "title": "游戏推荐链路",
                    "detail": "离线侧包含 SVD、LightGCN、FeatureGCN；在线排序采用 meta + NLP + region，再叠加 guardrail 与 hard filter。",
                },
                {
                    "title": "动画推荐链路",
                    "detail": "动画端采用多轮 rerank 与过滤策略，并通过结构化信息与标签体系提升跨地区推荐稳定性。",
                },
                {
                    "title": "漫画推荐链路",
                    "detail": "漫画端以结构清洗、taxonomy 约束和过滤机制提升结果纯度与可解释性。",
                },
            ],
            "evidence_cards": [
                {
                    "title": "采样用户数",
                    "metric": str(sample.get("sample_users", "--")),
                    "desc": "用于 SVD / LightGCN / FeatureGCN 对比实验的活跃用户采样规模。",
                },
                {
                    "title": "采样交互数",
                    "metric": str(sample.get("sample_interactions", "--")),
                    "desc": "模型对比实验的评分交互总量。",
                },
                {
                    "title": "手工评测样本",
                    "metric": str(hybrid.get("manual_rows", "--")),
                    "desc": f"评测表中已导出的候选行数；当前已填写人工分数 {hybrid.get('human_labels_available', 0)} 条。",
                },
                {
                    "title": "实验设备",
                    "metric": metrics.get("device", "--"),
                    "desc": "本次算法对比所使用的运行设备。",
                },
            ],
            "comparison_method": [
                {
                    "title": "Baseline 对照",
                    "detail": "固定同一份 user-item 切分，对比 SVD、LightGCN 与 FeatureGCN 的 RMSE / MAE。",
                },
                {
                    "title": "混合算法消融",
                    "detail": "在同一份 v4/v5 候选集上，对比 meta-only、nlp-only、hybrid_v3、guardrail_v4 与 current_filtered_v5 的结构一致率、类型重合度与跨题材风险。",
                },
                {
                    "title": "论文呈现方式",
                    "detail": "先写单模型能力，再写混合排序收益，最后补用户论坛与新闻模块对系统完整性的提升。",
                },
            ],
            "feasibility": [
                {"model": "SVD", "status": "ready", "detail": "已纳入当前实验脚本，可直接作为传统协同过滤基线。"},
                {"model": "LightGCN", "status": "ready", "detail": "已完成采样实验，可与 SVD 在统一口径下对照。"},
                {"model": "FeatureGCN", "status": "ready", "detail": "已完成采样实验，可量化跨地域特征注入后的收益。"},
                {"model": "KGAT", "status": "partial", "detail": "当前仓库仍缺知识图谱构建与 KGAT 训练脚本，可作为后续扩展项。"},
            ],
            "addable_features": [
                {"title": "评论词云与情绪看板", "detail": "对接中期报告中提到的评论分析与用户构成分析。"},
                {"title": "MySQL 管理后台", "detail": "论坛、用户审核与新闻源状态统一使用 MySQL 持久化，更适合做完整系统演示。"},
                {"title": "论坛热词回流", "detail": "把论坛高频标签回流到别名匹配与推荐解释，提高像 CLANNAD 这类案例的命中感。"},
                {"title": "KGAT 扩展实验", "detail": "后续补齐 creator / studio / genre 图谱后，可继续扩展到知识图谱推荐对照。"},
            ],
            "model_benchmark_cards": [
                {
                    "title": "SVD",
                    "rmse": self._fmt_num(model.get("SVD", {}).get("rmse")),
                    "mae": self._fmt_num(model.get("SVD", {}).get("mae")),
                    "detail": "传统协同过滤基线。",
                },
                {
                    "title": "LightGCN",
                    "rmse": self._fmt_num(model.get("LightGCN", {}).get("rmse")),
                    "mae": self._fmt_num(model.get("LightGCN", {}).get("mae")),
                    "detail": f"相对 SVD 的 RMSE 改善 {self._fmt_pct(model_highlights.get('lightgcn_vs_svd_rmse_gain_pct'))}。",
                },
                {
                    "title": "FeatureGCN",
                    "rmse": self._fmt_num(model.get("FeatureGCN", {}).get("rmse")),
                    "mae": self._fmt_num(model.get("FeatureGCN", {}).get("mae")),
                    "detail": (
                        f"相对 LightGCN 的 RMSE 改善 {self._fmt_pct(model_highlights.get('featuregcn_vs_lightgcn_rmse_gain_pct'))}，"
                        f"相对 SVD 的 RMSE 改善 {self._fmt_pct(model_highlights.get('featuregcn_vs_svd_rmse_gain_pct'))}。"
                    ),
                },
            ],
            "hybrid_cards": [
                {
                    "title": "meta-only",
                    "struct": self._fmt_num(hybrid_methods.get("meta_only", {}).get("avg_struct_overlap_top10")),
                    "risk": self._fmt_pct(hybrid_methods.get("meta_only", {}).get("cross_topic_ratio_top10") * 100),
                    "detail": "只看结构 / 元数据相似度。",
                },
                {
                    "title": "nlp-only",
                    "struct": self._fmt_num(hybrid_methods.get("nlp_only", {}).get("avg_struct_overlap_top10")),
                    "risk": self._fmt_pct(hybrid_methods.get("nlp_only", {}).get("cross_topic_ratio_top10") * 100),
                    "detail": "只看评论与文本相似度。",
                },
                {
                    "title": "current_filtered_v5",
                    "struct": self._fmt_num(hybrid_methods.get("current_filtered_v5", {}).get("avg_struct_overlap_top10")),
                    "risk": self._fmt_pct(hybrid_methods.get("current_filtered_v5", {}).get("cross_topic_ratio_top10") * 100),
                    "detail": (
                        f"相对 meta-only 的结构一致率提升 {self._fmt_pct(hybrid_highlights.get('vs_meta_struct_gain_pct'))}，"
                        f"相对 nlp-only 的跨题材风险下降 {self._fmt_pct(hybrid_highlights.get('vs_nlp_cross_topic_drop_pct'))}。"
                    ),
                },
            ],
            "midterm_alignment": metrics.get("midterm_alignment", []),
            "source_files": {
                "metrics": str(self.metrics_path),
                "svd": str(self.project_root / "3. Game" / "G2.0 数据预处理与基准模型搭建.py"),
                "lightgcn": str(self.project_root / "3. Game" / "G2.2 Train_LightGCN_Baseline.py"),
                "featuregcn": str(self.project_root / "3. Game" / "G2.3 Train_FeatureGCN.py"),
                "manual_eval": str(self.project_root / "manual_evaluation_sheet.xlsx"),
            },
        }
