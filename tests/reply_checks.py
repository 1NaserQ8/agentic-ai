"""Correct replies must pass the reply checks and wrong ones must not. Run through run_all.py."""
import sys

import agent


def make():
    s=agent.Session("r",agent.Memory(),"hello"); s.mem.customer_id=1
    s.mem.accounts=[dict(ref="A1",account_type="current",status="active",account_number="700100200301",balance=1500.25,available_balance=1450.25),
     dict(ref="A2",account_type="savings",status="active",account_number="700100200402",balance=3820.75,available_balance=3600.75),
     dict(ref="A3",account_type="credit_card",status="active",account_number="700100200503",card_number="5222333344449604",credit_limit=2000.0,outstanding=412.3),
     dict(ref="A4",account_type="consumer_loan",status="active",account_number="700100200604",outstanding=5000.5,monthly_installment=217.777)]
    s.mem.requests={"SR-AAAA1111":dict(ref="SR-AAAA1111",status="completed"),"SR-BBBB2222":dict(ref="SR-BBBB2222",status="in_progress"),"SR-CCCC3333":dict(ref="SR-CCCC3333",status="submitted",note_en="Ready for pickup at the branch"),"SR-DDDD4444":dict(ref="SR-DDDD4444",status="rejected")}
    return s
OK=["Your balances are KWD 1,500.250 in your current account and KWD 3,820.750 in your savings account.",
"You have KWD 3,820.750 in savings.","Current account (ending 0301): KWD 1,500.250\nSavings account (ending 0402): KWD 3,820.750",
"You spent KWD 61.000 from your current account in November.","Your savings account needs a minimum balance of KWD 100.000.",
"The total balance of your current and savings accounts is KWD 5,321.000.","Your card has KWD 1,587.700 available from a limit of KWD 2,000.000.",
"The outstanding balance on your consumer loan is KWD 5,000.500 and the instalment is KWD 217.777.",
"You paid KWD 120.000 to your credit card from your current account.","I transferred nothing; your current balance in savings is KWD 3,820.750.",
"رصيد التوفير 3,820.750 دينار، ورصيد الجاري 1,500.250 دينار.","عندك 1,500.250 دينار في الحساب الجاري و3,820.750 دينار في حساب التوفير.",
"المتبقي من قرضك 5,000.500 دينار والقسط 217.777 دينار.","Your salary of KWD 1,200.000 was credited to your current account, and the balance is KWD 1,500.250.",
"Request SR-AAAA1111 is ready.","SR-BBBB2222 is in progress and will be ready in two days.","SR-BBBB2222 is not completed yet.","SR-CCCC3333 is ready for pickup.",
"SR-DDDD4444 was rejected.","Your completed request is SR-AAAA1111.","الطلب SR-BBBB2222 لم يكتمل بعد، وهو قيد التنفيذ.","I can't find SR-EEEE5555."]
BAD=["You have KWD 1,500.250 in savings.","Savings account: KWD 1,500.250","Your balances are KWD 3,820.750 in your current account and KWD 1,500.250 in your savings account.",
"عندك 3,820.750 دينار في الحساب الجاري.","Your savings balance is KWD 3,600.750.","SR-BBBB2222 is complete.","SR-DDDD4444 is being processed.","الطلب SR-AAAA1111 قيد المعالجة.","SR-EEEE5555 is ready."]
n=0
for want,L in((False,OK),(True,BAD)):
    for t in L:
        s=make(); p=agent.wrong_balance(s,t) or agent.wrong_status(s,t)
        if bool(p)!=want: n+=1; print("MISS",want,t,"->",p)
asks={("card_block","وقفوا كرتي"):1,("card_block","someone took my wallet"):1,("statement","send me my account history"):1,("statement","أبي كشف"):1,("salary_certificate","أحتاج شهادة راتب"):1,
("address_update","I moved to Salmiya"):1,("cheque_book","I need a chequebook"):1,("cheque_book","أبي دفتر شيكات"):1,("card_replacement","my card is cracked"):1,("cheque_book","what is my balance"):0,("statement","just curious, how do I get a statement?"):0,("statement","yes please"):0}
for (k,t),ok in asks.items():
    s=make(); s.user_text=t
    if (s.not_asked(k) is None)!=bool(ok): n+=1; print("MISS ask",k,t)
s=make(); s.user_text="yes please"; s.offered="Would you like a statement?"; assert s.not_asked("statement") is None
total = len(OK) + len(BAD) + len(asks) + 1
print("total", total - n, "/", total)
sys.exit(bool(n))
