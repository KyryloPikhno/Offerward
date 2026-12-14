# 01. CV review

Alone or as a stage of the search. The result is a CV that a recruiter understands in ten seconds, that software parses without losing anything, and where every line is true, in the shape of `reference/cv-standard.md`.

Do not open with questions. The title line and the latest job give the role and level, the location line gives the market, and the LinkedIn headline, if you have it, confirms them. Ask first only if the documents point nowhere, such as a career change the CV does not show yet. If the CV links to LinkedIn and you have a browser, read the profile too: it often answers what the CV leaves out. What they wrote about themselves is their claim: use it, do not cross-examine it.

## 1. Read it the way it will be read

Extract the text as a machine would: `pdftotext file.pdf -`, or your own file reader; without either, ask them to copy all the text from the PDF and paste it. `pdfinfo -url file.pdf` shows where links hidden behind words point. Scrambled order, mixed columns or symbols in place of letters are the first finding. Then read the first third of page one for ten seconds and note what you learned: the role, the level, the strongest proof.

## 2. What the market asks for

Read five to ten current vacancies for the target role and market. Count the title wordings, required skills and repeated phrases, and write the top 20 terms to `my/cv/keywords.md` with their counts and whether the CV has each. A missing term goes in only where their documents show that experience; otherwise it is a gap in the saved review. A gap that most vacancies share gets one short course or project to close it, which then goes under Courses.

## 3. Score it

Find the major and minor problems from `reference/cv-standard.md`, each with the line that shows it, and score by its rule. Check the photo too: whether this market expects one, and whether it works.

## 4. Duties into results

Rewrite duties as results, using only what their documents say, in plain words: what they built, started, owned or changed (built the service from scratch, the only engineer on the team, set up the release process, brought in code review). A number only when they already have one. Never ask for numbers or details to make a line stronger. Never turn "used X" into "built X", or a team result into a personal one.

## 5. The report

In the shape and tone of `reference/review-style.md`: one line on the role, level and market you reviewed it for, so they can correct it; the score and what took the points; the ten-second test; what works; the changes, major first, with the text before and after; the score after them. If the CV and the profile disagree on a title or date in a way a recruiter would notice, that is one of the changes: use the more official or more recent version and say which.

Save to `my/cv/review-YYYY-MM-DD.md` the same, plus the quoted lines behind the score and the keyword table. After a standalone review, add one last line: if they are looking for a job, you can run the whole search with them (`job-start`).

## 6. Rewrite

Write the improved CV to `my/cv/master.md`, the single source for every version and form answer, in the standard's shape. Start from their CV: keep its structure and their wording wherever it works, apply the changes from your report and nothing else. Cuts are suggestions until they agree. Explain a gap or a very short job in one honest line.

Before you show it, compare every employer, title and date with their original, line by line. Each difference must be a change from your report or a suffix dropped from a company name; put anything else back. If a line may surprise them, quote where it came from in their file.

## 7. Versions

Once the lanes are agreed in `my/strategy.md` (stage 4), make one version per lane, two or three in all, as `my/cv/<lane>.md`: its own headline, summary, skills line, and order and choice of lines under each job, with identical facts. For one important vacancy, change only the headline and summary to mirror its wording.

## 8. Export and check

Keep their design. If their file passed step 1, the corrected CV keeps its look: make the changes in their own file if they sent one you can edit (Word, Google Docs, OpenDocument), with a document skill if you have one; if they sent only a PDF, give each change ready to paste into their file, section by section, and they export it. Never swap their colours, fonts or template for yours without asking.

Use the clean one-column layout when theirs failed step 1 (columns, tables, text in images, scrambled order), when they have no file they can edit, or when they ask for it. Make it in three colour variants and let them pick: their own colour (from the page; navy if their CV has none), and two calm alternatives such as dark green `#2f5d50`, navy `#1f3a5f` or graphite `#333333`, all in the font of their body text, not of the headings: `pdffonts file.pdf` lists the fonts, and `pdftohtml -xml -i -stdout file.pdf` shows the font and colour of every line. For each variant run `python3 tools/cv.py my/cv/<lane>.md --pdf --accent "<colour>" --font "<font>" --out my/cv/<lane>/<variant>/Firstname_Lastname_CV.html`, with their name: each PDF keeps the name recruiters expect. Say in one line that the look changed and why. When their own design was kept, offer the variants once, as an option.

Two pages are fine. Never shrink text, margins or spacing, or cut content, to fit one page.

Either way, repeat step 1 on the final PDF before you send it to them.

## Never

Invented employers, titles, dates, degrees or numbers; questions for numbers or metrics; skills they cannot demonstrate; hidden text, keyword lists copied from vacancies or instructions aimed at AI screeners; photos, icons, tables, columns, skill bars or charts in the file sent to application systems.

Update `my/state.md`: stage 1 done, with the versions. Next: `playbooks/02-linkedin-review.md`.
