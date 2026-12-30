---
name: plain
description: Use when the user wants stiff, legal, official or corporate writing rewritten so an ordinary reader understands it on first read, without changing what it says. Covers notices, letters, policies, terms, contracts, forms, benefit or billing letters and HR or tenant announcements. Lists every fact first, rewrites for one named reader at a stated reading level, keeps every number, date, condition and exception, adds nothing, then checks the rewrite against the fact list and measures readability before and after. Also use when the user says "put this in plain English", "translate this legalese" or "will a customer understand this". Not for code, formulas, or explaining a subject.
---

# Plain

A plain rewrite fails in two ways. It stays hard to read, or it reads well and quietly says something else: a deadline counted from the wrong day, an exception left out, a kind sentence the sender never wrote. Guard against both.

## Steps

1. **List the facts before you write.** Read the whole source. Number each fact on its own line:
   - who must do what
   - how much (every amount)
   - by when, and counted from what ("within 21 days after the invoice date" is two facts: 21 days, and the invoice date)
   - unless what: every condition, exception and "provided that", and who it applies to
   - what happens if not (fee, penalty, loss of a right)
   - how to get in touch (address, hours, phone, email, reference, form name)

   Keep the list. You hand it back at the end.
2. **Name one reader and a reading level.** For example "a customer reading on a phone, US grade 8". Use grade 8 unless the user gives another. Say both in your reply.
3. **Put first what the reader must do, and by when.** Then what is changing. Then each exception under its own plain label ("If you ...") so the people it covers can find it. Then penalties. Then contact details.
4. **Write one idea per sentence.** Aim for under 20 words. Use "you" and "we", active verbs and everyday words: "under" for "pursuant to", "must" or "will" for "shall", "before" for "prior to", "pay" for "remit", "treated as" for "deemed". Replace each label the source defines with the thing itself: the date, not "the Commencement Date"; "you", not "the Policyholder". Write each number once, as a figure: "10 days", not "ten (10) days". Explain a term once if the reader must keep it (a form name, a program name).
5. **Keep every fact exactly.**
   - Copy the value of every number, date, amount, name, address, reference and form name. Do not round.
   - Keep the small words that carry the rule: "at least", "on or before", "or older", "in full", "in writing", "working days", "unless and until". "7 working days" is not "7 days". "On or before June 3" is not "before June 3". "Aged 18 or over" is not "over 18".
   - Keep a deadline tied to the same starting point as the source. You may add the calendar date beside it only if you work it out with code or count it on a calendar, and you say in your reply that you added it. Never replace the source wording with your date.
   - Keep an exception even if it covers few readers. For them it is the whole message.
6. **Add nothing.** No greeting, apology, reassurance, reason, advice, example or sign-off that is not in the source. If the source is unclear or contradicts itself, keep its wording and report it. Do not pick a reading.
7. **Check the rewrite against the fact list.** Go down the list. For each fact, find the sentence that carries it and mark it kept, changed or missing. Fix every one that is not kept.
8. **Measure.** Run `python3 scripts/readability.py --facts SOURCE REWRITE --grade 8` (the script sits next to this file). It prints grade level, sentence length, long sentences, passive voice and stock phrases before and after, plus every number, date and amount in the source that is missing from the rewrite and every one that is new. Then:
   - restore anything missing, and account for anything new
   - split sentences over 25 words unless splitting would break a condition away from its rule
   - remove stock phrases, and dashes used as pauses
   - run it again after each fix, until nothing is missing and no long sentence is left without a reason. Report the last run.

## What to hand back

The rewrite is the document and nothing else: no "Here is the rewrite" at the top, no offer at the bottom. Save it under the name the user asked for, as a new file. Leave the source file untouched. In a plain text file use no markdown symbols and do not break lines in the middle of a paragraph.

In your reply, keep to these four short parts:

1. **Reader and level**: who you wrote for and the target grade.
2. **Before and after**: grade level, average sentence length and share of long sentences, from the script.
3. **Fact check**: your numbered fact list, a few words per fact, each marked kept, or changed with the reason. End with "N of N facts kept". Give the script's count of figures missing and new on its own line. It is not the fact count.
4. **Could not be kept simple**: each fact that had to stay in technical wording and why, anything you added (such as a worked-out date), and anything in the source the sender should fix first (an unclear rule, a deadline that falls on a day the office is closed). Write "Nothing" when that is true.

## If you cannot run code

Do steps 1 to 7 the same way. For step 8, count by hand: the words in your three longest sentences, and every number and date in the source ticked off against the rewrite. Say the figures are "not machine-measured".

## Never

- Never change, round or drop a number, date, amount, name or deadline.
- Never drop or soften a condition, an exception or a penalty.
- Never add anything the source does not say, however helpful or polite.
- Never settle an unclear point yourself, and never say what the law requires.
- Never edit, overwrite or delete the source file.
