# Platforms: a seed list

A starting point for `playbooks/05-platforms.md`, written in November 2026; it ages. Before recommending a platform, confirm it is alive and has recent vacancies for this role and market, then research what is missing for their country and field: local boards matter more than global ones almost everywhere. Nobody paid to be listed.

## Worldwide

| Platform | Good for | Notes |
|---|---|---|
| LinkedIn Jobs | Most professions, most countries | Also where recruiters search. One-click applications are crowded; applying on the company site and writing to a person works better |
| Indeed | Broad, strong outside tech | Country sites differ; use the local one |
| Glassdoor | Company reviews and pay reports alongside vacancies | Useful for research even when applying elsewhere |
| Google job search | Aggregates many boards | Search "role + city" and open the jobs panel |
| Company careers pages | The source of truth | Often show a vacancy before any board, and the real location rules |

## Remote work

| Platform | Notes |
|---|---|
| Remotive, We Work Remotely, Working Nomads, Remote OK, Himalayas, Jobicy | Remote-first. Check the allowed countries: many "remote" roles are US only |
| Wellfound | Startups, pay often stated |
| Arbeitnow | Europe-leaning, many roles with visa sponsorship flagged |
| Otta (Welcome to the Jungle) | Curated tech and startup roles, Europe and US |

Several of these publish a feed that `tools/scan.py` reads.

## Europe

| Where | Platforms |
|---|---|
| EU-wide | EURES (the EU's public job portal), EuroJobs, Welcome to the Jungle |
| Germany, Austria, Switzerland | StepStone, XING, Arbeitsagentur job board, jobs.ch, karriere.at |
| Netherlands | Nationale Vacaturebank, Intermediair, Undutchables (for non-Dutch speakers) |
| France | APEC (managers), France Travail, Welcome to the Jungle |
| Spain | InfoJobs, Tecnoempleo (tech) |
| Portugal | Net-Empregos, ITJobs (tech), Landing.jobs (tech) |
| Poland | Pracuj.pl, Just Join IT and No Fluff Jobs (tech, pay always stated), RocketJobs |
| Nordics | Jobindex (DK), Finn (NO), Arbetsförmedlingen Platsbanken (SE), Duunitori (FI), The Hub (startups) |
| UK, Ireland | Reed, Totaljobs, CV-Library, IrishJobs, Otta |
| Ukraine | Djinni and DOU (tech), Work.ua, robota.ua |
| Baltics | CV-Online, CVbankas, MeetFrank |
| Czechia, Slovakia, Romania | Jobs.cz, Profesia.sk, eJobs, BestJobs |

## North America

| Where | Platforms |
|---|---|
| US | LinkedIn, Indeed, ZipRecruiter, Dice (tech), Built In (tech, by city), USAJOBS (federal), Idealist (non-profit), Handshake (students and graduates) |
| Canada | Job Bank (government), Indeed, Eluta |

## Elsewhere

| Where | Platforms |
|---|---|
| Latin America | Computrabajo, Bumeran, Get on Board (tech), Catho and Vagas (Brazil) |
| India | Naukri, Instahyre, Cutshort, Hirist (tech) |
| Southeast Asia | JobStreet, Jobsdb, Glints, MyCareersFuture (Singapore) |
| Australia, New Zealand | SEEK, Trade Me Jobs |
| Middle East | Bayt, GulfTalent, Naukrigulf |
| Africa | Jobberman, BrighterMonday, Careers24, PNet |
| Japan, Korea | Daijob and GaijinPot (English speakers), Wantedly, Saramin, JobKorea |

## By field

| Field | Platforms |
|---|---|
| Software and data | Hacker News "Who is hiring" (monthly thread), Stack-specific communities, Otta, Wellfound, Built In |
| Design | Dribbble Jobs, Behance, Coroflot |
| Product and marketing | Mind the Product, Exit Five |
| Research and academia | jobs.ac.uk, Euraxess, HigherEdJobs, Academic Positions, Nature Careers |
| Healthcare | National health service portals, Health eCareers, Doximity (US physicians) |
| Non-profit and international bodies | Idealist, ReliefWeb, Devex, UN Careers, Impactpool |
| Freelance and contract | Upwork, Malt (Europe), Toptal, Contra, Freelancermap |
| Students and first jobs | University career portals, Handshake, graduate schemes on company sites |

## Places that are not job boards

Vacancies travel through these before they are posted, or instead: Slack and Discord groups for the field, Telegram channels in Eastern Europe, subreddits and local meetups; alumni networks of universities, bootcamps and former employers; specialist recruitment agencies; conferences; open-source projects and their sponsors. Find them by searching "[role] community [country or language]" and by asking where colleagues in their field talk.

## How the scanner can read a company's page

If a target company's careers page is hosted on one of these, add its short name to `my/search.json`:

| Hosted on | The address looks like | Short name |
|---|---|---|
| Greenhouse | `boards.greenhouse.io/acme` or `job-boards.greenhouse.io/acme` | `acme` |
| Lever | `jobs.lever.co/acme` | `acme` |
| Ashby | `jobs.ashbyhq.com/acme` | `acme` |
| SmartRecruiters | `jobs.smartrecruiters.com/Acme` | `Acme` |
| Recruitee | `acme.recruitee.com` | `acme` |

Other systems (Workday, Workable, Personio, Teamtailor, BambooHR and more) are read in the browser.

## What not to use

- Services that apply to hundreds of jobs automatically: they break most platforms' terms, send weak applications under the person's name and destroy the numbers the weekly review depends on.
- Anything that asks for the person's LinkedIn password or session.
- Paid "guaranteed interview" or "guaranteed placement" schemes.
