# Support Ticket Triage — Model 22 客服工单智能分流

把客户消息自动分类、定优先级、判情绪、抽关键信息并起草回复。铁律：只依据原文，不编造订单/政策/赔偿承诺，涉及退款赔偿只建议转人工。

> **基座说明（重要）**：设计参考 Qwen3.8-27B (Apache-2.0, HF 2026最受欢迎) + laya 分类路由思路 (Apache-2.0)；2026-12-15 试跑实际使用天翼 Xing4.1-Preview 近似通道。本仓是提示词 + 工具原型，**不是训练好的模型权重**，不冒充设计基座已跑通。

## 为什么选这个方向
HF 2026高赞榜 laya 分类路由被称最实用；客服分流是中小商家天天要付费的刚需，可直接接工单/私信系统。

## 实测
见 [docs/grading.md](docs/grading.md) 与 docs/results.json（合成题目，5题）。

## 用法
```bash
MODEL_API_BASE=https://<openai-compatible-endpoint>/v1 MODEL_NAME=<model> MODEL_API_KEY=<key> python3 run.py "你的输入"
```
Key 只走环境变量，不进仓库。系统提示词见 [system_prompt.txt](system_prompt.txt)。

## 目标客户 / 交付形态 / 变现路径
- 目标客户：中小电商、SaaS、本地服务商家客服团队
- 交付形态：提示词包+单文件工具 → API分流服务/私有部署
- 变现路径：按工单量API、私有部署、客服代运营工具包

## 作者与版权 / Authors & Copyright
**wdd** — 设计、试跑、实测与维护。

Copyright (c) 2026 wdd。本项目按 [MIT License](LICENSE) 授权；再分发须保留版权与许可声明并署名原作者。基座模型权重归其权利人，本仓不含权重，见 [NOTICE](NOTICE)。
## v0.2 独立升级 (2026-12-15, wdd)
参考同类结构化路由/SLA分流（只学方法不抄代码），独立差异：本地硬规则兜底——`validate.py`剥围栏修复JSON，并强制退款/赔偿/投诉/换货转人工，修复首跑need_human偏弱缺陷；新增queue/sla_hours/confidence可直接接工单系统。

## v0.3 离线确定性分诊层 (2026-12-26, wdd)
新增 `triage.py`：零依赖、无网络，先于 LLM 做意图/紧急度/影响/情感分诊与硬熔断转人工，
低置信路由人工分诊；draft_reply 回引问题词/订单号去模板化，不承诺金额/赔偿/时效。
```bash
python3 triage.py "包裹三天没动静，订单号A123，再不处理我就投诉曝光"
python3 eval.py
```
合成评测 122 条（模板110+难例12，非真实工单，分数高估）：类别准确率 98.36%（基线43.44%）、
宏F1 98.29%、转人工召回 100%；难例类别 83.33%。详见 [docs/grading-v03.md](docs/grading-v03.md)。
