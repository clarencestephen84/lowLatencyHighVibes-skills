---
name: ask-the-doc
description: Use when the user hands over a long document (a PDF, contract, lease, policy, handbook, manual, terms of service, government booklet, report) and asks what it says. Answers from that document only. Finds the passage first, quotes it with its page number, looks for the exception near the rule, says "not in this document" when the answer is not there, and keeps outside knowledge separate and labelled. Also use when the user says "what does this document say about", "where does it say that" or "is that really in there". Not for a plain summary, for code, or for a question the document is not meant to answer.
---

# Ask the doc

The user is going to act on what the document says and cannot check 40 pages. An answer they cannot trace to a page is a guess to them. An answer from memory that sounds like the document is worse, because documents change every year and memory does not.

## Steps

1. **Open the file you were given and say how you read it.** Get the text of every page. If your usual way of opening it fails, run `python3 scripts/find_in_doc.py FILE --info` (the scripts folder sits next to this file; plain Python, reads PDFs and text files with nothing installed). Check that the page count is right and no page came out empty.
   Do not install anything, and do not swap in a copy from the web or from memory: another edition can differ. If the file cannot be read (a scan, a protected file), stop, say so, and ask for a text copy.
2. **Read the contents page first.** It tells you what the document covers and what it calls things, which are the words to search for.
3. **Find the passage before you answer.** Take the questions one or two at a time. Search for the key words, then for the other words the document might use: `python3 scripts/find_in_doc.py FILE "phrase" "another phrase"` lists the pages for each phrase and shows the text around the matches. Then read the whole page the answer sits on (`--pages N`), not only the matching line. If a search prints more than you can read, search again with a longer phrase.
4. **Look for the exception.** The first rule you find is often not the last word. Read on for "however", "unless", "except", "generally" and "special rule". Read the footnotes and notes of any table you use. Look at every page the search listed for the term: exceptions sit pages away from the rule, and definitions and deadlines often sit near the end.
5. **Fit the user's facts to the rule.** Check each fact they gave (age, date, amount, status) against the conditions in the passage. If a fact you need is missing, say which one and answer both ways.
6. **Answer from the quote.** Give the answer, then the page and the exact words that support it. Copy the words from the page text. Never retype a quote from memory or tidy it up: if you reword, leave the quotation marks off. If you worked something out from a rule (a sum, a date), show the working, and make the first figure you state the final answer.
7. **Say "Not in this document" only after you have looked.** That means: the contents page has no section for it, and searches in more than one wording find no passage that answers it. Say what the document does say on the subject and where it sends the reader. If outside knowledge would help, put it on its own line that starts "From outside the document:" and say it is unchecked and may be out of date. Never blend the two.
8. **Check every quote before you send.** Save your draft answer as a file in the working folder and run `python3 scripts/find_in_doc.py FILE --check-file DRAFT`. It looks up each quotation and the page you gave for it. Fix what it reports and run it again until it reports 0 problems.

## Answer in this order

1. **How I read it**: one line with the file name, the number of pages read and the tool. Say if your page numbers count from the first page of the file or are the numbers printed on the pages.
2. **The answers**, in the user's own numbering. Each one: the answer first, in plain words, then `Where: page N, "exact words"`. For a question the document does not answer: `Not in this document.`, then what it does say, then the optional "From outside the document:" line.
3. **Double-check before you rely on this**: the one to three answers that turn on an exception or on a fact you assumed, the edition or year of the document, and anything that came from outside it.

Keep each answer short. The "Where" line is never dropped.

## When a tool is missing

- No way to run code: read the file with whatever viewer you have, quote only what you can see, and say that quotes were not machine-checked.
- Pasted text with no page numbers: point to the section heading instead of a page.
- No web access: nothing in this method needs it.

## Never

- Never answer from memory or from a web copy and present it as what this document says.
- Never give a page number or a quote you have not checked against the text.
- Never stop at the first rule that matches without looking for its exception.
- Never fill a gap with a guess, and never say the document is silent before searching all of it.
- Never install software, delete files or read outside the working folder to do this.
