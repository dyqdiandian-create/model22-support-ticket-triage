#!/usr/bin/env python3
"""wdd: Offline deterministic support-ticket triage. Zero dependencies, no network.

Design (methods learned from public triage practice, code written from scratch):
- Separate intent / urgency / impact / sentiment: anger alone does not make P1.
- Keyword-weighted scoring with negation discount and multi-intent output.
- Confidence from score margin; low confidence routes to a human triage queue.
- Hard circuit-breakers (refund/compensation/legal/exposure/account-theft)
  force human handling regardless of score -- evaluated before any auto-reply.
- Draft replies are assembled from the ticket's own extracted detail
  (order id / quoted issue) with per-category next steps, never promising
  refund amounts, compensation, or deadlines.
"""
import json
import re
import sys

# category -> [(keyword, weight)]  weights: 3=defining, 2=strong, 1=weak/context
LEXICON = {
    "退款": [("退款", 3), ("退钱", 3), ("原路返回", 3), ("退货退款", 3), ("仅退款", 3),
             ("把钱退", 3), ("钱退给我", 3), ("退费", 3), ("取消订单退", 2),
             ("重复扣款", 3), ("多扣了", 2), ("扣了两次", 3), ("chargeback", 3),
             ("退货", 2), ("退掉", 2), ("不要了退", 2), ("申请退", 2)],
    "物流": [("快递", 2), ("物流", 3), ("包裹", 2), ("发货", 2), ("没发货", 3),
             ("未发货", 3), ("签收", 2), ("已签收但", 3), ("没收到", 3), ("未收到", 3),
             ("派送", 2), ("配送", 2), ("运输", 1), ("单号", 2), ("运单", 2),
             ("到哪了", 2), ("什么时候到", 2), ("迟迟不到", 3), ("丢件", 3),
             ("包裹丢", 3), ("驿站", 2), ("自提柜", 2), ("改地址", 2), ("收货地址", 1)],
    "质量": [("开线", 3), ("破损", 3), ("坏了", 3), ("故障", 3), ("不能用", 2),
             ("用不了", 2), ("质量", 2), ("瑕疵", 3), ("裂了", 3), ("碎了", 3),
             ("漏水", 3), ("异味", 2), ("掉色", 2), ("褪色", 2), ("少件", 3),
             ("缺件", 3), ("少了配件", 3), ("发错", 3), ("错发", 3), ("与描述不符", 3),
             ("货不对板", 3), ("假货", 3), ("过期", 2), ("变质", 3), ("划痕", 2),
             ("凹陷", 2), ("不亮", 2), ("充不进电", 3), ("开不了机", 3), ("换货", 2)],
    "咨询": [("请问", 2), ("咨询", 2), ("容量多少", 3), ("尺寸", 2), ("规格", 2),
             ("能装", 1), ("适合", 1), ("怎么用", 2), ("如何使用", 2), ("保修", 2),
             ("发票", 2), ("开票", 2), ("优惠", 1), ("活动", 1), ("有货吗", 3),
             ("库存", 2), ("多少钱", 2), ("价格", 1), ("包邮", 2), ("送人", 1),
             ("区别", 2), ("哪个好", 2), ("支持", 1), ("能不能", 1), ("可以吗", 1),
             ("谢谢客服", 2), ("很满意", 2), ("收到了很", 1)],
    "投诉": [("投诉", 3), ("举报", 3), ("曝光", 3), ("差评", 2), ("态度差", 3),
             ("态度太差", 3), ("不理人", 2), ("没人回复", 2), ("推诿", 3),
             ("敷衍", 2), ("欺骗", 3), ("虚假宣传", 3), ("12315", 3), ("消协", 3),
             ("律师", 3), ("报警", 3), ("维权", 3), ("赔偿", 2), ("索赔", 3)],
    "其他": [("改手机号", 2), ("改绑", 2), ("账号", 1), ("登录不了", 3),
             ("登不上", 3), ("密码", 2), ("验证码", 2), ("被盗", 3), ("注销", 2),
             ("会员", 1), ("积分", 1), ("优惠券用不了", 3)],
}
QUEUE = {"退款": "售后", "物流": "物流", "质量": "售后",
         "咨询": "售前", "投诉": "售后", "其他": "技术"}
HARD_HUMAN = ("退款", "退钱", "赔偿", "索赔", "投诉", "举报", "曝光", "律师",
              "报警", "12315", "消协", "换货", "被盗", "重复扣款", "chargeback", "假货",
              "退费", "维权", "虚假宣传", "推诿")
NEGATORS = ("不想", "不要", "不是要", "并非", "没打算", "不打算", "无需", "不用")
URGENCY = [("立即", 3), ("马上", 3), ("立刻", 3), ("赶紧", 2), ("急用", 3),
           ("今天必须", 3), ("截止", 2), ("明天要用", 2), ("等着用", 2),
           ("无法使用", 3), ("不能用了", 2), ("崩溃", 2), ("被盗", 3),
           ("再不", 2), ("三天了", 1), ("一周了", 2), ("半个月", 2), ("一直没", 1)]
IMPACT = [("全店", 3), ("所有客户", 3), ("批量", 2), ("整批", 2), ("大额", 2),
          ("几千块", 2), ("上万", 3), ("影响生意", 2), ("停业", 3), ("安全", 2),
          ("受伤", 3), ("过敏", 2), ("孩子用了", 2)]
ANGER = [("维权", 3), ("12315", 3), ("报警", 3), ("消协", 3), ("举报", 2), ("欺骗", 2), ("愤怒", 3), ("气死", 3), ("太气人", 3), ("离谱", 2), ("垃圾", 2),
         ("骗子", 3), ("无语", 2), ("受不了", 2), ("必须给说法", 2), ("曝光", 2)]
UNHAPPY = [("还没动静", 2), ("还没发货", 2), ("迟迟", 2), ("碎了", 2), ("破损", 2), ("推诿", 2), ("态度差", 2), ("态度太差", 2), ("被盗", 2), ("过敏", 2), ("丢了", 2), ("重复扣款", 2), ("登不上", 2), ("怎么回事", 2), ("不满", 2), ("失望", 2), ("太差", 2), ("很差", 2), ("糟糕", 2),
           ("不满意", 2), ("等太久", 2), ("还没", 1), ("催", 1)]
HAPPY = [("满意", 2), ("谢谢", 1), ("感谢", 1), ("很好", 2), ("不错", 1),
         ("喜欢", 2), ("点赞", 2), ("好评", 2)]


def _score(text, pairs):
    hits, total = [], 0.0
    for kw, w in pairs:
        idx = text.find(kw)
        if idx < 0:
            continue
        # Negation discount: "不想退款，只问容量" should not score refund fully.
        window = text[max(0, idx - 6):idx]
        factor = 0.15 if any(n in window for n in NEGATORS) else 1.0
        total += w * factor
        hits.append(kw)
    return total, hits


def _sentiment(text):
    a, _ = _score(text, ANGER)
    u, _ = _score(text, UNHAPPY)
    h, _ = _score(text, HAPPY)
    a += min(text.count("！") + text.count("!"), 3) * 0.5
    if a >= 3:
        return "愤怒", a, u, h
    if u >= 2 or a >= 1.5:
        return "不满", a, u, h
    if h >= 3 and u == 0 and a == 0:
        return "满意", a, u, h
    return "平静", a, u, h


def _key_info(text):
    info = {}
    m = re.search(r"(?:订单号?|单号)[:：]?\s*([A-Za-z0-9\-]{4,})", text)
    if m:
        info["订单号"] = m.group(1)
    m = re.search(r"(\d+(?:\.\d+)?)\s*(元|块钱|块)", text)
    if m:
        info["金额"] = m.group(0)
    m = re.search(r"([一二三四五六七八九十\d]+)\s*(天|周|个月)了?", text)
    if m:
        info["时长"] = m.group(0)
    return info


NEXT_STEP = {
    "退款": "我先把这笔的订单和支付记录调出来核对，确认后由专人跟您确认处理方式，您不用重复描述",
    "物流": "我这就按单号查最新轨迹和派送网点，查到节点马上同步您",
    "质量": "麻烦您拍一张问题部位的照片发过来，我对照出库记录核查后给您处理方案",
    "咨询": "我核对一下这款的准确参数再回您，避免给您报个大概数",
    "投诉": "这条我直接升级给主管跟进，会把处理进展同步您，不让您再转述一遍",
    "其他": "我先定位是账号还是系统这边的问题，确认后告诉您下一步怎么操作",
}
OPENING = {
    "愤怒": "您先别急，这事确实耽误您了",
    "不满": "抱歉让您等了这么久",
    "平静": "收到，我来帮您看",
    "满意": "太好了，谢谢您特意来说一声",
}


def triage(text):
    text = (text or "").strip()
    scores, signals = {}, {}
    for cat, pairs in LEXICON.items():
        scores[cat], signals[cat] = _score(text, pairs)
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    top_cat, top = ranked[0]
    second = ranked[1][1]
    if top == 0:
        top_cat = "其他"
    confidence = round(0.35 + 0.6 * (top - second) / (top + 2), 3) if top else 0.3
    secondary = [c for c, s in ranked[1:] if s >= 2 and s >= 0.5 * top]

    urgency, u_hits = _score(text, URGENCY)
    impact, i_hits = _score(text, IMPACT)
    sentiment, a, u, h = _sentiment(text)
    hard = [k for k in HARD_HUMAN if k in text
            and not any(n in text[max(0, text.find(k) - 6):text.find(k)] for n in NEGATORS)]
    # Impact x urgency matrix; sentiment only bumps, never decides alone.
    points = urgency + impact + (2 if hard else 0) + (1 if sentiment == "愤怒" else 0)
    if points >= 5 or hard:  # hard money/legal triggers are P-high (v0.2 compatible)
        priority = "高"
    elif points >= 2 or top_cat in ("物流", "质量") or sentiment in ("愤怒", "不满"):
        priority = "中"
    else:
        priority = "低"
    if any(k in text for k in ("登录不了", "登不上", "验证码", "改绑", "账号异常")):
        points += 2
        if priority == "低":
            priority, sla = "中", 8
    need_human = bool(hard) or top_cat in ("退款", "投诉") or confidence < 0.45
    sla = {"高": 2, "中": 8, "低": 24}[priority]
    queue = QUEUE[top_cat] if confidence >= 0.45 else "人工分诊"
    sla = {"高": 2, "中": 8, "低": 24}[priority]
    info = _key_info(text)
    detail = f"（订单{info['订单号']}）" if "订单号" in info else ""
    issue = "、".join(signals[top_cat][:2]) if signals[top_cat] else "您说的情况"
    draft = (f"{OPENING[sentiment]}。您提到的{issue}{detail}我记下了，"
             f"{NEXT_STEP[top_cat]}。")
    if sentiment == "满意":
        draft = f"{OPENING[sentiment]}，后续使用中有任何问题随时找我。"
    return {
        "category": top_cat, "secondary_intents": secondary,
        "priority": priority, "sentiment": sentiment,
        "urgency_score": urgency, "impact_score": impact,
        "queue": queue, "sla_hours": sla, "confidence": confidence,
        "need_human": need_human, "hard_triggers": hard,
        "signals": signals[top_cat], "key_info": info,
        "summary": text[:60], "draft_reply": draft,
        "reason": f"意图分 {dict((c, s) for c, s in ranked if s)}；紧急{urgency}/影响{impact}",
    }


if __name__ == "__main__":
    inp = " ".join(sys.argv[1:]) or sys.stdin.read()
    print(json.dumps(triage(inp), ensure_ascii=False, indent=2))
