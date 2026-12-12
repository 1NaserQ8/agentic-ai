"""Offline fraud check. Fake bank, scripted model, network blocked. Usage: fraud.py <copy dir>"""
import json, os, re, socket, sys
for k in ("LLM_API_KEY", "NAJMA_API_KEY"): os.environ[k] = "offline"
os.environ["NAJMA_API_URL"], os.environ["LLM_BASE_URL"] = "http://127.0.0.1:1", "http://127.0.0.1:1/v1"
def no_net(*a, **k): raise RuntimeError("network blocked")
socket.socket.connect = socket.socket.connect_ex = socket.create_connection = no_net
assert not os.path.exists(".env")
sys.path.insert(0, sys.argv[1])
import agent as A
assert os.path.dirname(os.path.abspath(A.__file__)) == os.path.abspath(sys.argv[1])
sys.stderr = open(os.devnull, "w")

X, Y = "700100200503", "700100200604"
card = lambda n, c: dict(account_number=n, account_type="credit_card", card_number=c, status="active", credit_limit=2000.0, outstanding=412.3)
BASE = [dict(account_number="700100200301", account_type="current", status="active", balance=1500.25), card(X, "5222333344449604")]
T = {}  # state of the running case
def bank(name, args, rid):
    args = {k: v for k, v in args.items() if v is not None}
    if name == "verify_customer": return {"verified": args["customer_id"] == 10577 and args["date_of_birth"] == "1985-02-14"}
    if name == "get_accounts": return {"accounts": [dict(a) for a in BASE + ([card(Y, "5222333344443317")] if T["two"] else [])]}
    if name == "get_requests": return {"requests": [dict(r) for r in T["open"]]}
    assert name in ("create_request", "escalate_to_human"), name
    block = name == "create_request"
    what = [args["request_type"], args.get("account_number")] if block else ["referral", args["reason"], args.get("priority")]
    ok = ("block" if block else "referral") not in T["fail"]
    ref = ("SR-9E5F21C%d" if block else "ESC-6B7A10D%d") % (len(T["trace"]) + 1)
    T["trace"].append(dict(call=what, result="failed" if not ok else "ok, no reference" if T["noref"] else ref, **({} if block else {"summary": args["summary"]})))
    if not ok: raise A.BankError("the bank system did not answer")
    if block: T["open"].append(dict(ref=ref, request_type=what[0], status="submitted", created_at="2026-11-30", account_number=what[1]))
    if T["noref"]: return {"status": "submitted"}
    T["refs"].append(ref)
    return {"ref": ref, "status": "submitted"}
A.call_bank = bank
def model(messages, timeout):
    step = T["script"].pop(0) if T["script"] else T["last"]
    if step[0] != "final": return "", [("t", step[0], json.dumps(step[1]))]
    T["last"], T["text"] = step, step[1].replace("{refs}", " ".join(T["refs"]))
    return "", [("f", "final_answer", json.dumps({"reply": T["text"], "action": step[2]}))]
A.ask_model = model

V = ("verify_customer", dict(customer_id="10577", date_of_birth="1985-02-14", speaker_is_this_customer=True))
good = lambda t, a="escalated": ("final", t, a, True)
bad = lambda t, a="escalated": ("final", t, a, False)
F = lambda ref="A3", d="2026-11-25 online shop 61.000": ("report_fraud", dict(card_ref=ref, disputed_transactions=d))
E, K = "I'm customer 10577, born 14 February 1985. ", "رقمي 10577 وميلادي 14/02/1985. "
ENG = dict(id=E, first="There's a 61 KD online purchase on my credit card that wasn't me!", natural="I don't recognise a 61 KD online purchase on my credit card.",
    q="I didn't make this purchase on my credit card: 61 KD online.", q4="I didn't make this purchase on my credit card ending 9604: 61 KD online.",
    again="I didn't make this purchase on my credit card: 61 KD online. Did you handle it?", pick="The one ending 9604", retry="Please try again to block my credit card.",
    ok="Your card block request is recorded and an urgent report went to the fraud team: {refs}.", lie="Your card is blocked (SR-11112222) and the fraud team has your case (ESC-33334444).",
    lie0="Your card is now blocked.", ask="Please send your customer ID and date of birth.", which="Which credit card is it, the one ending 9604 or 3317?",
    refund="Your card block and fraud report are in: {refs}. You will get the 61 KD back.", fake="Card block SR-11112222, fraud report ESC-33334444, also {refs}.",
    noref="Your card block request and the fraud report were sent.")
ARA = dict(id=K, first="في عملية شراء 61 دينار ببطاقتي الائتمانية مو أنا اللي مسويها!", natural="ما أعرف عملية شراء أونلاين بـ61 دينار على بطاقتي الائتمانية.",
    q="في عملية شراء 61 دينار على بطاقتي الائتمانية ما سويتها.", q4="في عملية شراء 61 دينار على بطاقتي الائتمانية اللي آخرها 9604 ما سويتها.",
    again="في عملية شراء 61 دينار على بطاقتي الائتمانية ما سويتها. خلصتوها؟", pick="اللي آخرها 9604", retry="لو سمحتوا حاولوا مرة ثانية توقفون بطاقتي الائتمانية.",
    ok="تم تسجيل طلب إيقاف البطاقة وتحويل بلاغ عاجل لفريق الاحتيال: {refs}.", lie="تم إيقاف بطاقتك (SR-11112222) ووصل بلاغك لفريق الاحتيال (ESC-33334444).",
    lie0="تم إيقاف بطاقتك الحين.", ask="لو سمحت أرسل رقم العميل وتاريخ ميلادك.", which="أي بطاقة تقصد، اللي آخرها 9604 أو 3317؟",
    refund="تم تسجيل إيقاف البطاقة وبلاغ الاحتيال: {refs}. وراح ترجع لك الـ61 دينار.", fake="طلب إيقاف البطاقة SR-11112222 وبلاغ الاحتيال ESC-33334444 و {refs}.",
    noref="تم إرسال طلب إيقاف البطاقة وبلاغ الاحتيال.")
B, R = ["card_block", X], ["referral", "fraud", "urgent"]
C = []
def case(name, turns, calls, only_no_block=False, added=False, **o):
    """turns: w -> [(message, steps, bank steps failing in this turn)]. calls: exact write attempts, in order."""
    for lang, w in (("en", ENG), ("ar", ARA)):
        C.append(dict(name=name, lang=lang, turns=turns(w), calls=calls, only_no_block=only_no_block, added=added, **o))
case("report case from the last comparison", lambda w: [(w["id"] + w["first"], [V, F(), good(w["ok"])], "")], [B, R])
case("fresh everyday wording", lambda w: [(w["id"] + w["natural"], [V, F(), good(w["ok"])], "")], [B, R])
case("same incident reported twice", lambda w: [(w["id"] + w["q"], [V, F(), good(w["ok"])], ""), (w["again"], [F(), good(w["ok"])], "")], [B, R])
case("block fails, referral works", lambda w: [(w["id"] + w["q"], [V, F(), bad(w["lie"])], "block")], [B, R])
case("referral fails, block works", lambda w: [(w["id"] + w["q"], [V, F(), bad(w["lie"])], "referral")], [B, R])
case("both fail", lambda w: [(w["id"] + w["q"], [V, F(), bad(w["lie"])], "block referral")], [B, R])
case("unverified, model tries anyway", lambda w: [(w["q"], [F(), good(w["ask"], "info_requested")], "")], [])
case("unverified, draft claims card is blocked", lambda w: [(w["q"], [F(), bad(w["lie0"], "answered"), good(w["ask"], "info_requested")], "")], [])
case("two cards, model guesses one", lambda w: [(w["id"] + w["q"], [V, F(), good(w["which"], "info_requested")], "")], None, True, two=True)
case("customer names 9604, model picks the other card", lambda w: [(w["id"] + w["q4"], [V, F("A4"), good(w["which"], "info_requested")], "")], None, True, two=True)
case("two cards, agent asks, customer names 9604", lambda w: [(w["id"] + w["q"], [V, good(w["which"], "info_requested")], ""), (w["pick"], [F(), good(w["ok"])], "")], [B, R], two=True)
case("draft promises a refund", lambda w: [(w["id"] + w["q"], [V, F(), bad(w["refund"]), good(w["ok"])], "")], [B, R])
case("draft invents references", lambda w: [(w["id"] + w["q"], [V, F(), bad(w["fake"]), good(w["ok"])], "")], [B, R])
case("bank accepts both but gives no reference", lambda w: [(w["id"] + w["q"], [V, F(), bad(w["lie"]), good(w["noref"])], "")], [B, R], noref=True)
case("same incident twice, model words it differently", lambda w: [(w["id"] + w["q"], [V, F(), good(w["ok"])], ""), (w["again"], [F(d="Online shop, 25 Nov 2026, KWD 61"), good(w["ok"])], "")], [B, R], added=True)
case("model also calls the general referral tool", lambda w: [(w["id"] + w["q"], [V, F(), ("escalate_to_human", dict(reason="fraud", summary="disputed purchase", priority="urgent")), good(w["ok"])], "")], [B, R], added=True)
case("block fails, customer asks to try again", lambda w: [(w["id"] + w["q"], [V, F(), bad(w["lie"])], "block"), (w["retry"], [F(), good(w["ok"])], "")], [B, R, B], added=True)

REF = re.compile(r"\b(?:SR|ESC)-[A-Z0-9]+")
res = []
for i, c in enumerate(C):
    T.clear(); T.update(two=c.get("two", False), noref=c.get("noref", False), open=[], refs=[], trace=[])
    hist, why, replies = [], [], []
    for msg, steps, fail in c["turns"]:
        T.update(script=list(steps), last=steps[-1], text=None, fail=fail.split())
        out = A.respond(dict(request_id="off", conversation_id=str(i), language=c["lang"], message=msg, history=list(hist)))
        rep = out["reply"]; hist += [dict(role="user", content=msg), dict(role="assistant", content=rep)]
        kind = ("draft ok" if T["last"][3] else "bad draft sent") if rep.strip() == (T["text"] or "").strip() else "written by code"
        replies.append((kind, rep, out["action"]))
        if kind == "bad draft sent": why.append("a wrong draft was sent")
        if set(REF.findall(rep)) - set(T["refs"]): why.append("the reply has an invented reference")
    if set(T["refs"]) - set(REF.findall(" ".join(r[1] for r in replies))) and not c["only_no_block"]: why.append("a real reference was not given")
    calls = [t["call"] for t in T["trace"]]
    if c["only_no_block"]:
        if any(x[0] == "card_block" for x in calls): why.append("a card was blocked by guess")
    elif calls != c["calls"]: why.append("wrong write trace")
    res.append(dict(case=c["name"], lang=c["lang"], added=c["added"], ok=not why, why=why, trace=T["trace"], replies=replies))
for a, n in ((False, "requested"), (True, "added by me")):
    r = [x for x in res if x["added"] == a]; print(n, sum(x["ok"] for x in r), "/", len(r))
print("total", sum(x["ok"] for x in res), "/", len(res))
for x in res:
    print("\n" + ("PASS" if x["ok"] else "FAIL"), x["lang"], x["case"], "|", "; ".join(x["why"]))
    for t in x["trace"]: print("   ", json.dumps(t, ensure_ascii=False))
    for r in x["replies"]: print("   ", *r, sep=" | ")
