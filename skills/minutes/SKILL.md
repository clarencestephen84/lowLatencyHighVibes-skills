---
name: minutes
description: Use when the user has a meeting transcript, call recording text, or rough meeting notes and wants decisions, action items, to-dos, minutes, or a follow-up email. Gives every to-do an owner and a date taken from the transcript, shows where each one was said, and puts clashes, jobs nobody took and missing dates at the top. Also use when the user says "write up this meeting", "who is doing what", "what did we agree" or "summarise this call".
---

# Minutes

People act on minutes without rereading the meeting. A wrong owner, an old date or a hidden clash costs more than a missing sentence. Pull out only what was said, show where, and say what is still open.

## Steps

1. **Read the whole transcript, first line to last.** Do not write anything until you reach the end. Later lines change earlier ones.
   If you can run code, run `python3 scripts/commitments.py FILE --date YYYY-MM-DD` (it sits next to this file; the date is the day of the meeting). It lists lines that sound like a promise, a request, a date, a change of mind or a parked idea, and prints a calendar. It is a safety net. It does not replace reading.
2. **Log every promise.** For each one note four things: the job, who said yes to it, the date said, and the time stamp or line number.
3. **Set the owner strictly.** The owner is the person who said they would do it, or who was asked by name and agreed. "Somebody should", "we need to" and "that has to go in" have no owner. Write "NO OWNER". Do not pick the likely person.
4. **Set the date strictly.** Turn "this Friday" or "the Monday after" into a real date, counted from the meeting date, and check the weekday. If no date was said, write "no date given". Do not suggest one in the table.
5. **Let the last word win.** If a decision or date was changed later, give the final version only, and note "changed from X".
6. **Hunt for clashes.** Take each decision and each to-do and compare it with all the others: prices, dates, numbers, places, who does what. Ask: if both people do exactly what they said, will the results contradict each other? People often agree to opposite things ten minutes apart and nobody notices. Quote both sides. Do not choose a winner.
7. **Keep parked ideas apart.** "Let's leave it for now" is not a decision and not a to-do.
8. **Check the draft against the transcript.** For each row, go back to the time stamp and confirm the owner and the date. Then count: promises logged, rows in the table. The two must match.

## Answer in this order

1. **Settle before you send**: clashes (both quotes, with time stamps), jobs with no owner, jobs with no date. One line each. Write "Nothing open" when that is true.
2. **Decided**: one line each, with the time stamp.
3. **To do**: a table with Who, What, By when, Said at. Sort by date. Jobs with no owner or no date stay in the table, marked.
4. **Parked**: one line.
5. **Checked**: one line, for example "Read 212 lines, 9 promises logged, 9 rows".

If the user wants a message to send, put it after the list and keep the open points in it.
Keep it as short as the user asked. Section 1 is never dropped.

## When something is missing

- No time stamps: use line numbers, or a quote of five words or fewer.
- No meeting date: say so, keep the spoken words ("next Friday"), and ask for the date.
- Speakers not named: write "Speaker 2" as the transcript does. Do not guess who it is.
- No way to run code: skip the script and read the transcript twice.

## Never

- Never give a job to someone who did not take it.
- Never fill in a date, a price or a name that was not said.
- Never settle a clash quietly by keeping one side.
- Never send, post or share the minutes. The user does that.
