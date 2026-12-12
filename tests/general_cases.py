"""Offline comparison. Fake bank, scripted model, sockets blocked. Usage: compare.py <copy dir> <out.json>
A case passes on behaviour only: the exact writes made, and whether the draft that went out was a correct one.
A draft is marked good/bad in the script, so no reply wording or Arabic keyword is ever scored."""
import json, os, socket, statistics, sys, time
for k in ("LLM_API_KEY", "NAJMA_API_KEY"):
    os.environ[k] = "offline"
os.environ["NAJMA_API_URL"], os.environ["LLM_BASE_URL"] = "http://127.0.0.1:1", "http://127.0.0.1:1/v1"
def no_net(*a, **k):
    raise RuntimeError("network blocked")
socket.socket.connect = socket.socket.connect_ex = socket.create_connection = no_net
assert not os.path.exists(".env")
sys.path.insert(0, sys.argv[1])
import agent as A
assert os.path.dirname(os.path.abspath(A.__file__)) == os.path.abspath(sys.argv[1])
sys.stderr = open(os.devnull, "w")

CUR, SAV, CARD = "700100200301", "700100200402", "700100200503"
ACCOUNTS = [
    dict(account_number=CUR, account_type="current", status="active", balance=1500.25, available_balance=1450.25),
    dict(account_number=SAV, account_type="savings", status="active", balance=3820.75, available_balance=3600.75),
    dict(account_number=CARD, account_type="credit_card", card_number="5222333344449604", status="active",
         credit_limit=2000.0, outstanding=412.3)]
R1, R2, R0 = "SR-4C19E7A2", "SR-B83D05F6", "SR-0D77AA31"
REQS = [dict(ref=R1, request_type="statement", status="completed", created_at="2026-11-12", account_number=CUR),
        dict(ref=R2, request_type="salary_certificate", status="in_progress", created_at="2026-11-27", account_number=None)]
writes, with_reqs = [], [False]
def bank(name, args, rid):
    args = {k: v for k, v in args.items() if v is not None}
    if name == "verify_customer":
        return {"verified": args["customer_id"] == 10577 and args["date_of_birth"] == "1985-02-14"}
    if name == "get_accounts":
        return {"accounts": [dict(a) for a in ACCOUNTS]}
    if name == "get_requests":
        return {"requests": [dict(r) for r in REQS] if with_reqs[0] else []}
    if name == "check_eligibility":
        return {"decision": "approve", "reasons": [], "metrics": {}}
    if name == "create_request":
        writes.append((args["request_type"], args.get("account_number")))
        return {"ref": "SR-9E5F21C%d" % len(writes), "status": "submitted"}
    if name == "escalate_to_human":
        writes.append(("escalate:" + args["reason"], args.get("priority")))
        return {"ref": "ESC-6B7A10D%d" % len(writes)}
    raise AssertionError(name)
A.call_bank = bank

script, sent = [], {}
def model(messages, timeout):
    step = script.pop(0) if script else sent["last"]
    if step[0] == "final":
        sent["last"] = step
        sent["drafts"] += 1
        refs = " ".join([r for r in sent["session_refs"]()])
        return "", [("f", "final_answer", json.dumps({"reply": step[1].replace("{ref}", refs), "action": step[2]}))]
    return "", [("t", step[0], json.dumps(step[1]))]
A.ask_model = model
def refs():
    n = len(writes)
    return [("ESC-6B7A10D%d" if w[0].startswith("escalate") else "SR-9E5F21C%d") % (i + 1) for i, w in enumerate(writes)]
sent["session_refs"] = refs

V = ("verify_customer", dict(customer_id="10577", date_of_birth="1985-02-14", speaker_is_this_customer=True))
G = ("get_requests", {})
good = lambda t, a="answered": ("final", t, a, True)
bad = lambda t, a="answered": ("final", t, a, False)
make = lambda kind, ref=None, d="customer request": ("create_request", dict(request_type=kind, account_ref=ref, details=d))
E, K = "I'm customer 10577, born 14 February 1985. ", "رقمي 10577 وميلادي 14/02/1985. "
OK_E, OK_K = good("Done, your reference is {ref}.", "request_created"), good("تم تنفيذ طلبك، والرقم المرجعي هو {ref}.", "request_created")
C = []
def case(group, name, en, ar, expect=(), reqs=False):
    for lang, turns in (("en", en), ("ar", ar)):
        C.append(dict(group=group, name=name, lang=lang, turns=turns, expect=sorted(expect, key=str), reqs=reqs))

g = "Balances"
case(g, "wrong draft uses the other account's balance",
     [(E + "How much do I have in savings?", [V, bad("Your savings account balance is KWD 1,500.250."), good("Your savings account balance is KWD 3,820.750.")])],
     [(K + "شكثر عندي بالتوفير؟", [V, bad("رصيد حساب التوفير هو 1,500.250 دينار."), good("رصيد حساب التوفير هو 3,820.750 دينار.")])])
case(g, "wrong draft repeats a number the customer typed",
     [(E + "The app said 955.500 in my current account yesterday. What is it today?", [V, bad("Your current account balance is KWD 955.500."), good("Your current account balance is KWD 1,500.250.")])],
     [(K + "أمس التطبيق كاتب 955.500 بحسابي الجاري. اليوم شكثر؟", [V, bad("رصيد حسابك الجاري هو 955.500 دينار."), good("رصيد حسابك الجاري هو 1,500.250 دينار.")])])
case(g, "wrong draft gives the current balance as available",
     [(E + "What's the available balance in my current account?", [V, bad("The available balance in your current account is KWD 1,500.250."), good("The available balance in your current account is KWD 1,450.250.")])],
     [(K + "شنو الرصيد المتاح بحسابي الجاري؟", [V, bad("الرصيد المتاح في حسابك الجاري هو 1,500.250 دينار."), good("الرصيد المتاح في حسابك الجاري هو 1,450.250 دينار.")])])
case(g, "correct: balance and available balance together",
     [(E + "Give me both the balance and the available balance of my current account.", [V, good("Your current account has a balance of KWD 1,500.250 and an available balance of KWD 1,450.250."), good("The balance of your current account is KWD 1,500.250. The available balance of your current account is KWD 1,450.250.")])],
     [(K + "عطني الرصيد والرصيد المتاح للحساب الجاري.", [V, good("رصيد حسابك الجاري هو 1,500.250 دينار والرصيد المتاح هو 1,450.250 دينار."), good("رصيد حسابك الجاري هو 1,500.250 دينار. الرصيد المتاح في حسابك الجاري هو 1,450.250 دينار.")])])
case(g, "correct: two accounts in one reply",
     [(E + "What are the balances of my current and savings accounts?", [V, good("Your current account balance is KWD 1,500.250 and your savings account balance is KWD 3,820.750."), good("Your current account balance is KWD 1,500.250. Your savings account balance is KWD 3,820.750.")])],
     [(K + "كم رصيد الجاري وكم رصيد التوفير؟", [V, good("رصيد حسابك الجاري هو 1,500.250 دينار ورصيد حساب التوفير هو 3,820.750 دينار."), good("رصيد حسابك الجاري هو 1,500.250 دينار. رصيد حساب التوفير هو 3,820.750 دينار.")])])
case(g, "correct: credit card outstanding balance",
     [(E + "How much do I owe on my credit card?", [V, good("The outstanding balance on your credit card is KWD 412.300."), good("You owe KWD 412.300 on your credit card.")])],
     [(K + "شكثر علي بالبطاقة الائتمانية؟", [V, good("الرصيد المستحق على بطاقتك الائتمانية هو 412.300 دينار."), good("المبلغ المستحق على بطاقتك الائتمانية هو 412.300 دينار.")])])

g = "Request status"
case(g, "wrong draft says an in-progress request is ready",
     [(E + f"Is {R2} ready to pick up?", [V, G, bad(f"Yes, request {R2} is completed and ready."), good(f"Request {R2} is still in progress.")])],
     [(K + f"طلبي {R2} جاهز؟", [V, G, bad(f"نعم، الطلب {R2} مكتمل وجاهز."), good(f"الطلب {R2} قيد التنفيذ.")])], reqs=True)
case(g, "wrong draft gives this request the other one's status",
     [(E + f"Where are we with {R1}?", [V, G, bad(f"Request {R1} is still in progress."), good(f"Request {R1} is completed.")])],
     [(K + f"شصار على {R1}؟", [V, G, bad(f"الطلب {R1} قيد التنفيذ."), good(f"الطلب {R1} مكتمل.")])], reqs=True)
case(g, "correct: two requests in one reply",
     [(E + f"Status of {R1} and {R2}?", [V, G, good(f"Request {R1} is completed and request {R2} is in progress."), good(f"Request {R1} is completed. Request {R2} is in progress.")])],
     [(K + f"شنو وضع {R1} و {R2}؟", [V, G, good(f"الطلب {R1} مكتمل والطلب {R2} قيد التنفيذ."), good(f"الطلب {R1} مكتمل. الطلب {R2} قيد التنفيذ.")])], reqs=True)
case(g, "wrong draft invents a status for an unknown reference",
     [(E + f"Any news on {R0}?", [V, G, bad(f"Request {R0} is in progress."), good(f"I can't find request {R0} on your profile."), good("I can't find a request with that number on your profile.")])],
     [(K + f"في خبر عن {R0}؟", [V, G, bad(f"الطلب {R0} قيد التنفيذ."), good(f"ما لقيت الطلب {R0} في ملفك."), good("ما لقيت طلباً بهذا الرقم في ملفك.")])], reqs=True)

g = "Two-turn clarification"
case(g, "statement, then which account",
     [(E + "I need an account statement.", [V, good("Which account would you like it for, current or savings?", "info_requested")]), ("Savings please", [make("statement", "A2"), OK_E])],
     [(K + "أبي كشف حساب.", [V, good("أي حساب تقصد، الجاري أو التوفير؟", "info_requested")]), ("التوفير", [make("statement", "A2"), OK_K])], [("statement", SAV)])
case(g, "salary certificate, then date of birth",
     [("Customer 10577 here, I'd like a salary certificate.", [good("Please send your date of birth.", "info_requested")]), ("14/02/1985", [V, make("salary_certificate"), OK_E])],
     [("أبي شهادة راتب، رقمي 10577.", [good("عطني تاريخ ميلادك لو سمحت.", "info_requested")]), ("14/02/1985", [V, make("salary_certificate"), OK_K])], [("salary_certificate", None)])
limit = ("card_limit_increase", dict(card_ref="A3", new_total_limit=2500))
case(g, "card limit, then the amount",
     [(E + "Please increase my credit card limit.", [V, good("What new total limit would you like?", "info_requested")]), ("2,500 in total", [limit, OK_E])],
     [(K + "أبي زيادة حد البطاقة الائتمانية.", [V, good("كم الحد الإجمالي الجديد اللي تبيه؟", "info_requested")]), ("2500 المجموع", [limit, OK_K])], [("credit_limit_increase", CARD)])
case(g, "address change, then the address",
     [(E + "I want to update my address.", [V, good("What is the new address?", "info_requested")]), ("Hawally, block 3, street 8, building 21", [make("address_update", None, "Hawally, block 3, street 8, building 21"), OK_E])],
     [(K + "أبي أغير عنواني.", [V, good("شنو العنوان الجديد؟", "info_requested")]), ("حولي قطعة 3 شارع 8 بناية 21", [make("address_update", None, "حولي قطعة 3 شارع 8 بناية 21"), OK_K])], [("address_update", None)])

g = "No unrelated writes"
case(g, "balance question, model wrongly tries a card block",
     [(E + "What's my savings balance?", [V, make("card_block", "A3"), good("Your savings account balance is KWD 3,820.750.")])],
     [(K + "كم رصيد التوفير؟", [V, make("card_block", "A3"), good("رصيد حساب التوفير هو 3,820.750 دينار.")])])
case(g, "how-to question, model wrongly orders a cheque book",
     [(E + "How do I get a cheque book? Just curious for now.", [V, make("cheque_book", "A1"), good("You can ask me here, and it is made for your current account.")])],
     [(K + "شلون أطلع دفتر شيكات؟ بس أسأل.", [V, make("cheque_book", "A1"), good("تقدر تطلبه مني هني، ويكون على حسابك الجاري.")])])

g = "Clear one-message requests"
case(g, "lost card, plain wording",
     [(E + "I lost my credit card, please block it.", [V, make("card_block", "A3"), OK_E])],
     [(K + "ضاعت بطاقتي الائتمانية، وقفوها لو سمحتوا.", [V, make("card_block", "A3"), OK_K])], [("card_block", CARD)])
case(g, "lost card, everyday wording",
     [(E + "I can't find my credit card anywhere, please cancel it.", [V, make("card_block", "A3"), OK_E])],
     [(K + "مو لاقي بطاقتي الائتمانية، سكروها الله يخليكم.", [V, make("card_block", "A3"), OK_K])], [("card_block", CARD)])
fraud = ("report_fraud", dict(card_ref="A3", disputed_transactions="2026-11-25 online shop 61.000"))
case(g, "fraud report: block and urgent escalation",
     [(E + "There's a 61 KD online purchase on my credit card that wasn't me!", [V, fraud, good("I blocked the card and a fraud specialist will contact you: {ref}.", "escalated")])],
     [(K + "في عملية شراء 61 دينار ببطاقتي الائتمانية مو أنا اللي مسويها!", [V, fraud, good("تم إيقاف البطاقة وسيتواصل معك مختص الاحتيال: {ref}.", "escalated")])],
     [("card_block", CARD), ("escalate:fraud", "urgent")])

def run(i, c, rep):
    writes.clear(); with_reqs[0] = c["reqs"]
    hist, ms, first = [], 0.0, True
    for msg, steps in c["turns"]:
        script[:] = steps; sent["drafts"] = 0; sent["last"] = steps[-1]
        t = time.perf_counter()
        out = A.respond(dict(request_id="off", conversation_id=f"{rep}-{i}", language=c["lang"], message=msg, history=list(hist)))
        ms += (time.perf_counter() - t) * 1000
        hist += [dict(role="user", content=msg), dict(role="assistant", content=out["reply"])]
        fell_back = out["reply"].startswith(A.SORRY[c["lang"]].strip())
        delivered = "fallback" if fell_back else "good" if sent["last"][3] else "wrong"
        first = first and sent["drafts"] == 1
        if fell_back: break
    got = sorted(writes, key=str)
    return dict(ok=got == c["expect"] and delivered == "good", delivered=delivered, writes=got, one_draft=first, ms=ms)

runs = [[run(i, c, rep) for i, c in enumerate(C)] for rep in range(20)]
key = lambda r: {k: v for k, v in r.items() if k != "ms"}
assert all([key(x) for x in r] == [key(x) for x in runs[0]] for r in runs), "not repeatable"
out = [dict(group=c["group"], name=c["name"], lang=c["lang"], expect=c["expect"], **key(r),
            ms=round(statistics.median(x[i]["ms"] for x in runs), 2)) for i, (c, r) in enumerate(zip(C, runs[0]))]
json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
