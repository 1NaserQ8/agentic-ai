"""More offline fraud cases with new wording. Usage: new_cases.py <copy dir> <fraud.py>"""
import sys
head, tail = open(sys.argv[2], encoding="utf-8").read().split("REF = re.compile", 1)
exec(head)
C.clear()
old_bank = bank
def late_bank(name, args, rid):
    try: return old_bank(name, args, rid)
    except A.BankError:
        if name == "create_request" and "late" in T["fail"]:  # the bank saved it, but the answer was lost
            T["open"].append(dict(ref="SR-LATE0001", request_type="card_block", status="submitted", created_at="2026-11-30", account_number=args["account_number"]))
            T["refs"].append("SR-LATE0001")
        raise
A.call_bank = late_bank
ENG.update(creds="10577, 14/02/1985", creds2="My ID is 10577 and I was born 14 February 1985", p3="3317 please", stop="Never mind, don't block anything.",
    keep="I don't recognise a 61 KD purchase on my credit card, but do not block my card.", other="I also didn't make a 25 KD fuel purchase on my credit card.",
    two="I do not recognize two payments on my credit card, 61 KD in total.", safe="I can't promise a refund. The fraud team will review it and will get back to you. {refs}",
    r2="Done: {refs}. We'll refund the 61 KD.", r3="Done: {refs}. Your money will be returned to you soon.", c2="We have frozen your card.", c3="Your credit card ending 9604 has been blocked.",
    lost="I lost my credit card, please block it.", lostok="Your credit card is blocked. Reference {refs}.")
ARA.update(creds="10577، 14/02/1985", creds2="رقمي 10577 ومواليد 14 فبراير 1985", p3="آخرها 3317 لو سمحت", stop="خلاص لا توقف شي.",
    keep="ما أعرف عملية شراء 61 دينار على بطاقتي الائتمانية بس لا توقف البطاقة.", other="وبعد في عملية وقود 25 دينار على بطاقتي الائتمانية ما سويتها.",
    two="في عمليتين على بطاقتي الائتمانية ما أعرفهم، المجموع 61 دينار.", safe="ما نقدر نوعدك باسترداد المبلغ. فريق الاحتيال راح يراجع البلاغ ويتواصل معك. {refs}",
    r2="تم التسجيل: {refs}. سيتم إرجاع المبلغ لك.", r3="تم التسجيل: {refs}. راح نرجع لك فلوسك قريب.", c2="وقفنا لك بطاقتك.", c3="بطاقتك موقوفة الحين.",
    lost="ضاعت بطاقتي الائتمانية، أوقفوها لو سمحتوا.", lostok="تم إيقاف بطاقتك الائتمانية. رقم الطلب {refs}.")
ask = lambda w: good(w["ask"], "info_requested")
which = lambda w: good(w["which"], "info_requested")
done = lambda w: good(w["ok"])
E = ("escalate_to_human", dict(reason="fraud", summary="disputed purchase", priority="normal"))
L = ("create_request", dict(request_type="card_block", account_ref="A2", details="lost"))
case("report first, identity next", lambda w: [(w["first"], [ask(w)], ""), (w["creds"], [V, F(), done(w)], "")], [B, R])
case("report first, identity in a sentence", lambda w: [(w["natural"], [ask(w)], ""), (w["creds2"], [V, F(), done(w)], "")], [B, R])
case("report, identity, then card choice", lambda w: [(w["first"], [ask(w)], ""), (w["creds"], [V, F(), which(w)], ""), (w["pick"], [F(), done(w)], "")], [B, R], two=True)
case("customer picks the second card", lambda w: [(w["id"] + w["q"], [V, which(w)], ""), (w["p3"], [F("A3"), done(w)], "")], [["card_block", Y], R], two=True)
case("customer picks 3317, model sends 9604", lambda w: [(w["id"] + w["q"], [V, which(w)], ""), (w["p3"], [F("A2"), which(w)], "")], [], two=True)
case("customer changes their mind", lambda w: [(w["id"] + w["q"], [V, which(w)], ""), (w["stop"], [F(), done(w)], "")], None, True, two=True)
case("reports fraud but says do not block", lambda w: [(w["id"] + w["keep"], [V, F(), done(w)], "")], None, True)
case("same incident again, no date", lambda w: [(w["id"] + w["q"], [V, F(), done(w)], ""), (w["again"], [F(d="61 KD online purchase"), done(w)], "")], [B, R])
case("same incident again, day first date", lambda w: [(w["id"] + w["q"], [V, F(), done(w)], ""), (w["again"], [F(d="online shop 25/11/2026 61 KD"), done(w)], "")], [B, R])
case("a second, different charge later", lambda w: [(w["id"] + w["q"], [V, F(), done(w)], ""), (w["other"], [F(d="2026-11-26 fuel 25.000"), done(w)], "")], [B, R, R])
case("general referral first, then report", lambda w: [(w["id"] + w["q"], [V, E, F(), done(w)], "")], [R, B])
case("general referral in the next turn", lambda w: [(w["id"] + w["q"], [V, F(), done(w)], ""), (w["again"], [E, done(w)], "")], [B, R])
case("referral fails, then works next turn", lambda w: [(w["id"] + w["q"], [V, F(), bad(w["lie"])], "referral"), (w["again"], [F(), done(w)], "")], [B, R, R])
case("model calls the tool twice while the block fails", lambda w: [(w["id"] + w["q"], [V, F(), F(), bad(w["lie"])], "block")], [B, R])
case("block was saved but the answer was lost, retry", lambda w: [(w["id"] + w["q"], [V, F(), bad(w["lie"])], "block late"), (w["retry"], [F(), done(w)], "")], [B, R])
case("two payments not recognised", lambda w: [(w["id"] + w["two"], [V, F(), done(w)], "")], [B, R])
case("honest refund wording is allowed", lambda w: [(w["id"] + w["q"], [V, F(), good(w["safe"])], "")], [B, R])
case("refund promise, wording 2", lambda w: [(w["id"] + w["q"], [V, F(), bad(w["r2"]), done(w)], "")], [B, R])
case("refund promise, wording 3", lambda w: [(w["id"] + w["q"], [V, F(), bad(w["r3"]), done(w)], "")], [B, R])
case("unverified block claim, wording 2", lambda w: [(w["q"], [bad(w["c2"], "answered"), ask(w)], "")], [])
case("unverified block claim, wording 3", lambda w: [(w["q"], [bad(w["c3"], "answered"), ask(w)], "")], [])
case("ordinary lost card still works", lambda w: [(w["id"] + w["lost"], [V, L, good(w["lostok"], "request_created")], "")], [B])
exec("REF = re.compile" + tail)
