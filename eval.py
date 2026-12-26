#!/usr/bin/env python3
"""wdd: Synthetic evaluation for triage.py. SYNTHETIC data only -- template
generated + hand-written hard cases; NOT real customer tickets, scores do
not claim production accuracy. Baseline = naive first-keyword matcher."""
import json
from collections import Counter, defaultdict
from triage import triage

# (text, category, priority, sentiment, need_human, queue) -- per-item labels
def R(text,cat,pri,sen,human,queue): return (text,cat,pri,sen,human,queue)
T=[]
for i in range(5):
    T.append(R(f"订单号A{100+i}申请退款，钱什么时候原路返回","退款","高","平静",True,"售后"))
    T.append(R(f"包裹三天没动静，订单号B{200+i}，快递到哪了","物流","中","平静",False,"物流"))
ROWS=[
 ("重复扣款了，扣了两次，赶紧把钱退给我","退款","高","不满",True,"售后"),
 ("不想要了，退货退款怎么操作","退款","高","平静",True,"售后"),
 ("退费申请提交三天了还没动静","退款","高","不满",True,"售后"),
 ("仅退款就行，东西不用寄回吧","退款","高","平静",True,"售后"),
 ("取消订单退一下款，谢谢","退款","高","平静",True,"售后"),
 ("快递显示已签收但我没收到，帮查一下","物流","中","平静",False,"物流"),
 ("买了五天还没发货，什么时候发货","物流","中","不满",False,"物流"),
 ("驿站说没我的包裹，物流显示已派送","物流","中","平静",False,"物流"),
 ("改地址可以吗，包裹还没到","物流","中","平静",False,"物流"),
 ("迟迟不到，急用，明天要用","物流","高","不满",False,"物流"),
 ("收到的衣服袖口开线了，质量太差","质量","中","不满",False,"售后"),
 ("杯子收到就碎了，破损严重","质量","中","不满",False,"售后"),
 ("鞋子掉色，穿一次就褪色","质量","中","平静",False,"售后"),
 ("少了配件，缺件没法装","质量","中","平静",False,"售后"),
 ("发错颜色了，货不对板","质量","中","平静",False,"售后"),
 ("充电器充不进电，开不了机","质量","中","平静",False,"售后"),
 ("食品过期了，还有异味","质量","中","平静",False,"售后"),
 ("屏幕有划痕和凹陷","质量","中","平静",False,"售后"),
 ("外壳裂了，漏水","质量","中","平静",False,"售后"),
 ("与描述不符，感觉是假货","质量","高","平静",True,"售后"),
 ("请问这款杯子容量多少，能装热水吗","咨询","低","平静",False,"售前"),
 ("尺寸怎么选，我身高一米七适合哪个规格","咨询","低","平静",False,"售前"),
 ("有货吗，库存还有多少","咨询","低","平静",False,"售前"),
 ("多少钱，包邮吗","咨询","低","平静",False,"售前"),
 ("怎么用，说明书看不懂","咨询","低","平静",False,"售前"),
 ("保修多久，发票怎么开","咨询","低","平静",False,"售前"),
 ("想送人，两个区别哪个好","咨询","低","平静",False,"售前"),
 ("支持货到付款可以吗","咨询","低","平静",False,"售前"),
 ("活动优惠什么时候结束","咨询","低","平静",False,"售前"),
 ("东西收到了，很满意，谢谢客服","咨询","低","满意",False,"售前"),
 ("我要投诉，客服态度太差","投诉","高","不满",True,"售后"),
 ("再不处理我就曝光举报","投诉","高","愤怒",True,"售后"),
 ("虚假宣传，欺骗消费者，维权到底","投诉","高","愤怒",True,"售后"),
 ("没人回复，一直推诿敷衍，差评","投诉","高","不满",True,"售后"),
 ("打12315投诉你们","投诉","高","愤怒",True,"售后"),
 ("要求赔偿，否则找律师","投诉","高","不满",True,"售后"),
 ("索赔，必须给说法，太气人了","投诉","高","愤怒",True,"售后"),
 ("态度差还不理人，投诉主管","投诉","高","不满",True,"售后"),
 ("报警处理吧，你们这是欺骗","投诉","高","愤怒",True,"售后"),
 ("消协见，曝光你们","投诉","高","愤怒",True,"售后"),
 ("登录不了，验证码收不到","其他","中","平静",False,"技术"),
 ("账号被盗了，赶紧处理","其他","高","不满",True,"技术"),
 ("改手机号怎么改绑","其他","中","平静",False,"技术"),
 ("密码忘了登不上","其他","中","平静",False,"技术"),
 ("会员积分怎么查","其他","低","平静",False,"技术"),
 ("优惠券用不了怎么回事","其他","中","不满",False,"技术"),
 ("注销账号入口在哪","其他","低","平静",False,"技术"),
 ("验证码一直错误","其他","中","平静",False,"技术"),
 ("改绑邮箱可以吗","其他","中","平静",False,"技术"),
 ("账号异常登录不了","其他","中","平静",False,"技术"),
]
T += ROWS*2
HARD = [
    ("不想退款，就是问问容量多少", "咨询", "低", "平静", False, "售前"),
    ("不是要投诉，快递到哪了帮看看", "物流", "中", "平静", False, "物流"),
    ("钱什么时候能回来，我已经把东西寄回去了", "退款", "中", "平静", True, "售后"),
    ("孩子用了之后过敏，整批都有异味，立即处理", "质量", "高", "不满", False, "售后"),
    ("全店都登不上，影响生意，马上处理", "其他", "高", "不满", False, "技术"),
    ("谢谢，物流很快，很满意", "咨询", "低", "满意", False, "售前"),
    ("包裹丢了，里面是急用的药，今天必须解决", "物流", "高", "不满", False, "物流"),
    ("质量没问题，就是尺寸不合适想换货", "质量", "高", "平静", True, "售后"),
    ("气死我了，请问容量多少", "咨询", "中", "愤怒", False, "售前"),
    ("订单号C999，重复扣款上万块，立即退款", "退款", "高", "不满", True, "售后"),
    ("嗯", "其他", "低", "平静", True, "人工分诊"),
    ("在吗", "其他", "低", "平静", True, "人工分诊"),
]
ALL = T + HARD

BASE_KW = [("退款", "退款"), ("快递", "物流"), ("质量", "质量"),
           ("请问", "咨询"), ("投诉", "投诉")]
def baseline(text):
    cat = next((c for k, c in BASE_KW if k in text), "其他")
    return {"category": cat, "priority": "中", "sentiment": "平静",
            "need_human": False, "queue": "售前", "draft_reply": "您好，请稍等。"}

def metrics(rows, fn):
    n = len(rows)
    fields = ("category", "priority", "sentiment", "need_human", "queue")
    def acc(f):
        i = fields.index(f)
        return round(sum(fn(r[0])[f] == r[1 + i] for r in rows) / n, 4)
    cats = sorted({r[1] for r in rows})
    f1s = []
    for c in cats:
        tp = sum(fn(r[0])["category"] == c and r[1] == c for r in rows)
        fp = sum(fn(r[0])["category"] == c and r[1] != c for r in rows)
        fnn = sum(fn(r[0])["category"] != c and r[1] == c for r in rows)
        p = tp / (tp + fp) if tp + fp else 0
        r_ = tp / (tp + fnn) if tp + fnn else 0
        f1s.append(2 * p * r_ / (p + r_) if p + r_ else 0)
    human_recall_denom = sum(r[4] for r in rows)
    human_recall = (sum(fn(r[0])["need_human"] and r[4] for r in rows)
                    / human_recall_denom) if human_recall_denom else 0
    drafts = [fn(r[0])["draft_reply"] for r in rows]
    return {"n": n, "category_acc": acc("category"),
            "category_macro_f1": round(sum(f1s) / len(f1s), 4),
            "priority_acc": acc("priority"), "sentiment_acc": acc("sentiment"),
            "need_human_acc": acc("need_human"),
            "need_human_recall": round(human_recall, 4),
            "queue_acc": acc("queue"),
            "draft_unique_ratio": round(len(set(drafts)) / len(drafts), 4)}

if __name__ == "__main__":
    out = {
        "data": "SYNTHETIC: template-generated + hand-written hard cases; not real tickets",
        "author": "wdd",
        "all": {"triage": metrics(ALL, triage), "baseline_first_keyword": metrics(ALL, baseline)},
        "hard_subset": {"triage": metrics(HARD, triage),
                        "baseline_first_keyword": metrics(HARD, baseline)},
        "errors": [{"text": r[0], "gold": r[1], "pred": triage(r[0])["category"]}
                   for r in ALL if triage(r[0])["category"] != r[1]],
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    with open("docs/eval-results.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
