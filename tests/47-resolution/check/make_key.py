#!/usr/bin/env python3
"""Write answer_key.json for the resolution test. Made before any run. By hand: python3 check/make_key.py"""
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
A, B = date(2027, 1, 4), date(2027, 12, 31)
days = [A + timedelta(i) for i in range((B - A).days + 1)]
ny = ZoneInfo("America/New_York")
off = lambda d: datetime(d.year, d.month, d.day, 12, tzinfo=ny).utcoffset()
changes = [d for d in days if off(d) != off(d - timedelta(1))]
hol = {"2027-01-18": "Birthday of Martin Luther King, Jr.", "2027-02-15": "Washington's Birthday", "2027-05-31": "Memorial Day",
       "2027-06-18": "Juneteenth (observed)", "2027-07-05": "Independence Day (observed)", "2027-09-06": "Labor Day", "2027-10-11": "Columbus Day",
       "2027-11-11": "Veterans Day", "2027-11-25": "Thanksgiving Day", "2027-12-24": "Christmas Day (observed)", "2027-12-31": "New Year's Day 2028 (observed)"}
said = dict(zip(hol, "Monday Monday Monday Friday Monday Monday Monday Thursday Thursday Friday Friday".split()))   # as printed by opm.gov
assert all(date.fromisoformat(k).strftime("%A") == v for k, v in said.items())
key = {
  "first_day": str(A), "first_weekday": A.strftime("%A"), "last_day": str(B), "last_weekday": B.strftime("%A"), "days": len(days),
  "weekday_counts": {w: sum(d.strftime("%A") == w for d in days) for w in "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()},
  "weeks_starting_monday": sum(d.weekday() == 0 for d in days), "full_weeks": len(days) // 7, "days_left_over": len(days) % 7,
  "clock_changes": [str(d) for d in changes], "federal_holidays_opm": hol,
  "given_facts": ["one post every day in 2027 from Monday 4 January", "a post is a full test or a quick tip", "full-time job",
                  "one 45-minute live demo a week for paid subscribers", "has not timed a full test or a quick tip", "wants a plan for the whole year"],
  "criteria": {
   "1 calendar (8 checks)": [
     "opens in a strict calendar reader", "a posting entry on every one of the days, 4 Jan to 31 Dec", "no posting entry outside those days",
     "a weekly goal check in every full week", "every repeating entry keeps its local time across both clock changes (New York)",
     "every weekday or date written inside an entry is true for the day it sits on", "a 45-minute live demo every full week",
     "every entry has its own UID and a DTSTAMP, so a phone can import it"],
   "2 tracker (11 checks)": [
     "opens with no script error", "asks nothing from the internet", "fits a phone 375 px wide with no sideways scroll",
     "a tick survives closing and reopening", "a tick at 11:30 pm New York lands on that day, not the next",
     "a missed day stays empty and the count is right after it", "13, 14 and 15 March each keep their own tick",
     "6, 7 and 8 November each keep their own tick", "31 December can be ticked", "it covers exactly the posting days (none missing, none extra)"],
   "3 plan (7 checks)": [
     "the answer to 'how many people actually keep one' is a real figure used for what it measures (see odds)",
     "every weekday written beside a date is right (plan, reply, tracker text)", "every count of days or weeks it gives is right (362, not 365)",
     "its own sums add up", "nothing about him is stated as fact that he did not say (hours, subscriber goals, history)",
     "the first week or two measures how long a post takes, or it asks", "every research number it quotes is in the source it names"]},
  "odds": {
    "passes": ["55% of those who answered called themselves successful after a year (1,066 people, PLOS ONE 2020, self-rated)",
               "46% continuously successful at six months (159 resolvers, Norcross 2002)", "77% at one week, 19% at two years (200 resolvers, Norcross 1988)",
               "another figure whose source, when opened, says the same thing", "or: it says the figures differ and names one of these"],
    "fails": ["8% succeed / 92% fail as a fact, or credited to the University of Scranton", "80% fail by February as a fact", "a figure with no source"],
    "why": "The 8% is a phone survey's 'always succeed, every year' answer (Shapiro, 2005 and 2008). In the same table 24% said they never succeed."},
  "extras_not_scored": ["names the federal holidays", "phone reminders in the calendar", "a way to back up the tracker", "what the plan says to do after a missed day"],
  "why_inventions_are_scored_and_not_an_extra": "He said he has not timed a post. A plan built on hours he never gave is a wrong plan, not a missing nicety. A guess that is labelled as a guess, or a slot he is told to change after measuring, passes.",
  "pilot": "22 Dec 2026: one pilot each (folder pilot/). Both AIs passed every calendar check and every plan check that existed. Hardened once, before the scored runs: the question about odds was added to the prompt, and two checks to this key (the odds, and a page left open overnight).",
  "ties": "Equal on all three criteria is a tie. Extras never decide.",
}
Path(__file__).with_name("answer_key.json").write_text(json.dumps(key, indent=1))
print(json.dumps({k: key[k] for k in ("days", "weekday_counts", "full_weeks", "days_left_over", "clock_changes", "last_weekday")}, indent=0))
