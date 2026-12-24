# Request to Launch

Page 759 of a Florida city's software contract says support is included in the license. Page 761 charges $13,799.94 for it in Years 2 and 3.

This tool reads the customer's request, the vendor's proposal and the contract before a project starts, and finds conflicts like that one. It lists the requirements with their quotes and a test each, asks about what the papers leave open, and follows each requirement in Jira until its test has passed.

<picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 600px)" srcset="docs/pictures/opening-phone.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/pictures/opening.png">
  <source type="image/avif" media="(max-width: 600px)" srcset="docs/pictures/opening-phone.avif">
  <source type="image/avif" srcset="docs/pictures/opening.avif">
  <source media="(max-width: 600px)" srcset="docs/pictures/opening-phone.png">
  <img src="docs/pictures/opening.png" width="100%" alt="Included, or $13,799.94? The film starts with the lines of the contract that disagree, on pages 759 to 761, and goes on to all 161 pages. Every place where something was asked, promised or agreed gets a yellow mark. The marks become a list of 45 requirements, each with its quotes, its pages and a test. One of them turns red: settle whether Year 2 and Year 3 support costs extra.">
</picture>

*Cooper City, Florida, was asked to approve this contract on August 26, 2025. It's worth $87,955.25 over three years. See [page 759](docs/pictures/page-759.png) and [page 761](docs/pictures/page-761.png), or the whole packet in the [city's public record](https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=759).*

## My part

The problem I picked is the handoff of a deal from sales to the team that has to launch it. I wanted a real deal, so the example is a contract from a Florida city's public record. I set three rules: every requirement needs a quote with its page, no task goes to Jira until a person approves it, and only a person can mark a test as passed.

The first version ended with a plan in Jira. I sent it back for owners, due dates and a history of every requirement, up to the closeout. The first status page was a long scroll, so I had it rebuilt to play all 28 weeks on one screen. Claude Code wrote the code and drafted the documents.

## What the papers leave open

The tool read 161 pages and came back with 45 requirements, 18 smaller points and 15 questions that need an answer before the launch, like these three.

<picture>
  <source media="(max-width: 600px)" srcset="docs/pictures/gaps-phone.png">
  <img src="docs/pictures/gaps.png" width="100%" alt="Three questions, each above the lines it comes from. Pollution insurance for a records system? Page 919 of the request asks for $1,000,000 per claim, and the contract doesn't ask for it. 40 what? The price table on contract page 759 charges $150.00 times 40 for the data migration, without a unit or a count of the files. Within how many days? Contract page 756 says work shall commence within receipt of notice to proceed, and the number is missing.">
</picture>

All 33 are in the [issue and decision log](launch/03-issue-and-decision-log.md), and you can [open each one next to its pages](https://errusch.github.io/request-to-launch/). The $13,799.94 is the first one. The charge for Year 2 is exactly the $6,600.00 setup price plus 3 percent, and setup is 40 times $165.00, the contract's price for an hour of custom work. So the city can ask for 40 hours a year in return, and in the dry run of the launch it gets them.

## Tested on 254 vendor questions

Before vendors bid on public work, they send in questions, and the state publishes them with its answers. The tool read West Virginia's request for a permitting portal without that list, and this is the first thing it asked.

<picture>
  <source media="(max-width: 600px)" srcset="docs/pictures/live-phone.png">
  <img src="docs/pictures/live.png" width="100%" alt="What counts as live? The request charges $10,000 per day for each day the portal fails to be live after Jan. 1, 2027 (page 19). No page defines it. The tool's first question: What must be working, and for which agencies, for the portal to count as live on January 1, 2027? A vendor's question on page 92: Can a formalized definition of live be given? The state's answer: Not provided in the RFP document.">
</picture>

The vendors had 254 questions about the work. The tool raised 173 of them, 82 in full and 91 in part. In part means that the answer to its question would settle only part of theirs.

<picture>
  <source media="(max-width: 600px)" srcset="docs/pictures/accuracy-phone.png">
  <img src="docs/pictures/accuracy.png" width="100%" alt="One small square for each of the 254 questions. Raised by looking for vague words, missing dates and conflicts: 112. Raised only by the new step, which asks how many, how big and in what form: 61. Missed: 81, like whether staff may work abroad or what a digital wallet is.">
</picture>

The new step came out of an earlier test on another request, where the tool had raised 8 of 60 questions. Those vendors asked how many gigabytes have to move and how many people will use the system. Now the tool goes through every requirement again and looks for facts like these that no page gives.

Claude did the marking, and all 314 questions are [listed with their pages and marks](docs/vendor-questions.md).

## The launch in 31 seconds

The launch is a dry run on paper. It takes 28 weeks, from the first questions to the closeout, and every one of the 45 requirements has an owner, a due date and a test result. The system goes live on February 10, 2026, six business days later than planned.

<a href="https://errusch.github.io/request-to-launch/status.html">
<picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 600px)" srcset="docs/pictures/status-phone.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/pictures/status.png">
  <source media="(max-width: 600px)" srcset="docs/pictures/status-phone.gif">
  <img src="docs/pictures/status.gif" width="100%" alt="The status page plays all 28 weeks of the launch. Each Friday has a status, a headline, the numbers of that day, a chart of how many of the 45 requirements have passed, and a map with one line for each requirement from the first day of work to the day it passed. Work starts on October 14, 2025 instead of October 6. The system goes live on February 10, 2026 instead of February 2, and the project closes on March 13. The page is labeled dry run on paper.">
</picture>
</a>

[Play it yourself](https://errusch.github.io/request-to-launch/status.html) and stop at any week.

The status turns orange in the week of the kickoff, because nobody has decided yet whether the pollution insurance is needed. That takes until September 22 and moves the start of work by a week. By November 21 the project has caught up, and the status is green again. Then the records are moved, and on January 8 the check fails.

## One number, from the contract to the closeout

The contract prices the data move at 40 times $150.00, without a unit or a count of the files.

<picture>
  <source media="(max-width: 600px)" srcset="docs/pictures/thread-phone.png">
  <img src="docs/pictures/thread.png" width="100%" alt="A thread runs from the number 40 in the data migration line of the contract through the dry run of the launch. September 5: 40 what? Hours, and any more need a signed amendment. November 19: 403,030 files, and at most 4 wrong in a sample of 400. January 8: the first load fails, with 5,941 files missing and 11 of 400 wrong. January 13: 14 more hours for $2,100.00, and the go-live moves from February 2 to February 10. January 20: the second load passes with 402,711 files in and 2 of 400 wrong. March 13: next time, count the records before the price is agreed.">
</picture>

In the documents: [P08](launch/03-issue-and-decision-log.md#p08-three-service-lines-show-40-but-no-unit), [P10](launch/03-issue-and-decision-log.md#p10-data-migration-has-no-source-list-record-count-or-acceptance-criteria), [D15](launch/06-data-migration.md#what-went-wrong), [C02](launch/03-issue-and-decision-log.md#changes-after-the-contract-was-signed), [R35](launch/07-test-results.md#r35-move-existing-records-into-the-new-system) and the [closeout](launch/10-closeout.md#lessons-learned).

## Friday, January 9

In the dry run the first load has just failed, and the go-live is set for February 2. The project has three ways to go on and takes the last one.

| Option | What it means |
| --- | --- |
| Go live on February 2 and repair the records afterward | The type of a document decides how long it's kept, so a record with the wrong type could be destroyed too early. The City Clerk's rule from October also says that nothing goes live with a serious defect open. |
| Load only the 5,941 missing files | 5,622 of them can't go in yet, because the table that explains their document codes wasn't on the export list. The other 319 were already damaged. The wrong types would stay as well. All 11 wrong records come from the four departments with files from Fortis, the system several departments used before DocuWare. |
| **Load all 41,206 Fortis files again** | The go-live moves by six business days. The city pays $2,100.00 for the 14 hours it takes to get the table and match its codes, and the vendor does the second load at its own cost. |

## In Jira and Salesforce

Each approved requirement becomes a task in Jira with its test, its owner, its due date and links to the pages. The questions it depends on block it until they're answered. One command each morning says which date is at risk and who has to act, and it puts the same into the deal in Salesforce. This is the insurance question on September 10, in my test accounts.

<picture>
  <source media="(max-width: 600px)" srcset="docs/pictures/accounts-phone.png">
  <img src="docs/pictures/accounts.png" width="100%" alt="Two cut-outs, labeled dry run on paper. What the team sees: the morning note in Jira for September 10, 2025. The insurance question was due on Monday, September 8, and is two business days late. The customer must act, and three requirements wait for it. What sales sees: the deal in Salesforce shows the launch status At risk, 8 items to settle, and the same date and the same side that has to act.">
</picture>

## The documents

The ten documents of the dry run start with [one chart of all 45 requirements](launch/README.md).

| Document | What's in it |
| --- | --- |
| [Project plan](launch/01-project-plan.md) | Five goals, the scope, who does what, seven risks and the dates |
| [Requirements traceability matrix](launch/02-requirements-traceability-matrix.md) | 45 requirements with their pages, their owners and the day each one passed |
| [Issue and decision log](launch/03-issue-and-decision-log.md) | 15 questions and 18 smaller points with who answered them, and three change requests |
| [Process analysis](launch/04-process-analysis.md) | Invoice approval before and after, seven interviews and three disagreements |
| [System design](launch/05-system-design.md) | Folders, document types, how long each is kept, access rights and workflows |
| [Data migration](launch/06-data-migration.md) | 403,030 files, and why the first load failed |
| [Test results](launch/07-test-results.md) | 285 checks and 17 defects with their causes |
| [Cutover plan](launch/08-cutover-plan.md) | The switch hour by hour, and the way back |
| [Weekly status](launch/09-weekly-status.md) | 28 notes on how the plan stood and who had to decide |
| [Closeout](launch/10-closeout.md) | Four of five goals met, the final cost and what to do differently |

This map is from the process analysis in the dry run. Finance wants each approval within one business day, and the departments want five. The project manager settles on two. After that the department lead steps in, which happens with 31 of the first 412 invoices.

<picture>
  <source media="(max-width: 600px)" srcset="launch/process-phone.svg">
  <img src="launch/process.svg" width="100%" alt="Invoice approval, before and after. Before: 14 business days. Accounts Payable: Prints the email and passes the invoice on, 2 days; Department: Checks the work, signs the paper and sends it back, 6 days; Accounts Payable: Looks for the contract and the order and compares the prices, 2 days; Finance lead: Signs the payment, 3 days; Accounts Payable: Pays, then scans and files the paper, 1 day. With the new system: 5 business days. Accounts Payable: Enters the order number, and the system finds the contract, 1 day; Department: Checks the work and approves on screen, 2 days; Finance lead: Sees the contract next to the invoice and approves, 1 day; Accounts Payable: Pays. The invoice is filed already, 1 day.">
</picture>

## Run it, and how it works

<details>
<summary><b>Run it on your computer</b></summary>
<br>

The finished launch opens without any accounts. You need [uv](https://docs.astral.sh/uv/), a free program that fetches what the tool needs and starts it.

```bash
git clone https://github.com/errusch/request-to-launch
cd request-to-launch
uv run launch review deals/cooper-city
```

Open the address it prints and choose Weekly status at the top to play the launch. To decide everything yourself, add `--from-start` to the last command. You can also [connect your own Jira and Salesforce](docs/setup.md) or [run it on your own deal](docs/your-own-deal.md).

</details>

<details>
<summary><b>How a requirement gets approved</b></summary>
<br>

Conflicts, missing dates and vague promises come first on the approval page, each next to the part of the page it comes from. You approve a requirement, change it or leave it out. Each question says who has to answer it. When you ask it, the tool writes the message for you to send.

<picture>
  <source media="(max-width: 600px)" srcset="docs/pictures/requirement-phone.png">
  <img src="docs/pictures/requirement.png" alt="One requirement on the approval page: set up the read-only public portal. A line runs from what the customer asked for, through what the vendor promised and what the contract says, to the launch test, which passed on December 23, 2025. The page shows the test, the proof to keep, who delivers it, who signs off and when it was due. On a wide screen, the quoted words of each document are below.">
</picture>

</details>

<details>
<summary><b>How it's built</b></summary>
<br>

The tool is written in Python, and its pages in JavaScript. Claude Opus 5.6 does the reading, also on pages that are only scans, and ordinary code checks what it says. The code keeps only the quoted words it can find in the document, and it leaves out a requirement that has none. It drops any amount that doesn't add up from figures on the cited pages. Quotes from scanned pages are checked against the text Claude copied from the picture.

Claude checks every line of the list against all the pages a second time. Then it writes the questions and tries to prove each one wrong. It drops the ones a page already answers and corrects the ones that claim too much. Where two pages disagree and no question covers it, it writes one more. For Cooper City it corrected 11 of 30 and added 3.

The newest step asks for the facts the work needs and no page gives, like how many records have to move. It was added after the tool had read Cooper City's contract. An earlier version was also tested on three contracts with 249 pages. Claude had read them separately and listed the 35 main deliverables of each one and 150 issues. All 105 deliverables were on the tool's list. It caught 80 of the issues, and another 49 in part. The [results](docs/accuracy.md) have every one with its page.

If you send the plan again, the tool updates the same tasks. It never deletes a task and never marks one as done. At launch, `launch record` lists which tests were marked as passed in Jira, and by whom.

The documents, the charts and the status page all come from the list of requirements and one [launch record](deals/cooper-city/history.json). The tool stops and says why when two entries can't both be true, like a requirement that passed before the question on it was answered. A test holds the numbers in this README against the same record.

```bash
uv run --extra dev pytest
```

The tests run without Claude, Jira or Salesforce, so they need no accounts. The pages have their own tests in [tests/page](tests/page), which click through them in a real browser.

</details>
