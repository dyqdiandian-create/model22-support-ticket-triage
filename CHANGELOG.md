# Changelog

## v0.3 (2026-12-26, wdd)
- 新增离线确定性分诊层 `triage.py`（零依赖、无网络）：关键词权重意图+否定折扣+多意图、
  紧急度/影响分离打分、情感单独判定、置信度低路由人工分诊、硬熔断强制转人工。
- 去模板化 draft_reply：回引问题词/订单号 + 按类别具体下一步，不承诺金额/赔偿/时效。
- 新增合成评测 `eval.py`（122 条合成数据，含基线对比与难例子集），
  结果见 `docs/grading-v03.md` 与 `docs/eval-results.json`；合成分数不代表生产准确率。

## v0.2 (2026-12-15, wdd)
- `validate.py` JSON 修复 + 退款/赔偿/投诉/换货强制转人工；新增 queue/sla_hours/confidence。
