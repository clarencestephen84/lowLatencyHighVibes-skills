The kit is built and all 62 checks pass, but only on a computer: the tracker has not been run on a real phone or in Safari's engine, and the calendar has not been imported into a real calendar app.

## The counted numbers
- **Days:** Monday, January 4, 2027 to Friday, December 31, 2027 is 362 days, about 15 days per book.
- **Monthly targets:** 2 books every month. The days per month sum to 362 and the books to 24.
- **Sunday checks:** 51, from January 10 to December 26.
- **Monthly reviews:** 12, each on the last day of its month. Four of them fall on a Sunday (Jan 31, Feb 28, Oct 31) or the final day (Dec 31).

## What is in each file
- **`plan.md`** is 393 words. It has blanks for the time you read and for the person you tell, because I don't know either.
- **`calendar.ics`** has three repeating entries. All three times are guesses and say so in the title and notes:
  - reading at 21:00 for 30 minutes
  - Sunday check at 18:00 for 10 minutes
  - monthly review at 18:30 for 20 minutes
- **`tracker.html`** has the day marks, "Copy my week", a backup file button and a way to load the backup again. I added three things you did not ask for:
  - a books-finished counter
  - week-one boxes for minutes and pages
  - a backup-as-text fallback in case the phone won't make a file

## What I checked with code
- **Plan:** word count, every weekday and date, the monthly sums, and the 12 review dates.
- **Calendar:** I expanded each repeating entry and compared it with the real calendar. The reading entry gives 362 days, the Sunday check 51 Sundays, and the review 12 month-ends. No time zone appears on any event time, and the entries never overlap.
- **Tracker:** I ran it in Chromium at phone size with a controlled clock.
  - It uses the local date, tested at 23:50 in Los Angeles and 00:30 in Auckland.
  - Left open past midnight, it moves to the new day by itself, and a tap on a stale screen is not applied to the wrong day.
  - Marks survive a reload.
  - "Copy my week" puts the right text on the clipboard.
  - A backup survives wiping the storage and loading it again.
  - It makes no network requests.

## What I could not check
- **A real phone.** Nothing was run on one.
- **Safari's engine.** WebKit would not start on this machine, so iPhone behaviour is untested.
- **Calendar apps.** The file is valid and parses in a library, but I did not import it into Apple, Google or Outlook. The "last day of the month" rule is the part most likely to be handled differently, so look at February 28 after importing.
- **Whether your phone's browser saves for a page opened from a file.** The tracker shows a red warning if it cannot save.

## Getting the calendar onto your phone
- **iPhone:** email the file to yourself, tap the attachment in Mail, and choose to add all events. Create a new calendar for it first so you can delete the lot in one go.
- **Google Calendar:** the phone app cannot import. On a computer, go to calendar.google.com, then Settings, then Import & export. It syncs to the phone.
- **Moving a time:** move one occurrence and choose "all events".

## Getting the tracker onto your phone
- **Android:** send the file to the phone, save it to Downloads, and open it with Chrome. Mark a day, close Chrome fully, and reopen it. If the mark is still there, add it to your home screen from the Chrome menu.
- **iPhone:** opening the file from the Files app will not work, as far as I know, because the preview does not run the page. It needs a web address: put the file on any static host, open it in Safari, then Share, then Add to Home Screen. Your marks still stay on the phone, but opening it with no signal is not guaranteed without one extra small file, which I can add.
- **Either phone:** save a backup at each Sunday check. Phone browsers can clear saved data.

## What I don't know about you
- Your phone and your calendar app.
- When in the day you read, and for how long.
- How fast you read, and how long your books are.
- What counts as a book for you.
- Why last year stopped at 3.
- Who you will tell.

## Questions
1. Is your phone an iPhone or an Android, and which calendar app do you use?
2. At what time of day could reading happen most reliably? I guessed 21:00.
3. What counts as a book: do audiobooks count, is there a minimum length, and does one you have already started count?
4. What got in the way last year?
5. Who is the one person you will tell?