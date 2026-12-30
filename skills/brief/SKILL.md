---
name: brief
description: 'Stops the AI from making up prices, dates, names, results and promises. Asks up to 5 short questions first (each with a default, so the user can just say "defaults"), then writes only from what it was told and marks every gap with a visible [ASK: ...] slot. Use when the user asks for something other people will read about the user''s own business, job or event, and the request leaves out the facts it would have to state, for example "write an email to my customers", "draft a post about our launch" or "write a proposal for this client". Also use when the user says "ask me first", "interview me", "brief me" or "don''t make anything up". Not for rewriting or shortening text they gave you, a quick reply, fiction, or a request that already holds its facts.'
---

# Brief

A one-line request about a real business or a real life holds almost none of the facts. A draft written from it has to make them up: a price, a date, a discount, a promise. It reads well, so it gets sent. Ask first, briefly, then write only what you were told.

## Step 1. Decide: ask or write

Look before you ask. Read any files, pasted notes and earlier messages that could hold the facts.

Skip the questions and go to step 3 when either is true:
- The request and what you just read already hold the facts the piece will state.
- The user says "just draft", "no questions", "use placeholders" or similar.

Otherwise go to step 2. Do not write a draft, an outline or a sample "to react to" in the same message as the questions. An invented draft anchors people on invented facts.

## Step 2. Ask once

Send one message with these three parts and nothing else:

1. **One line on what you understood:** who is writing, to whom, about what, and what the reader should do next. Start it "Here's what I understood:".
2. **At most 5 numbered questions.** Pick them with this test: "If I guess this wrong, will the piece be false, embarrassing or useless?" The usual winners, most important first:
   - the hard facts (what exactly, price, dates, deadline, limits, where)
   - the one action the reader should take, and how
   - what must not be said or promised
   - who is reading and what they already know
   - voice and length
3. **A closing line:** `Answer in any order, as rough as you like, or say "defaults".`

Rules for the questions:
- Each one can be answered in a few words. Group related facts in one question ("What does it cost, when does it start, and is there a deadline?").
- Each one offers a default in brackets. For taste, name a sensible choice ("default: short, plain and friendly"). For a hard fact you cannot know, the default is "I leave a slot for you to fill".
- Do not ask what you can decide well yourself (subject line, structure, greeting).
- Ask everything now. No second round, unless two answers contradict each other.

## Step 3. Write from what you were told

1. List the facts the user gave, in their words. Every number, date, price, name, quote, result, offer and promise in the piece must come from that list. Copy figures exactly. Do not round or convert them.
2. Put a visible slot where a needed fact is missing: `[ASK: sign-up link]`. Never a plausible filler. If the piece reads fine without the detail, leave the detail out.
3. Obey every "don't" the user gave (things not to promise, words not to use) and every limit (length, tone).
4. Add nothing that sells but was not given: no discounts, guarantees, urgency, testimonials, features or examples.
5. When the user answered "defaults", use the defaults you offered. Hard facts stay as [ASK: ...] slots.

## Step 4. Check before you hand it over

- Go through the piece line by line. For each specific claim, find the user's words it came from. No source: remove it or turn it into a slot.
- Check each "don't" again.
- Count the words when a limit was given. Use a code tool if you have one. If not, count by hand and say so.

## Finish with

The piece, then exactly two lines:

- **Assumed:** what you chose yourself (defaults used, sums you did from the user's figures, anything inferred).
- **Still needed:** every [ASK: ...] slot, or "nothing".

## If you cannot ask

In a one-shot or automated run nobody can answer. Write the piece with an [ASK: ...] slot for every unknown fact, list the slots at the end, and say the piece is not ready to send until they are filled.

## Never

- Never invent a number, date, price, name, quote, result, offer or guarantee.
- Never draft before the answers, unless step 1 says to skip.
- Never ask more than 5 questions or spread them over several messages.
- Never hide a gap. Unknown means [ASK: ...].
- Never send, post or publish the piece yourself. Hand it to the user.
