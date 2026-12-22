# Do the filters hide the right jobs?

The pipeline hides jobs a user can't get: the ad **needs Swedish**, **needs citizenship or a security check**, or is
**too senior** (3+ years). The rules are keyword rules in SQL ([swe_jobs.sql](../dbt/models/swe/swe_jobs.sql)).
This report tests them on 374 real JobTech ads for data roles, fetched on 2026-12-20.

**In short:** the first version missed most of these jobs. The rules now catch 80–100% of them, and almost never hide a
job by mistake.

![Jobs hidden, missed and hidden by mistake, first version and now](plots/before_and_now.png)

| Filter | Ads tested | Precision (95% interval) | Recall (95% interval) | F1, rules | F1, best decision tree |
|---|---|---|---|---|---|
| Needs Swedish | 374 | 0.98 (0.94–1.00) | 0.94 (0.88–0.97) | 0.96 | 0.96 |
| Needs citizenship or a security check | 351 | 0.95 (0.75–0.99) | 1.00 (0.82–1.00) | 0.97 | 0.97 |
| Too senior | 120 (random sample) | 1.00 (0.94–1.00) | 0.80 (0.70–0.87) | 0.89 | 0.91 |

- **Precision:** of the jobs hidden, how many should be. A low value means a user loses jobs they could get.
- **Recall:** of the jobs to hide, how many are. A low value means a user gets jobs they can't take.

## What each rule adds

The rules were added one at a time, and scored after each step.

![Precision and recall after each rule](plots/rule_by_rule.png)

- **Swedish:** "need" words (*flytande*, *fluent*, *i tal och skrift*) find nearly every job, but also hide 42 by mistake.
  Reading the headings fixes that: under *Meriterande* or *Nice to have*, Swedish is only a plus.
- **Citizenship:** the key is what to ignore. Many ads only say a security check *may* happen. Skipping those sentences
  cuts the mistakes from 41 to 1.
- **Seniority:** the years in the text matter most, then phrases such as *proven track record* and *några års erfarenhet*.
  The special cases I expected to matter, such as "up to 5 years", changed nothing in the sample.

## Which question to ask first

Information gain shows how much one yes/no question tells about the answer. It is how a decision tree picks its first
question. Compare the bars within one filter.

![The four most useful questions for each filter](plots/first_question.png)

**The best question is never a single word. It is a word in its context:** a need word that isn't called a plus, or a
citizenship word without a "maybe".

A decision tree learned from the same signals (5-fold cross-validation) doesn't beat the rules for the first two filters.
It does slightly better on seniority, but it hides about 3 of the 40 jobs that aren't too senior, and the rules hide none.
So the readable rules stay.

## What is still wrong

- **Swedish, 8 missed:** 4 ads list hard requirements under a *Meriterande* heading, and 3 never say it in words a rule can catch.
- **Seniority, 16 missed:** 7 are postdoc and researcher jobs, shown on purpose because some users want research. The other 9 are vague
  about experience.

## How far to trust this

- **One labeller.** An AI assistant (Claude) labelled the ads and also helped write the rules, so the labels may lean
  towards the rules. A second, human labeller is the next step.
- **No separate test set.** The rules were improved on these same ads. The next step is to freeze them and score a new week of ads.
- **Citizenship** leaves out 23 ads from employers on a fixed list. Those are always hidden, so there is nothing to test.

The raw ads contain recruiters' contact details, so the data and the notebooks are not in this repo.
