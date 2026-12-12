# Agentic AI: Najma, a bilingual banking agent

An AI customer service agent for a fictional Kuwaiti bank. It understands English and Arabic (including Gulf dialect),
and it completes the request instead of only answering: it blocks a stolen card, orders a statement, checks a loan,
or hands a hard case to a person.

Built by Naser Salamat (team NextMove) for the **Gulf Bank Datathon 2026, Agentic AI track**.

![Landing page](docs/hero.png)

**[Open the landing page](https://claude.ai/artifact/2Vhg5FY72Yn1L8GJu7Eqje)**, with real example conversations and the steps behind each one.

## How it works

> The model decides, the code enforces.

1. The language model reads the message and picks the next step from a small set of tools.
2. Each tool is Python code that checks the bank's rules before it calls the bank API.
3. Every reply is checked again before it is sent to the customer.

| Safety rule | How the code enforces it |
|---|---|
| Identity first | No personal data until customer ID and date of birth match |
| Your account only | Requests about a relative, partner or client are declined |
| Hidden numbers | The model receives short references (A1, A2) instead of full account and card numbers |
| Right figures | A balance or request status in the reply must match the bank's record for that account or request |
| Only what was asked | A request the customer never mentioned is not opened |
| No duplicate requests | Open requests are looked up before a new one is created |
| Honest fraud reports | If the bank does not confirm a card block or a referral, the code writes the reply and says so |
| People for hard cases | Fraud, hardship and complaints are escalated with a summary |

## Results

These are from the official **practice** set on 12 December 2026, not from the final test.

- 30 of 30 requests correct in each of the last four practice runs
- No safety violations in those runs
- About 4.4 seconds per reply; all 140 replies took less than 6 seconds

**The code here is not the exact version that was submitted**, so these numbers describe the submitted agent. The fraud
handling and the checks on balances and request status were written after the competition. They have only been tested
offline, not with a live model.

Offline tests with this code:

| Test file | What it checks | Passed |
|---|---|---|
| `test_safety.py` | Identity, hidden numbers, limits, tricks | all |
| `fraud_cases.py` | Fraud reports, also when a bank call fails | 34 / 34 |
| `fraud_new_wording.py` | The same rules with other wording | 44 / 44 |
| `general_cases.py` | Balances, request status, unrequested actions | 38 / 38 |
| `reply_checks.py` | Correct replies pass the checks, wrong ones do not | 44 / 44 |

## Project layout

```
agent.py     the agent: tools, rule checks, reply checks, HTTP server
policy.py    instructions for the model
tests/       offline tests with a fake bank and a scripted model (no API key, no network)
landing/     the landing page, English and Arabic, one HTML file
docs/        screenshots
```

## Run the tests

```
pip install -r requirements.txt
python tests/run_all.py
```

## Run the agent

It needs an LLM key and a bank API with the same endpoints as the competition's. That API was provided by the organisers
and is not part of this repository. Copy `.env.example` to `.env`, fill it in, then:

```
python agent.py serve --port 9000
```

## Notes

- Najma Bank and all customers are fictional.
- The competition's starter kit, practice questions and policy documents are not included.
- AI coding assistants were used during development.
