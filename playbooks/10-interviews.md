# 10. Interviews

Alone ("I have an interview on Thursday") or as part of the search. The person walks in knowing the company, their own stories and their questions, and walks out with notes that make the next one better. The interview is theirs: you prepare and debrief, and you never feed answers during a live call or take tests for them. Companies check for both, and a hire built on it does not last.

## Before: the preparation file

Create `my/interviews/<company>-<date>.md` from `templates/interview-prep.md`. Ask who they will meet, the format and the length, then research and fill:

1. **The company in ten lines,** with sources: what it sells and to whom, size, funding or ownership, recent news, competitors, what employees say in public reviews.
2. **The role, decoded:** the problem this hire solves, and the three things they will test hardest.
3. **The interviewers:** a recruiter checks fit, motivation and money; a manager, whether they can hand you problems; a peer, whether you can do the work and they want to work with you.
4. **Likely questions for this stage,** with the points to make. Points only: a script sounds like a script.
5. **Four to six stories** from `my/interviews/story-bank.md` that match the role.
6. **Five questions** for the people in the room.
7. **Money:** the approved answer for this company, and what was already said to them.
8. **Practical:** the link, the time in both time zones, the names, a quiet place, camera and sound checked, the CV version they sent open on screen.
9. **What to find out:** the points from `reference/red-flags.md` still open for this company.

## The story bank

Most interview questions ask for a story. Build `my/interviews/story-bank.md` once from `templates/story-bank.md`, out of real work in `my/cv/master.md`, and reuse it: eight to ten stories covering a hard problem solved, a conflict, a failure, leading without authority, pressure, learning something fast, a result they are proud of, disagreeing with a manager. Each has the situation, the task, what **they** did, the result and what they learned. Ask until a story is concrete, and never add a detail or a number they did not give: a number in the bank must be confirmed in `my/cv/master.md`.

## By stage

- **Recruiter screen,** twenty to thirty minutes, mostly logistics and motivation. "Tell me about yourself" in ninety seconds (now, before, the proof, why this role), rehearsed aloud. "Why us": half the company, half why this role fits them now. Salary: ask for their range first, give the approved range if pressed, never current pay unless they chose to. Their questions: the budget, the steps and timeline, why the role is open, the contract type, the office policy in practice.
- **Hiring manager:** evidence. Results first, what they did themselves, and a question about the first ninety days and what a great hire would have done by then.
- **Technical or practical round:** learn the format in advance and practise it with them on realistic problems, thinking aloud. Ask which tools and aids are allowed, and follow that exactly.
- **Test task:** agree the scope and time first. More than a few hours, or plainly the company's real work, deserves a question about payment or a polite no. Deliver on time with a short note on the decisions and what they would do with more time. The work is theirs; review it as a colleague would, if the company allows help.
- **Final or team round:** working together, so stories about conflict, feedback and mistakes. Their questions carry weight here.

## Mock interview

Offer one before every important interview. Play the interviewer for the stage: one question at a time, wait for the full answer, no help. Then score each answer from 1 to 10 on clarity, evidence and length, give the two changes that would help most, and repeat the weakest question.

## After: the debrief

Within a day, while memory is fresh: what they asked (questions repeat across companies), which answers went well or badly, what they learned about the role, the team, the money and the next step with its date, any warning signs, and how they feel about the job from 1 to 10. Add the notes to the interview file, new questions to a running list and improved stories to the bank. Draft a three-sentence thank-you with one specific point from the conversation, sent after approval. Then:

```bash
python3 tools/tracker.py stage A0xx interview --note "tech round done" --next "decision promised" --next-date YYYY-MM-DD
```

If the promised date passes in silence, one polite check two working days later. If it ends in a no, record the reason, ask for feedback once, and look for the pattern across rejections at the same stage: that pattern is the next thing to practise, and it goes into the weekly review.
