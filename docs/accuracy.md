# How the accuracy was measured

The tool read three public contracts that it had never seen. Every mark is on this page with its pages or the reason for it, except the 89 random lines that held up. A second test compares its questions with [what vendors asked](vendor-questions.md).

## How it was done

1. Two AI readers went through each contract separately. They listed what has to be delivered and what a careful person should settle before work starts or before launch. A third reader checked every point on its page and wrote the final list, which stops at the 35 main deliverables.
2. The lists were saved and the tool's code was frozen before it read any of these contracts.
3. That version of the tool read each contract once.
4. One AI reader then marked everything the tool had raised, and another marked every point on the lists. Both worked from the pages. A third checked all the bad marks again, along with a sample of the good ones. Where two marks differ, the later one counts.

The readers and the tool all run on Claude Opus 5.6.

The tool has gained three steps since then. One asks a question when its list marks two pages as disagreeing and no other question covers it. The lists of these three contracts had no such line. Another asks for the facts that no page gives, and the [vendors' questions](vendor-questions.md) tested it. The third puts the work in order.

## What the marks mean

- **Held up** ("right" or "small slip" in the tables below): a person who opens the cited pages would agree with the point. A small slip means the point stands but one detail in it is wrong.
- **Caught:** one of the tool's questions or notes raises the same point.
- **In part:** the tool shows it only inside a requirement, or as one side of a wider question.
- **Missed:** the point is nowhere on the tool's list.

## The numbers

| | Together | Lottery | Board of Medicine | Department of Health |
| --- | ---: | ---: | ---: | ---: |
| Pages read | 249 | 35 | 93 | 121 |
| Required deliverables on its list, with the right page | 105 of 105 | 35 of 35 | 35 of 35 | 35 of 35 |
| Questions and notes it raised that held up | 80 of 84 | 25 of 25 | 27 of 29 | 28 of 30 |
| Lines of its list that held up, 30 drawn at random | 89 of 90 | 30 of 30 | 29 of 30 | 30 of 30 |
| Issues the readers had listed that it caught | 80 of 150 | 21 of 39 | 30 of 59 | 29 of 52 |
| Caught only in part | 49 of 150 | 9 of 39 | 22 of 59 | 18 of 52 |
| Missed | 21 of 150 | 9 of 39 | 7 of 59 | 5 of 52 |
| Smaller points, caught | 17 of 55 | 5 of 14 | 6 of 18 | 6 of 23 |
| Smaller points, caught only in part | 25 of 55 | 4 of 14 | 8 of 18 | 13 of 23 |
| Smaller points, missed | 13 of 55 | 5 of 14 | 4 of 18 | 4 of 23 |

## West Virginia Lottery, IT service platform

The documents: [contract](https://www.state.wv.us/admin/purchase/Awards/Documents/2025/Q1/A_0705_CMA_LOT2500000004.pdf).

### Raised by the tool, but wrong or too strong

None. All 25 questions and notes held up.

### Issues it missed

- The documents never say whose Microsoft cloud account the system will run in, the Lottery's or the vendor's. Pages: 17, 19, 24, 29, 30.
- The vendor is in Canada, and one rule lets its people reach Lottery data from a distance only for technical support, which does not clearly cover the setup work. Pages: 1, 16, 21, 24, 25, 26, 33.
- The documents ask for management reports but do not say which ones or who builds them. Pages: 19, 35.
- The Lottery owns its data, but no page says who owns the workflows, forms and reports that are built in the paid hours. Pages: 24, 28, 31, 35.
- No page says how fast the system must be back after a disaster, how much data may be lost, or that backups are made at all. Pages: 29, 30, 31.
- The vendor must report security incidents to the Lottery's contact for contract oversight, and no page says who that is. Pages: 1, 24, 26, 29, 33.
- Two rules on the same page set different times for reporting a break-in: one says within 24 hours, the next says immediately. Pages: 24, 26.
- No page says which document wins when two of them say different things. Pages: 2, 5, 8, 9, 10, 12, 18, 20, 21, 27, 34.
- The vendor must follow the Lottery's security rules and the State's privacy rules, but neither set of rules is in the file. Pages: 10, 21.

<details>
<summary>Caught only in part (9)</summary>

| The issue | Pages | Where the tool shows something of it |
| --- | --- | --- |
| No page lists what the Lottery itself must have ready, such as Microsoft products, access rights and staff time, before the vendor can begin. | 17, 18, 19, 25 | New workflows and Microsoft access have no named owner; Unclear who supplies and pays for the needed Microsoft licenses; List non-public data and confirm the vendor will process no restricted information |
| Nobody may work on this contract without a criminal background check, but no page says what proof the Lottery gets, by when, or how the check works for staff in Canada. | 13, 16, 28, 29 | Screen, train and brief vendor staff on security rules; Decide whether background check results bar any vendor staff |
| Five connections to other Microsoft products are required, but no page says what information must flow, how often, or what counts as working. | 17, 18, 19, 31 | Connect the self-service portal, Intune, Azure Monitor, Azure DevOps and Entra ID; Unclear if setting up the integrations uses paid hours; New workflows and Microsoft access have no named owner |
| No requirement says clearly that staff sign in with their normal work account. | 19, 25, 33 | Set up multi-factor sign-in for up to 30 administrators and end-users |
| The introduction promises to manage devices and software from purchase to disposal, but the list of requirements hardly says what this part must do, and the price line does not name it. | 17, 18, 19, 35 | Configure service and asset processes, no-code workflows and Power BI reports |
| The system must work for people with disabilities, but the documents leave out the level of the standard and ask for no test report. | 19, 31 | Pass the accessibility check for the platform and self-service portal |
| Two security certificates are required for the platform, but it is not clear whether they must be the vendor's or Microsoft's, and neither is in the file. | 6, 17, 19 | Insurance, security and ISO proof is not in these documents; Supply the bid response with experience, certificates and signed acknowledgements |
| The vendor's security questionnaire was due before the award and its audit report comes only on request, and the file holds neither. | 29, 30, 31 | Insurance, security and ISO proof is not in these documents; Submit the first Cloud Security Alliance STAR security questionnaire |
| The vendor must hand over sign-in and security records, but no page says how often, from which day, to whom, or how long they are kept. | 29 | Provide access and security log reports in an agreed CSV format |

</details>

<details>
<summary>Caught (21)</summary>

| The issue | Pages | The tool's question or note |
| --- | --- | --- |
| No page shows what the contract costs in total: the order shows a price of zero, and the boxes for the totals on the price page are empty. | 1, 2, 20, 35 | The signed Pricing Page has no line totals or overall total; Confirm the extended costs and total left blank on the Pricing Page |
| The 150 hours of paid help are only an estimate, they have to cover both the setup and a year of support, and no page sets a ceiling. | 5, 10, 17, 20, 21, 35 | The 150 hours have no task list or split; Deliver implementation services and track hours against the 150-hour estimate |
| The documents do not say which help comes with the monthly price and which is charged by the hour, not even for repairing the vendor's own mistakes. | 10, 21, 30, 35 | The warranty has no start, length or link to paid support; Unclear if setting up the integrations uses paid hours |
| The system is built on Microsoft products, and no page says whether the Microsoft licenses are in the monthly price or a separate bill for the Lottery. | 9, 17, 18, 19, 30, 35 | Unclear who supplies and pays for the needed Microsoft licenses |
| It is unclear who counts as one of the 30 people the price covers: one page says 30 agents, another says 30 administrators and end users together. | 18, 19, 20, 31, 35 | The price covers 30 agents, but agent is not defined |
| The Lottery buys hours of setup work, but no page says what the vendor has to build and when the setup counts as finished. | 5, 17, 18, 19, 20 | The 150 hours have no task list or split; Payment needs acceptance, but no acceptance steps are given; New workflows and Microsoft access have no named owner |
| There is no work plan and no launch date in the documents; they only say that the two sides will agree on a schedule. | 1, 8, 9, 21 | No go-live date, milestones or agreed schedule; Agree on a dated schedule that leaves out data migration |
| One page lets the vendor start on the day the money was reserved, another ties the work to separate orders, and no such order is in the file. | 1, 4, 5, 21 | No release order shows what work has been ordered; Start work under a release order, no earlier than the encumbrance date |
| No page says on which day the 12 paid months begin: with the contract, with the order, or when people can use the system. | 1, 2, 4, 21, 35 | The first paid month of the platform has no start date |
| Four documents that belong to the contract are not in this file: three official changes to the request for bids and the main part of the vendor's offer. | 2, 8, 16, 19, 20, 32, 33, 34, 35 | Three addenda and most of the vendor's bid are missing; File the signed addendum, Pricing Page, three addenda and accepted bid |
| The Lottery checked that no protected information will be handled, but the system will hold device lists, security alerts and help tickets that may well be sensitive. | 10, 19, 23, 24, 25, 26, 33 | Confirm that no personal or non-public data will be stored; List non-public data and confirm the vendor will process no restricted information |
| The lines where the vendor must name its contract manager are empty, and no page names a project lead on either side. | 1, 16, 22 | The vendor's contract manager lines are blank; Name the vendor's contract manager, Contract Administrator and primary security contact |
| Payment depends on the work being accepted, but no page says who at the Lottery accepts it, what is tested, or how many days they have. | 8, 21, 22 | Payment needs acceptance, but no acceptance steps are given; Set up payment after acceptance, with no discount applied |
| No page says how much of the time the system must be up, how fast the vendor must answer, or how fast it must repair a failure. | 8, 20, 22 | No uptime, response time or fix time in these pages; Provide the service levels, emergency support procedures and maintenance requirements |
| Help is promised only on weekdays from 8 to 5, and no page says what happens, or what it costs, at night or on a weekend. | 17, 20, 26, 35 | No uptime, response time or fix time in these pages; Open weekday support from 8:00 a.m. to 5:00 p.m. EDT |
| Nothing is moved from the old system, and no page says what happens to open requests, the asset list and the help articles, or when the old system is switched off. | 17, 18, 30, 35 | No date or decision maker for switching off the old system; Agree on a dated schedule that leaves out data migration |
| The system is meant to be reused by other departments, but there is no price for more than 30 people, and no page says who would join or when. | 3, 10, 17, 18, 35 | No price is given for more than 30 agents; The price covers 30 agents, but agent is not defined; Configure service and asset processes, no-code workflows and Power BI reports |
| Training for up to 30 people is required, but no page says when, how long, how many sessions, or whether it uses up paid hours. | 18, 19, 35 | Training has no session count, length or topics; Unclear if setting up the integrations uses paid hours; Hold live online training for up to 30 customer staff |
| The vendor must supply comprehensive documentation, but no page says which handbooks or by when. | 19 | Training has no session count, length or topics; Deliver user guides for up to 30 administrators and end-users |
| When the contract runs out, the vendor has to keep the Lottery's data for only 10 days, because no return date and no file format were agreed. | 1, 4, 28, 30 | No time or format is set for the vendor to return data |
| The pages allow payment month by month or a full year in advance, and no page promises money back if the contract ends early. | 8, 9, 21, 35 | Yearly prepayment is allowed, but no refund rule is given; Decide whether to pay for software subscriptions yearly in advance |

</details>

<details>
<summary>Smaller points (14)</summary>

| The point | Pages | Mark |
| --- | --- | --- |
| The contract ends after one year and does not renew by itself; four parties must agree, and no page says who starts the request. | 1, 4, 8, 28 | caught |
| Any change that adds work or cost needs approval from two State offices before that work may begin. | 1, 10, 33 | caught |
| The contract sets no fixed payment to the Lottery if the launch is late or the system fails. | 8, 21, 22 | caught |
| What the vendor pays after a data breach is capped by a figure from an outside study, while another page promises to cover claims and losses without a limit. | 12, 23, 26, 27 | caught |
| The contract asks the vendor for general liability insurance of $1,000,000, but not for insurance against data theft or faulty professional work. | 7, 27 | caught |
| Two pages name different offices that can end the contract, and no page gives a number of days for repairing a fault first. | 9, 22 | missed |
| The order and the vendor's own pages show two different addresses for the vendor. | 1, 9, 16, 35 | missed |
| Documents sent to the State Purchasing Division become public, even if they are marked confidential. | 11, 29, 30, 31 | missed |
| The vendor must be reachable day and night about a data breach, but the form names one person and no stand-in. | 26, 33 | in part |
| The vendor must announce upgrades 30 days ahead, but no page says who at the Lottery gets the notice or how changes made by Microsoft are covered. | 17, 29 | missed |
| The contract ends by itself on July 1 if the money for the new budget year is not approved. | 1, 9 | in part |
| The vendor must close dangerous security holes 'as soon as possible', with no number of days. | 30 | in part |
| The vendor must have ten years of experience and be properly registered in West Virginia, and the file holds no proof of either. | 11, 16, 18 | in part |
| The data rules speak of a suspension of the service, but no page says when the vendor may switch the system off or how much warning it must give. | 28 | missed |

</details>

<details>
<summary>Everything the tool raised (25)</summary>

| Question or note | Mark | Reason |
| --- | --- | --- |
| Unclear if setting up the integrations uses paid hours | right | Training, documentation and all five integrations stand under 4.1.1, which p. 35 prices by the month. P. 20 puts implementing the designed solution under the paid hours. Whether switching on the integrations uses hours is not stated. |
| Three addenda and most of the vendor's bid are missing | right | Page 2 makes the three addenda and the bid of 01/09/2025 part of the contract. Only the acknowledgement form, certification page, signed SaaS addendum and Pricing Page are in the 35 pages. |
| First term ends February 20, 2026, with no renewal on file | right | Page 1 gives the end date 2026-02-20 and page 4 prohibits automatic renewal and names the approvals. No renewal or delivery order is in the file. |
| The first paid month of the platform has no start date | right | Service From and Service To are empty on both lines of p. 2. P. 35 gives 12 months at 2189.17, p. 21 pays for services performed and accepted, and p. 8 allows yearly payment in advance. No page gives the first paid month. |
| No release order shows what work has been ordered | right | Page 5 allows a start on the encumbrance date (2-21-25 on page 1), while page 21 says the vendor performs under release orders. No release order is in the pages. |
| Insurance, security and ISO proof is not in these documents | right | Pages 7, 19 and 29 require these proofs before award or with the bid, and none is among the 35 pages. Page 29 does allow termination for cause over deficiencies. |
| No go-live date, milestones or agreed schedule | right | P. 21 leaves the schedule to be agreed, and no page holds one. P. 1 has only the contract dates. Time is of the essence is on p. 9, and immediate cancellation on default is on p. 22. |
| Payment needs acceptance, but no acceptance steps are given | right | Page 21 pays for services 'performed and accepted', and the ACCEPTANCE clause on page 8 is about the vendor's signature on its bid. No page names a reviewer, test or review period. |
| The price covers 30 agents, but agent is not defined | right | Page 20 prices 'thirty (30) agents', page 18 speaks of 30 'system administrators and end-users', and none of the definition lists defines agent. |
| Unclear who supplies and pays for the needed Microsoft licenses | right | P. 17 speaks of building on existing and planned Microsoft investments, while p. 30 makes the vendor get all software for the cloud service. P. 35 has two lines and none for Microsoft licenses. No page lists the licenses needed. |
| The 150 hours have no task list or split | right | Pages 20 and 35 give 150 hours at 231.25 as an estimate covering implementation and yearly support. No page splits the hours, lists tasks or sets a cap. |
| No uptime, response time or fix time in these pages | right | Page 20 sends the service levels to the bid response, which is not in the file. The support hours, the 24/7 breach contact and the checked liquidated damages box are all described correctly. |
| New workflows and Microsoft access have no named owner | right | P. 17 rules out moving workflows and p. 19 says they can be created without code. The four Microsoft connections are on p. 19. No page names who builds the workflows, who gives access, or a date. |
| Training has no session count, length or topics | right | Page 19 gives only 'live online training for up to thirty (30) WVL staff' and 'comprehensive documentation'. No sessions, length, topics or document list appear anywhere. |
| No date or decision maker for switching off the old system | right | Page 17 has the existing on-premise system and the no-migration rule. No page covers switch-off, who decides, or open tickets. |
| Confirm that no personal or non-public data will be stored | right | The picture of p. 33 shows No marked for restricted information. P. 24 defines that as personal and non-public data, and p. 23 defines personal data as described. The change order rule is on p. 33. |
| The vendor's contract manager lines are blank | right | All four contract manager lines on page 22 are blank. Page 16 names a Contract Administrator and does not say that person is also the contract manager. |
| The warranty has no start, length or link to paid support | right | The warranty clause on page 10 has no start or length. No page says whether defect fixes are free of the 231.25 hourly rate. |
| The signed Pricing Page has no line totals or overall total | right | Both Extended Cost boxes and the Overall Total on p. 35 hold only a dollar sign. The sums are right: 26,270.04 plus 34,687.50 is 60,957.54. P. 2 shows zero prices and points to the Pricing Page. |
| No price is given for more than 30 agents | right | The flat fee is for 30 agents and no page prices another one. Pages 10 and 35 support the need for an approved change. |
| Yearly prepayment is allowed, but no refund rule is given | right | Page 8 allows yearly payment in advance, and page 9 has the 30-day cancellation and the funding clause. No page mentions a refund of prepaid months. |
| Extra work needs state approval before it starts | right | P. 10 requires consent from both sides and approval by the Purchasing Division and the Attorney General's office before changed work starts. P. 9 bars extra fees. No page names who at the Lottery decides what is extra work or how long approval takes. |
| No time or format is set for the vendor to return data | right | Page 28 refers to a time and format 'specified in the contract', and none is set. The 10, 30 and 60 day periods are matched to the right kinds of ending. |
| Cyber insurance is not required, and some breach costs are capped | right | The cyber box on page 7 is unchecked, and page 27 caps the listed breach costs at the published per-record average. The separate indemnity on page 12 does not mention the cap. |
| A vendor signature date and the state buyer's details are blank | small slip | The blank date on page 16 and the blank buyer lines on page 1 are real. The question asks for 'the final signed copy', but these pages already are a signed copy: page 1 is stamped 'Purchasing Division's File Copy' with all three state signatures, and page 32 is signed by both sides. Only the one date and the buyer details need asking for. |

</details>

<details>
<summary>Required deliverables (35)</summary>

| The deliverable | Pages |
| --- | --- |
| The system runs as an online service on the Microsoft Power Platform, and up to 30 Lottery people can work in it. | 17, 18 |
| Six processes work: service catalog, incidents, problems, changes, requests and events. | 18 |
| The part for managing devices and software works through their whole life. | 17, 18 |
| Staff can ask for help through a self-service portal. | 18 |
| Devices known to Intune appear in the system by themselves. | 19 |
| Alerts from Azure Monitor open an event in the system. | 19 |
| The system creates and follows work items in Azure DevOps. | 19 |
| Staff contacts come from Microsoft Entra ID and stay up to date. | 19 |
| The Lottery can adapt the system and build workflows itself without writing code. | 18, 19 |
| Management reports open in Power BI with the system's own numbers. | 19 |
| The platform and the portal work for people with disabilities, to three named standards. | 19, 31 |
| The platform holds valid ISO 27001 and ISO 27018 certificates. | 19 |
| Written guides for administrators and end users are handed over. | 19 |
| Up to 30 staff have had live online training. | 19 |
| The vendor's setup and support people can be reached on weekdays from 8 to 5. | 20 |
| The Lottery has the vendor's written description of the solution, the service levels, the emergency steps and the upkeep rules. | 19, 20 |
| The vendor has the required years of experience and is in good standing with the State. | 11, 18 |
| The Lottery has given the vendor a written order to start. | 4, 21 |
| Both sides have agreed on a dated schedule. | 21 |
| The vendor has one named contract manager who can be reached during business hours. | 22 |
| Everybody who works on the project has passed a criminal background check, knows the Lottery's security rules and is bound to secrecy. | 21, 28, 29, 30 |
| The form about protected information matches the data that is really in the system. | 25, 33 |
| Sign-in works with the Lottery's own login service and a second step. | 25 |
| Personal and non-public data is encrypted when stored and when sent. | 25, 31 |
| All stored Lottery data sits in data centers in the United States, with no copies on the vendor's laptops. | 25 |
| If data is at risk, the vendor tells the Lottery in time, and its named security contact answers day and night. | 26, 27, 33 |
| Sign-in and security records reach the Lottery as files in the agreed layout. | 29 |
| The security questionnaire, the yearly audit report and a network drawing have been handed in and read. | 29, 30 |
| The vendor has a plan for keeping the service going and restoring it after a disaster, and has shown the summary. | 31 |
| The Lottery can bring its data in and take it out by itself, in part or as a whole. | 30 |
| The vendor announces upgrades 30 days ahead. | 29 |
| The vendor's general liability insurance is in force. | 7 |
| The Lottery has accepted the finished work in writing. | 21 |
| The invoices carry the order number and show only the two agreed prices. | 1, 8, 9, 35 |
| The vendor sends the reports the Lottery asks for, such as what was bought and what was spent. | 13 |

</details>

## West Virginia Board of Medicine, licensing system

The documents: [contract](https://www.state.wv.us/admin/purchase/Awards/Documents/2026/Q4/10152026%20CMA%200945%20BOM2700000001.pdf) and [vendor's bid](https://www.state.wv.us/admin/purchase/Bids/FY2026/B_0945_BOM2600000001_01.pdf).

### Raised by the tool, but wrong or too strong

- Encumbrance date and State approvals cannot be read. The picture of the cover page answers it. The encumbrance box is signed and dated 10-15-26, the Purchasing Division box is signed and dated 10/07/2026, and the Attorney General box is signed and dated 10/13/2026. Only the machine text of the page is broken.
- Approval route for hourly work is not clear. Two statements are false. The note above the rate is easy to read in the picture, and it says how the hours are ordered: the unit prices 'will only be used to execute formal Change Orders'. Page 12 then requires consent of both sides plus approval by the Purchasing Division and the Attorney General's office. A weaker point stands: the bid starts work 'upon approval' and never names the State approvals, so the route is worth confirming.

On its list of requirements:

- Let staff create and manage workflows and tasks without coding. The bid covers tasks: they are set up in the system administrator module, assigned by event, or created by hand. It does not say that Board staff can build or change workflows, or that no coding is needed, which the contract asks for. The price page lists workflows among the vendor's custom work. 'Kept' fits tasks only.

### Issues it missed

- The section called mandatory uses the word should for most of its demands, so it is unclear which functions the vendor truly owes. Pages: contract 20, 21, 22, 23, 24, 25, 26, 35.
- The bid puts a system that does not do what was agreed into its lowest class of faults with no repair date, while the contract says the system must match the specifications. Pages: contract 12; proposal 11.
- The five-year support agreement that the bid says is included is not in the file. Pages: contract 12; proposal 10, 15, 16.
- An answer to bidders allows staff in other countries, while the contract allows remote access to Board data only for technical support, and the bid does not say where its people work. Pages: contract 37, 39, 70; proposal 11.
- The contract wants an exact copy of each finished application, but the bid also says that private data on documents is hidden. Pages: contract 25; proposal 15, 16.
- The months when most licenses are renewed are not given, although a launch in that rush would be risky. Pages: contract 51, 62, 73, 74.
- No page says who tells current license holders about the new portal or how they get their first login. Pages: contract 18, 24, 69; proposal 14, 15.

<details>
<summary>Caught only in part (22)</summary>

| The issue | Pages | Where the tool shows something of it |
| --- | --- | --- |
| No page says which document wins when the contract, the answers to bidders and the vendor's bid say different things. | contract 2, 10, 12, 17, 58 | Deliver the project plan, staffing list and development server |
| The bid never says that it will move the 75GB of scanned documents and PDFs or the shared files of the Board members. | contract 18, 55, 63, 67, 68; proposal 8, 11, 17 | Data backup from the current vendor has no date or cost; Check and accept all moved data and documents |
| The fixed price covers every application form, but nobody has listed the forms or counted them. | contract 18, 19, 34, 61, 63, 73, 74; proposal 8 | No line between included work and $150.00 hourly work; Build the licensing system with online applications and renewals |
| No page says when the contract for the old system ends or who pays to keep it running if the new one is late. | contract 18, 51, 52 | Old system and website have no switch-off plan |
| The vendor's timetable is a general one and has no line for training, the document program, the links to outside services or the change from the old system. | contract 20; proposal 9, 10, 11 | Amount of training and on-site help is not stated; Federation connection is still being built; Deliver the project plan, staffing list and development server |
| No page lists what the Board's own 17 staff must do and by when, and the bid suggests that it is almost nothing. | contract 38, 53, 54, 61; proposal 8, 11, 17 | Customer inputs have no project lead or due dates; Collect the current database backup and older historical data; Check and accept all moved data and documents; Train the 17 staff on the database, documents and portal |
| The vendor relies on the Board to confirm that the moved data is right, while the Board says it lacks the skill to judge it, and no page sets a pass mark. | contract 18, 60, 75; proposal 8, 17 | Nobody is named to accept the finished system; Check and accept all moved data and documents |
| A rule that the vendor must meet the card payment security standard was added late, and the bid gives no answer and no proof for it. | contract 38, 72, 76; proposal 16 | Put the required encryption and security measures in place |
| About half of the new applications for a doctor's license come through an agreement between states, but the link to it is left for later with no price or date, and the bid does not mention it. | contract 22, 53, 54, 74 | Decide whether the VeriDoc connection is in the first setup |
| The contract asks the vendor to give phone help to license holders, but the answers to bidders say the Board will do that itself. | contract 26, 70; proposal 16 | Open the staff help desk with agreed response times |
| No final list says what the public may see about a doctor on the website. | contract 20, 21, 54; proposal 12 | Publish the free credential search and public records online |
| The yearly reports that the law requires from the Board are not listed anywhere, and the bid promises only certain ready-made reports and a tool for building more. | contract 54, 64; proposal 13 | No line between included work and $150.00 hourly work; Build the staff workspace, workflows and reports |
| The contract wants Board staff to change and create application forms themselves, but the bid lets them change only certain parts. | contract 19, 22, 25; proposal 15 | Build the licensing system with online applications and renewals |
| No page says how quickly the system must be back after a disaster or how much recent data may be lost, and the bid mentions no disaster plan. | contract 44 | Provide the vendor's security self-assessment and outside audit proof |
| The contract sets an exact level of access for people with disabilities and asks for outside proof, while the bid makes only a general statement. | contract 26, 44; proposal 16 | Prove the website and database meet accessibility standards |
| No page says which outside document proves that health and personal data are safe with the vendor, or by when it is due. | contract 26; proposal 16 | Provide the vendor's security self-assessment and outside audit proof |
| The contract asks for legally sufficient records of messages and of old versions of forms without saying what that means, and the bid is silent on old versions. | contract 22, 25; proposal 12, 15 | Save an exact PDF record of every submitted application; Set up branded emails, letters and automatic notices |
| The program for sharing confidential documents is priced at zero and hardly described, and the tool for sharing with outsiders is still to be chosen. | contract 23, 34, 63; proposal 14 | Set who can open, share, print and save documents; Set up the cloud document program |
| The contract wants staff to draw a random sample from all applicants and license holders, but the bid picks people only when they open a renewal or an application. | contract 22, 55; proposal 13 | Build the staff workspace, workflows and reports |
| The legal steps and deadlines for handling complaints are not listed, although the system has to track them. | contract 23, 61 | Build the enforcement system from complaint to monitoring |
| The warning chain for a data theft hangs on one vendor employee around the clock, and the form for such contacts has no line for the Board's own contact for the contract. | contract 37, 39, 46, 60 | Name the vendor's contract and security contacts |
| The price includes a complaint form for the public, while the Board's answer says that only its own staff enter case information. | contract 23, 34, 60; proposal 8, 13 | Set up roles and accounts for staff and board members; Build the enforcement system from complaint to monitoring |

</details>

<details>
<summary>Caught (30)</summary>

| The issue | Pages | The tool's question or note |
| --- | --- | --- |
| The documents give no single launch date: the contract allows 18 months, the vendor's bid plans about nine months, and the bid's own timetable leaves both launch dates open. | contract 21, 50, 62; proposal 9, 10, 11 | Go-live deadline is not written as a calendar date; Launch the whole system by the 18-month deadline |
| The Board wants the whole system to go live at once, but the bid launches licensing first and discipline cases later, without the explanation the Board asked for. | contract 51; proposal 9, 10 | One go-live or two has not been decided; Agree on one go-live or a phased launch order |
| No page says when the State must pay the $300,000 and the $150,000, or what has to work before each payment. | contract 10, 34; proposal 9, 10 | No billing date for the $450,000.00 license and setup; Agree on how development and implementation will be billed and paid |
| No page says on which day the first yearly fee of $90,000 starts, or what happens to the five priced years if the system launches earlier or later than month 18. | contract 1, 34, 35, 56; proposal 11, 16 | First paid support year has no start date; Start the 5-year support, upgrades and warranty; Confirm the five yearly support prices and payment timing |
| The State pays $300,000 for a license called perpetual, meaning forever, but the cloud terms only let the Board use the software while the vendor runs it. | contract 34, 44, 57; proposal 11, 17 | License is called perpetual but sold as a hosted service |
| No page describes the test or the sign-off that decides when the system is finished. | contract 10, 21, 50; proposal 9, 10, 11, 17 | Nobody is named to accept the finished system; Complete the licensing design review and testing; Complete the enforcement design review and testing |
| The plan needs a copy of the data from the company that runs the present system, but that company says it will not allow access and nobody is named to get the copy. | contract 21, 57; proposal 9, 11, 17 | Data backup from the current vendor has no date or cost; Collect the current database backup and older historical data |
| Older digital records that were never moved into the present system must come across too, but no page gives their size or format and the bid does not mention them. | contract 18, 19, 51, 68; proposal 11, 17 | Older historical data has no size, format or plan; Collect the current database backup and older historical data |
| The pages do not agree on whether the link to VeriDoc, an outside service that the present system already exchanges data with, must work at launch, and the bid never mentions it. | contract 22, 34, 53, 54, 58, 63, 67 | VeriDoc connection may or may not be in first setup; Decide whether the VeriDoc connection is in the first setup |
| Nobody has the job of running the Board's public website once the present supplier, which provides it, is gone. | contract 1, 18, 20, 24, 34, 48; proposal 9, 14 | Old system and website have no switch-off plan |
| No page draws the line between changes covered by the yearly fee and changes billed at $150 an hour, and nothing caps the extra work. | contract 26, 34, 35, 53; proposal 10, 15, 16 | No line between included work and $150.00 hourly work; Start the 5-year support, upgrades and warranty; Agree on how added work is priced and approved |
| Neither side names the person who runs the project, approves the specifications or signs off the finished work. | contract 1, 17, 27, 46; proposal 2, 9, 16 | Customer inputs have no project lead or due dates; Nobody is named to accept the finished system |
| The vendor's security self-check, due before the award, and the yearly outside audit of its data center are not in the file, and the bid mentions neither. | contract 42 | Insurance proof and other start documents are not here; Provide the vendor's security self-assessment and outside audit proof |
| Proof of the vendor's insurance, including $5 million for cyber incidents, was due before the award and is not in the file. | contract 9, 66 | Insurance proof and other start documents are not here; Provide proof of all required vendor insurance |
| The 18 months are counted from different days on different pages, and no calendar date is given for the deadline. | contract 1, 7, 21, 50; proposal 9, 11 | Go-live deadline is not written as a calendar date |
| The link to the Federation of State Medical Boards, which the Board calls essential, is still being built, with no finish date and no fallback. | contract 25, 54; proposal 15 | Federation connection is still being built; Connect to the Federation of State Medical Boards |
| Taking payments online depends on technical details from the State Treasurer's Office, and no page says who asks for them or when they will come. | contract 72; proposal 14 | Customer inputs have no project lead or due dates; Connect online payments to the State Treasurer's E-Gov service |
| The new system must replace the old paper files, but no page says who scans the paper, how much there is or who pays. | contract 19, 21, 34 | Not clear if old paper files must be scanned |
| One page says documents in the cloud program should not be printed or saved, while other pages say staff and license holders should be able to print and save them. | contract 20, 23, 24, 25; proposal 14 | Rules on printing and saving documents conflict; Set who can open, share, print and save documents |
| One page requires a second login step tied to a State login service, while the answers say no such link is needed and the bid offers the second step only as a choice. | contract 38, 61, 69; proposal 14, 15 | Second login check has not been decided; Set up secure member logins and reset links |
| Nobody is named to put the Board's roughly 100 email templates and 50 letter templates into the new system. | contract 53; proposal 12, 13 | Customer inputs have no project lead or due dates; Set up branded emails, letters and automatic notices |
| The bid says its system is up more than 99 percent of the time, but no page makes the vendor promise that to the Board. | proposal 8; contract 42 | Support hours and promised uptime are not stated |
| The repair times in the bid are goals without a guarantee, use business hours that are not defined and need a Board contact at all hours, while the contract asks for immediate support. | contract 21, 26; proposal 10, 11 | Support hours and promised uptime are not stated; Open the staff help desk with agreed response times; Name the customer's privacy officer, urgent contact and non-public data |
| No plan covers the switch from the old system to the new one: the hours without service, the last copy of the data, half-finished applications, open complaints and a way back. | contract 19, 61; proposal 9, 10, 11 | Old system and website have no switch-off plan; Speed and interruption limits have no numbers |
| Slowness is one of the reasons for buying a new system, but no page says how fast the new one must be. | contract 19, 23; proposal 14 | Speed and interruption limits have no numbers; Set up the cloud document program |
| Training is promised without hours, dates, guides or a plan for the 15 Board members who will also use the system. | contract 34, 53, 63, 69; proposal 11 | Amount of training and on-site help is not stated; Train the 17 staff on the database, documents and portal |
| The vendor promises to be on site at launch only for a period of time, which could mean a day or a month, and does not say whether that covers both launches. | proposal 10, 11 | Amount of training and on-site help is not stated; Launch the whole system by the 18-month deadline |
| The Board invited bidders to propose a way to sign forms online, and the bid does not clearly answer. | contract 68; proposal 15 | Digital signature tool was invited but not proposed; Set up the cloud document program |
| No page sets the time or the format for handing the Board's data back at the end, and the vendor may delete it from 10 days after a normal end of the contract. | contract 4, 41, 43 | Data return at contract end has no date or format |
| No page says how long faults are repaired free of charge after launch, and the warranty is sold inside the yearly fee. | contract 12, 34, 35 | Warranty has no start date or length; Start the 5-year support, upgrades and warranty |

</details>

<details>
<summary>Smaller points (18)</summary>

| The point | Pages | Mark |
| --- | --- | --- |
| The bid offers extras that the contract's own list of demands never mentions, such as a module for Board meetings and hearings and certified letters sold online, and nobody has confirmed that they will be delivered. | contract 11, 34; proposal 8, 12, 14 | in part |
| No page states a total price; the lines on the price page add up to $947,307. | contract 1, 2, 7, 34, 35, 52 | caught |
| A form that names the people behind the vendor is required from $1 million, and this deal is only $52,693 below that line. | contract 16, 34, 35 | caught |
| Extra work needs approval from the State Purchasing Division and the Attorney General's office, while the bid speaks only of approval by the Board. | contract 12, 35; proposal 10 | caught |
| Three of the five official changes to the State's request, and the instructions to bidders that the answers point to, are missing from the file. | contract 2, 3, 54, 58; proposal 3, 4, 5 | caught |
| The length of the contract is given as six and a half years on some pages and as five years on others. | contract 1, 4, 6, 52, 56 | caught |
| The deadline is called firm, but no set payment applies if the vendor is late. | contract 10, 11, 59, 62 | in part |
| The contract cannot be renewed, and no price is set for using the system after April 14, 2033. | contract 1, 4, 35, 48, 52 | caught |
| One page caps what the vendor pays after a data theft, while another makes the vendor cover the State's losses without a cap. | contract 14, 40 | missed |
| No page says how the Board keeps working if the vendor goes out of business. | contract 41, 44; proposal 11, 17 | missed |
| No page says who owns the special forms, workflows and reports that the State pays to have made. | contract 34, 37; proposal 17 | missed |
| The contract says the systems hold information covered by the federal health privacy law, but no separate privacy agreement is in the file. | contract 26, 36, 46; proposal 16 | missed |
| Documents are to be deleted under a retention policy that, by the Board's own answer, does not exist. | contract 23, 25, 68; proposal 9 | in part |
| The contract asks for a tool that checks addresses, while the bid offers one that only suggests addresses while a person types. | contract 24; proposal 15 | in part |
| The sentence about resetting a login has a word missing and gives no time limit. | contract 24; proposal 15 | in part |
| The vendor owes the Board reports on logins, failed logins and security logs, but the layout and the timing are not agreed and the bid does not offer them. | contract 42; proposal 13 | in part |
| The contract wants a trail for every document that is opened, while the bid records viewing only for certain data. | contract 22; proposal 13 | in part |
| The system must hold video and audio files, but the bid does not say that those file types are allowed and no page gives a size limit. | contract 23; proposal 14 | in part |

</details>

<details>
<summary>Everything the tool raised (29)</summary>

| Question or note | Mark | Reason |
| --- | --- | --- |
| No billing date for the $450,000.00 license and setup | right | The price page shows two lump sums with no stages. The payment clause gives only invoice and receipt, with an exception for paying licenses yearly in advance. No page gives a billing event for either sum. |
| No line between included work and $150.00 hourly work | right | The setup line names 'workflows, forms, reports, etc.' without a list, the Board has no 'definitive count' of outputs, and nothing defines a 'minor' change against the 150.00 hourly line. The readable note on page 35 (hourly rate only for formal Change Orders) does not draw that line either. |
| VeriDoc connection may or may not be in first setup | right | Answer 19 puts only FSMB and E-Gov in the first setup and makes others separate scopes. Answer 37, asked what must integrate during implementation, points to the answer 18 list that includes VeriDoc. The proposal never mentions VeriDoc. Answer 19 is the more direct one, so the conflict is mild but real. |
| License is called perpetual but sold as a hosted service | right | The price page says 'Perpetual License', while the addendum only lets the Board access the service and use the software 'as embodied or used in the service'. The system runs on the vendor's own hosting. Answer 33 only points to answer 14. |
| First paid support year has no start date | right | Support comes 'Following implementation' and the term is 18 months plus 5 years, but no page gives the event or date that starts Year 1. The gap of about nine months follows from the 9-month plan. |
| Encumbrance date and State approvals cannot be read | wrong | The picture of the cover page answers it. The encumbrance box is signed and dated 10-15-26, the Purchasing Division box is signed and dated 10/07/2026, and the Attorney General box is signed and dated 10/13/2026. Only the machine text of the page is broken. |
| Insurance proof and other start documents are not here | right | Insurance proof and the self-assessment were due 'prior to Contract award', background checks are required, and the disclosure applies from $1 million. None of these documents is on any of the 93 pages. |
| Go-live deadline is not written as a calendar date | right | Page 21 counts 18 months from award, and page 50 counts from executing the contract. No page writes the deadline as a date. The bid plans 9 months and leaves both launches to be decided. April 14, 2028 is correctly counted from the cover start date. |
| Nobody is named to accept the finished system | right | The proposal mentions a test system 'for training and acceptance' and repeats conversion until it is 'acceptable to the agency', but no page names who signs off, the pass rules or the review length. The 'ACCEPTANCE' clause covers only the bid. |
| Data backup from the current vendor has no date or cost | right | The proposal says it 'will get a backup' from the current vendor, while that vendor 'reports that access will not be permitted'. No date, agreement or cost for the backup is given. The 75GB and week 12 figures are correct. |
| Older historical data has no size, format or plan | right | Page 18 says older digital data was never moved, and page 19 asks for it to be moved. Every size given describes the current Oracle system and its documents. The bid speaks only of a backup from the current vendor. |
| Old system and website have no switch-off plan | right | One vendor supplies database, document platform and website, and the proposal says a website 'is usually handled by a separate vendor/contract'. No page covers switching off the old system or running both. Question 7 is answered only by pointing to Section 4.2.2.1. |
| One go-live or two has not been decided | right | The Board has 'a strong preference for implementation to occur at once', while the proposal lists separate licensure and enforcement production dates, both TBD, with no explanation of phases. |
| Customer inputs have no project lead or due dates | right | The Treasurer's Office must supply the connection details, with no date. About 150 templates are in use, and the bid says only that staff can create and maintain templates. No Board project lead is named; the cover lists only an order contact. |
| Amount of training and on-site help is not stated | right | The pages give 17 staff, in-person and virtual sessions, and vendor staff on site 'for a period of time', but no number of sessions, dates or days. The 15 board members use CloudDoc and are not in the training answer. |
| Contract total shows $0.00 and bid total is unreadable | small slip | The $0.00, the $947,307.00 sum and the 352 hours are right. But the bid total is not unreadable: the picture of page 35 shows a clear, empty box beside 'Total Bid Amount:'. It was left blank, as were the Quantity and Extended Cost columns. The cover also states 'Total Order Amount: Open End'. |
| Rules on printing and saving documents conflict | right | Page 23 says documents should not be 'printed off or locally stored', while page 25 says staff 'should be able to save or print any member forms' with supporting documentation. No page sorts documents between the two rules. |
| Support hours and promised uptime are not stated | right | The support tables use business hours without defining them. The 99%+ uptime describes current customers and is not a promise for this system. The contract asks for immediate support if necessary and has no preset charges. |
| Addenda 2, 3 and 4 are missing from this copy | right | The award page brings in Addenda 1 to 5. Only Addendum 1 (proposal 3 to 5) and Addendum 5 (contract 47 onward) are in the files, and the full bid instructions are missing. |
| Approval route for hourly work is not clear | overstated | Two statements are false. The note above the rate is easy to read in the picture, and it says how the hours are ordered: the unit prices 'will only be used to execute formal Change Orders'. Page 12 then requires consent of both sides plus approval by the Purchasing Division and the Attorney General's office. A weaker point stands: the bid starts work 'upon approval' and never names the State approvals, so the route is worth confirming. |
| Contract term appears as both 5 and 6.5 years | right | Page 4 has 'Six (6) years and Six (6) Months' with 'zero (0)' renewals. Page 6 has the same clause with 'five years' and a blank renewal number. The cover dates and answer 29 support 6.5 years, as the note says. |
| Data return at contract end has no date or format | right | Page 41 leaves the time and format of data return to the contract or a later agreement, and no other page sets them. The 10 days after a normal end are correct. The Board can export its data at any time. |
| No refund rule if a prepaid year ends early | right | Yearly payment in advance, 30-day cancellation and the July 1 funding rule are all on the pages cited. No page deals with the unused part of a prepaid year. |
| Warranty has no start date or length | right | The warranty clause has no start or length, and the price page puts 'Warranty' inside each of the five yearly lines. |
| Second login check has not been decided | right | The addendum requires support for a second login check through the Board's identity provider. Answers say Active Directory and single sign-on are not required now, and the bid offers two factor login if desired. No page says who will use it at launch. |
| Federation connection is still being built | right | The proposal says 'We are currently working on an API interface with FSMB' and will have it and FCVS in place before implementation. The milestone tables give no date for it. |
| Speed and interruption limits have no numbers | right | 'without system delay', 'minimal steps' and 'little to no interruption' have no numbers on any page of either document. |
| Not clear if old paper files must be scanned | right | Page 21 says the new storage takes the place of historical paper and electronic files. Page 55 shows that staff scan documents today. No page says whether old paper remains or who would scan it, and the price line does not mention scanning. |
| Digital signature tool was invited but not proposed | right | The Board uses DocuSign for applications outside the current system and 'encourages vendors to propose' a tool. The proposal only says the PDF includes signatures and names no tool or price. |

</details>

<details>
<summary>Required deliverables (35)</summary>

| The deliverable | Pages |
| --- | --- |
| The whole new system is built, tested and running. | contract 21 |
| All records in the present database are moved into the new one. | contract 21, 60 |
| The 75GB of scanned documents and PDFs are moved and stay linked to the right person. | contract 55, 68 |
| The older digital records that the present system never held are loaded too. | contract 18, 19 |
| Every kind of license, permit and registration can be applied for and renewed online. | contract 24, 63 |
| The portal works on phones, and people can print their own licenses and wallet cards. | contract 20 |
| All payments run through the State Treasurer's E-Gov system, by card and by bank transfer, and the receipt lands in the person's record. | contract 72 |
| The vendor meets the card payment security standard and keeps meeting it. | contract 38, 72 |
| Doctors' applications and credential packets come in from the Federation of State Medical Boards. | contract 25, 54 |
| Every finished application is saved by itself as an exact PDF that shows the person, the page numbers and the date. | contract 25, 26 |
| Anyone can look up a license holder free of charge through the Board's website and see the live status and discipline documents. | contract 20, 21 |
| Staff can run complaint and discipline cases from start to finish, with deadlines, video and audio, for up to 500 complaints a year. | contract 23, 61 |
| The system records who changed what and when. | contract 22, 56 |
| Staff can draw a random share of applicants or license holders to check. | contract 22 |
| The reports are ready: daily money received by type of member, the public report of license holders, the yearly reports required by law and reports that staff build themselves. | contract 22, 54 |
| Staff, Board members and approved outsiders have a secure place for confidential documents at no extra license cost. | contract 23 |
| Each user sees only what the job requires. | contract 21, 50 |
| Board staff can change forms, tasks, templates and license types themselves without a programmer. | contract 22, 25 |
| The system sends emails and letters from templates, to one person or to a group, and keeps a copy in the record. | contract 21, 53, 70 |
| Changes to a person's contact details wait for staff approval, and every change is kept. | contract 24 |
| The 17 staff are trained, and some of them can manage the system's settings. | contract 53, 69 |
| The vendor shows outside proof that health and personal data are safe. | contract 26 |
| The website and every form work for people with disabilities at the level the contract names, with outside proof. | contract 26, 44 |
| Personal data is encrypted while it is stored and while it is sent. | contract 38, 44 |
| All Board data is stored only in data centers in the United States. | contract 38, 46 |
| The system supports a second login step. | contract 38 |
| Everyone who works on the contract, including subcontractors, has passed a criminal background check. | contract 41, 42 |
| The vendor hands in its security self-check and has its data center audited every year. | contract 42 |
| The vendor has a plan for disasters and gives the State a summary of it. | contract 44 |
| After launch the vendor helps by phone and by looking at the user's screen, reacts at once when needed and supplies every new version. | contract 26 |
| The vendor reports a confirmed security incident within 24 hours and a data theft immediately, gives details within 72 hours, and has a contact who can be reached day and night. | contract 39, 40 |
| The vendor keeps insurance of $1,000,000 for general liability, $1,000,000 for professional errors and $5,000,000 for cyber incidents, each per occurrence. | contract 9 |
| The Board can take out all of its data itself in a standard format. | contract 43 |
| The vendor delivers reports of logins, failed logins and security logs. | contract 42 |
| The vendor gives 30 days' notice before an upgrade that may affect the service. | contract 42 |

</details>

## West Virginia Department of Health, patient index

The documents: [contract](https://www.state.wv.us/admin/purchase/Awards/Documents/2026/Q1/A_0506_CMA_MIS2600000001.pdf) and [vendor's bid](https://www.state.wv.us/admin/purchase/Bids/FY2026/B_0506_MIS2600000001_01.pdf).

### Raised by the tool, but wrong or too strong

- Two signing dates and the wage page are blank. The Attorney General box is dated: '2/5/2026' is handwritten in large figures directly under that signature. So the title ('Two signing dates') and the first part of the question are wrong. The rest holds: the vendor's certification is signed with no date, and both boxes on the wage page are empty. Only one signing date is blank.
- Award date is not stated, so the kickoff deadline is unclear. It says the Attorney General approval 'has no date', but 2/5/2026 is written under that signature. Clause 1 makes the signed and approved award document the State's acceptance, so the last needed signature falls on 2/5/2026, the same day as the encumbrance date. What survives is weaker: no page uses the label 'award date', and an order date of 01-22-2026 is also printed.

### Issues it missed

- No page promises a separate test copy of the system or a place for practice loads. Pages: contract 26, 34, 41.
- No page says how a wrong join of two patients is found and undone. Pages: contract 37, 39, 62; proposal 23, 29.
- "AWS" is listed as a data format although it is a cloud service, and the health message standard has no version. Pages: contract 34, 35, 37, 39; proposal 22.
- No page lists the job roles, says which staff will be the eleven users, or says who approves access. Pages: contract 36, 39.
- Every action must be logged, but no page says how long the logs are kept or who reads them. Pages: contract 39, 62.

<details>
<summary>Caught only in part (18)</summary>

| The issue | Pages | Where the tool shows something of it |
| --- | --- | --- |
| The price lines are per unit, but no contract page says how many units the State is buying or what one unit is. | contract 1, 2, 5, 36, 42, 68 to 72; proposal 4 to 8 | Two different yearly prices for licenses and support; Price is counted by people on one page and by records on another; Settle what the price is counted by; Settle the first-year price for licenses, maintenance and support |
| The only page with the vendor's limits is an unsigned "budgetary" quote that ran out on December 30, 2025, before the State placed its order. | contract 1, 2, 8, 22; proposal 31 | Two different yearly prices for licenses and support; Confirm what the vendor's quote covers and whether it still applies |
| No page gives the vendor's hourly or daily rate for work outside the price lines. | contract 10, 26, 28 | Settle in writing which extra charges can apply; Confirm that the vendor's extra charges do not apply |
| The vendor's terms make the State promise not to hand over health or personal data, although patient data is the whole purpose of the system. | contract 17, 18, 27, 34, 59, 65 | Sign the HIPAA addendum and confirm which health fields are shared; Health data list leaves out fields the system must match |
| No page says how vendor staff will get into the State's servers or which checks they must pass first. | contract 13, 25, 41, 42 | Arrange site access, desk space and information for vendor staff; Show the vendor's privacy program, data safeguards and trained staff |
| The State's own document tells agencies to check with the federal funder first, and nothing in the files shows that this was done or who the funder is. | contract 34, 44 | Sign the Federal Funds Addendum and complete the federal checks |
| The vendor asked for four changes to the State's terms, and the contract prints the requests without saying which were accepted. | contract 9, 17, 19, 21; proposal 30 | No go-live date, milestones or finish date; Two different limits on the vendor's liability; Complete the contract file and confirm the contract dates |
| Several documents each claim to win over the others, and no page puts them all in one order. | contract 2, 10, 19, 22, 31, 65 | Complete the contract file and confirm the contract dates |
| The vendor's terms make the project plan part of the contract once agreed, while the State's terms need formal approval of any change. | contract 10, 20, 25, 40 | Only as a line of its list |
| The State's table of clashes points to the wrong vendor clauses and leaves out several that matter most. | contract 17, 18, 26 to 30, 32 | Confirm that the vendor's extra charges do not apply |
| The system must support critical work, but no page covers time out of service, safety copies or bringing data back after a failure. | contract 26, 34, 39; proposal 25 | No numbers for uptime, response times or fix times; Prove matching accuracy, daily volume and system performance |
| The target of 100,000 records a day does not say on which servers or in which hours, and no page sets a speed for the first big load or for a single look-up. | contract 36, 37, 68; proposal 22, 29 | Prove matching accuracy, daily volume and system performance; Prepare the hosting environment, network and browsers to the vendor's specification |
| No page says who sets the match cutoffs, who reviews the unsure matches, or how much work that is. | contract 37; proposal 23 | No project leads or match reviewers are named; Set up patient matching, record types and administrator screens |
| The State says the vendor installs updates, the vendor's terms say the State does, and the deadlines have no starting point. | contract 25, 41; proposal 28 | No numbers for uptime, response times or fix times; Settle who installs each kind of software update; Unclear who does the installation |
| The vendor's license is for internal use only, while results go to many outside systems and another State office runs the servers. | contract 3, 24, 25, 34, 36, 39 | Only as a line of its list |
| The system must meet health privacy law, but no page says what proof is owed before launch, whether stored data must be encrypted, or which duties fall on the State. | contract 39, 61, 63; proposal 25, 26 | Prove HIPAA and HITECH compliance for the chosen hosting style; Sign the HIPAA addendum and confirm which health fields are shared |
| No page says which vendor staff, or from which countries, may see patient data. | contract 13, 61, 65; proposal 19, 27 | Only as a line of its list |
| The Data Bridge, the main place the results go, is called "evolving", with no layout, schedule, owner or price. | contract 22, 34, 39; proposal 25 | Implementation has no task list to judge extra work against; Connect incoming data, outside systems and exports |

</details>

<details>
<summary>Caught (29)</summary>

| The issue | Pages | The tool's question or note |
| --- | --- | --- |
| The documents carry two prices for the same purchase: price lines that add up to $914,950 over four years and a vendor quote that adds up to $516,834. | contract 2, 22, 40, 41, 42, 68 to 72; proposal 3 to 8, 31 | Two different yearly prices for licenses and support; Settle the first-year price for licenses, maintenance and support; Settle the renewal year 1 price for licenses, maintenance and support; Settle the renewal year 2 price for licenses, maintenance and support; Settle the renewal year 3 price for licenses, maintenance and support; Confirm the total contract budget for each year |
| The setup price covers two data sources, while the State names five systems to load and asks for at least ten feeds. | contract 22, 36; proposal 21, 22, 29, 31 | Five data sources are listed, but the price covers two; Settle which of the five data sources get connected |
| The price stops at five million records, and no page says how records are counted, how many the State has, or what going over costs. | contract 22, 25, 29, 37, 68 | Price is counted by people on one page and by records on another; No plan or record counts for moving old patient data; Confirm what the vendor's quote covers and whether it still applies; Settle in writing which extra charges can apply |
| The first paid year begins on February 15, 2026, whether or not the software is in use by then. | contract 1, 2, 4, 8 | No start date for the first paid license and support year |
| No page says when the $98,750 setup fee is due or what must be finished before it is paid. | contract 2, 8, 22, 42 | No one is named to accept the system, and no test |
| The setup is bought under one word, "Implementation", with no list of what the State will receive. | contract 2, 22, 36, 39, 40, 69; proposal 26 | Implementation has no task list to judge extra work against |
| The State requires a reference list of people to match against, but no page says which list, who supplies it, or what it costs. | contract 22, 37, 65; proposal 22, 29, 31 | Reference dataset is not named in any price; Outside software and reference data suppliers are not named |
| The bid's design uses two extra modules and a central connection tool that no price line or specification names. | contract 2, 22, 39; proposal 29, 31 | Reference dataset is not named in any price; Confirm the scope of the Enrich and Share modules and deliver them |
| The vendor's terms depend on a signed Civica Order Form that is in neither file. | contract 10, 22, 23, 24, 28, 29, 31 | Confirm whether a separate Order Form exists; No start date for the first paid license and support year |
| The contract includes an Addendum 1 whose text is in neither file. | contract 2; proposal 9 | Addendum 1 and the Bid Requirements are missing from this copy |
| The signed privacy form lists seven kinds of patient data, while the system must match on nineteen. | contract 36 to 39, 67; proposal 17 | Health data list leaves out fields the system must match; Complete Appendix A, the list of health information covered; Sign the HIPAA addendum and confirm which health fields are shared |
| The vendor's terms count the system as accepted once it is ready or first used, and no page sets a test it must pass. | contract 9, 26, 57 | No one is named to accept the system, and no test; Check every required function and record the acceptance date |
| No page gives the date the system must be in use, and no fixed sum is owed if the vendor is late. | contract 4, 8, 9, 40, 43, 57; proposal 26 | No go-live date, milestones or finish date |
| No page names the State's project manager or says who decides that the work is done. | contract 1, 2, 32, 34, 40 | No project leads or match reviewers are named; No one is named to accept the system, and no test |
| No page says who sizes, buys and sets up the servers and their Windows and SQL Server licenses, or by when. | contract 22, 25, 34, 36, 68 | Hosting environment has no ready date or budget; Prepare the hosting environment, network and browsers to the vendor's specification |
| It is not clear whether the vendor installs the software or only guides State staff while they do it. | contract 36, 39, 69; proposal 26 | Unclear who does the installation; Install the Master Patient Index system in the customer's data center |
| No page says who hands over the files from the five State systems, in what layout, or when. | contract 25, 26, 36 | No plan or record counts for moving old patient data; Arrange site access, desk space and information for vendor staff |
| No page says how many old records are to be loaded, how far back they go, or how often new files will come. | contract 22, 36, 37; proposal 22 | No plan or record counts for moving old patient data; Migrate old and new patient data into the system |
| If the State moves a project date, the vendor's terms let it stop work and charge for the lost days. | contract 9, 17, 25, 28 | Confirm that the vendor's extra charges do not apply; Settle in writing which extra charges can apply |
| Fees paid a year ahead may be lost if the contract ends early, including when State money stops after June 30. | contract 1, 8, 9, 19, 25 | No clear refund of prepaid fees if the contract ends early |
| The documents give different answers on how much the vendor would pay if something goes wrong. | contract 12, 19, 21, 30, 57, 64 | Two different limits on the vendor's liability; Settle the vendor's overall liability limit |
| The renewal years have three different price rules: the same price, five percent more each year, or whatever the vendor's terms allow. | contract 2, 4, 8, 17, 22, 29, 31, 69 to 72; proposal 5 to 8 | Two different yearly prices for licenses and support; Settle the renewal year 1 price for licenses, maintenance and support; Settle the renewal year 2 price for licenses, maintenance and support; Settle the renewal year 3 price for licenses, maintenance and support; Match the vendor's invoices and shipping documents to the contract rules |
| The State requires free help day and night, while the vendor's terms offer weekdays from 8 to 5 and charge 50 percent more outside those hours. | contract 24, 25, 26, 28, 40; proposal 27 | Confirm that round-the-clock support is free, as promised; Settle free technical support around the clock |
| No page says how fast the vendor must answer a call for help or fix a fault. | contract 40, 41; proposal 27 | No numbers for uptime, response times or fix times; Agree on the support description, response times and update deadlines |
| The system must match patients with 95 percent accuracy, but no page says how that is measured or who tests it. | contract 26, 37; proposal 23 | No agreed way to measure 95% matching accuracy; Prove matching accuracy, daily volume and system performance |
| The State wants five hours of training for every user and every new user, while the bid trains trainers who then teach the rest. | contract 26, 41, 68, 70; proposal 28 | Check that the training plan covers every user, not only trainers; Train the 11 users and customer trainers and supply user guides |
| The State asks for no insurance against data leaks or professional mistakes, although the system will hold Social Security numbers. | contract 7, 38, 64, 67 | Cyber insurance is not required, although health data is involved; Insurance proof and lobbying certification are not in this copy |
| The documents give different rules on when the vendor must keep and when it may destroy its copies of patient data. | contract 29, 30, 40, 63, 64; proposal 26, 27 | Vendor's standard terms differ on returning and deleting data; Settle that data is destroyed only after the customer's written authorization; Show the vendor's privacy program, data safeguards and trained staff |
| The State required the support and third party software agreements with the bid, and neither file has them. | contract 24, 27, 41; proposal 28 | Outside software and reference data suppliers are not named; Confirm whether a separate Order Form exists; Sign the WV-96 Addendum and approve the software agreements |

</details>

<details>
<summary>Smaller points (23)</summary>

| The point | Pages | Mark |
| --- | --- | --- |
| The vendor names one person, without a job title, as contact and contract manager, and nobody to lead the setup. | contract 21, 43; proposal 30 | caught |
| The pages differ on whether getting the data back is free, in which format, and how long the State has to ask. | contract 27, 29, 30, 40; proposal 27 | caught |
| Under the vendor's terms one unpaid bill can end the contract and cut off the software within about two months. | contract 1, 19, 28, 29, 39 | in part |
| The bid makes promises that the vendor's own terms say the State may not rely on. | contract 2, 31; proposal 19, 22, 25, 27 | in part |
| The State's terms guarantee that the software fits its purpose, and the vendor's terms deny it. | contract 10, 18, 19, 27 | in part |
| A data leak must be reported to a Department officer who is named only on a web list. | contract 59, 63, 64 | missed |
| The vendor's terms run for at least five years, while the State's contract runs one year with up to three renewals. | contract 4, 20, 22, 24 | in part |
| Each renewal needs the vendor's agreement and a request 30 days ahead, and the State must stop using the software if the contract lapses. | contract 1, 4, 29 | caught |
| The vendor's terms add travel costs, while the State's terms allow no extra fees. | contract 9, 17, 29 | caught |
| Big new versions of the software are not included in the price. | contract 23, 24, 41 | in part |
| The State requires its own data center, while the vendor's documents keep describing a hosted service or an open choice. | contract 22, 24, 34, 36, 69; proposal 25, 26, 28 | in part |
| A pandemic would excuse the vendor from working while the State must keep paying. | contract 32, 36 | in part |
| If someone claims the software copies theirs, the vendor may end the contract at once. | contract 25, 27 | in part |
| The first meeting is due ten business days after the "award", and several dates could be the award. | contract 1, 3, 5, 40 | caught |
| The vendor's terms let it pass the contract to a sister company, while the State's form requires consent. | contract 10, 18, 20, 32 | in part |
| The software may collect technical information for the vendor from inside the State's data center. | contract 25, 26 | in part |
| Federal terms call for a certificate about lobbying, and neither file holds one. | contract 48; proposal 47 | caught |
| One of the required matching fields is a national patient number that does not exist yet. | contract 38; proposal 24 | missed |
| If extra work lifts the contract to $1 million, the vendor must hand in a disclosure of interested parties before working. | contract 14; proposal 3 | in part |
| The documents use different names and addresses for the State's customer and misspell the vendor's name once. | contract 1, 2, 22, 66, 67 | missed |
| No page asks for regular progress reports during the setup. | contract 13, 40 | missed |
| The vendor may use the State's name and logo in its advertising without asking. | contract 28; proposal 37 | in part |
| The State asked for proof of three recent government contracts as main contractor, and the bid's three references give no dates or roles. | contract 35; proposal 19, 20 | in part |

</details>

<details>
<summary>Everything the tool raised (30)</summary>

| Question or note | Mark | Reason |
| --- | --- | --- |
| Two different yearly prices for licenses and support | right | The sums check: 11 x $8,820 plus 11 x $9,730 is $204,050 a year, and four years plus $98,750 is $914,950. The quote adds up to $516,834, so the gap is $398,116. The pay-per-item clause, the 'see attached documents' comment and the 90-day budgetary note are all on the cited pages. |
| Five data sources are listed, but the price covers two | right | The Specifications list five sources, and the quote covers 'the implementation of 2 data sources'. No page names the two or prices the others. |
| Price is counted by people on one page and by records on another | right | 'Number of unique lives' and 'up to 5 million records' both stand, with no price above the limit. Unlimited users and the $0.00 line for added users are read correctly. |
| No start date for the first paid license and support year | right | The Service From and Service To fields are empty, and the vendor's Start Date points to an Order Form that is not in the documents. The contract dates are given, but no page ties the first paid year to them. Payment a year in advance is allowed. |
| Addendum 1 and the Bid Requirements are missing from this copy | right | The award page makes both documents part of the contract. Only the acknowledgement form with Addendum No. 1 checked is in the files. |
| Insurance proof and lobbying certification are not in this copy | right | Neither an insurance certificate nor a lobbying certification is on any page, and both duties are quoted correctly. |
| Reference dataset is not named in any price | right | The Specifications require a curated reference dataset, and the bid says it is chosen after the data is analyzed. The price pages name only software, support and implementation, and the Enrich and Share modules appear only in the architecture overview. Prices are firm and extra fees are barred. |
| No go-live date, milestones or finish date | right | The documents give only the 10 business day kickoff rule and a plan still to be agreed. The conflict table (contract p.17, row 20) mentions the time clause but does not answer the vendor's request to remove it. |
| No one is named to accept the system, and no test | right | Clause 5.8 is the only acceptance rule. No page names a person, a test, a review period or a payment milestone. |
| Hosting environment has no ready date or budget | right | The Office of Technology provides the environment, and the quote excludes hosting. The hardware specification is only promised. No page gives a ready date, a budget or a supplier for the Windows Server and SQL Server licenses. |
| No plan or record counts for moving old patient data | right | Old and new data must be integrated, but the only number is the 5 million record cap. No page assigns export, cleaning or checking. |
| No agreed way to measure 95% matching accuracy | right | The 95% level is required and the vendor answered YES. No page says how it is measured. |
| Health data list leaves out fields the system must match | right | Appendix A lists only name, address, birth date, gender, race, telephone and SSN. The required matching fields also include ethnicity, medical record number and visit dates. Additions need a change order. |
| Unclear who does the installation | right | The vendor offers 'either a guided installation process or ... a full installed environment', and no page records the choice. The point about updates is correct. |
| Confirm that round-the-clock support is free, as promised | right | The Specifications and the bid both promise free 24/7 support, while clauses 5.3 and 10.4 say otherwise. The table row on additional fees is quoted correctly. |
| Confirm that the vendor's extra charges do not apply | right | The travel, cancellation and extra training charges are in the vendor's terms as described. Clause 17 and the comparison table bar extra fees. The table cites Civica clauses 4, 5 and 6, not 10.6 or 10.9, so asking for written confirmation is fair. |
| Renewal request is due 30 days before 2027-02-14 | right | 30 days before 2027-02-14 is 2027-01-15. The approvals, the ban on automatic renewal and the loss of the right to use the software are all on the pages. |
| No numbers for uptime, response times or fix times | right | The only time limits are those for updates. No page gives an uptime level, a response time, a fix time or a service credit. |
| Implementation has no task list to judge extra work against | right | Implementation is one $98,750 line. The pages add only training, support, installation and 2 data sources, with no task list or hours. The Data Bridge connection is required, but no page says who builds it. |
| No project leads or match reviewers are named | right | The documents name a department contact and a vendor contract manager. No page names an Agency Project Manager, a match reviewer or an implementation lead. |
| Confirm whether a separate Order Form exists | small slip | It is true that no Order Form is in the documents. But the terms also send the Start Date, the Annual Fees, the Charges and the usage restrictions to that form, not only the user limit and support description. So 'the main points are covered elsewhere' leaves out items that are still open, such as the start date in P04. |
| Outside software and reference data suppliers are not named | right | Third-party parts and a reference dataset are mentioned, but no supplier or outside terms for this system are given. Microsoft appears in the vendor's terms only as an example of a third-party cost. |
| Vendor's standard terms differ on returning and deleting data | right | The vendor's terms ask for reasonable costs in clause 8.4, and elsewhere offer its standard export format with a 30-day limit. The Specifications require free return in the Agency's format and written authorization before destruction. The item also reports the bid answers that narrow the conflict. |
| No clear refund of prepaid fees if the contract ends early | right | Clause 5.2 refuses refunds, while the WV-96 Addendum limits what the State pays and does not mention money already paid. No other page settles it. |
| Two different limits on the vendor's liability | right | The 125% and 12-month limits both stand, and the clauses that narrow them are cited correctly. A separate $1,000,000 cap for property damage in clause 12.2 is not mentioned, but the WV-96 Addendum removes limits for direct property damage. |
| Cyber insurance is not required, although health data is involved | small slip | The cyber box is unchecked and blank, so the point stands. But 'only general liability insurance ... is required' is not exact: contract p.8 says the vendor 'shall maintain workers' compensation insurance when required'. |
| Two signing dates and the wage page are blank | overstated | The Attorney General box is dated: '2/5/2026' is handwritten in large figures directly under that signature. So the title ('Two signing dates') and the first part of the question are wrong. The rest holds: the vendor's certification is signed with no date, and both boxes on the wage page are empty. Only one signing date is blank. |
| Check that the training plan covers every user, not only trainers | right | Five free hours per user, and the same for new users, is required and promised. The bid delivers them by a train-the-trainer method meant to let the Agency run later sessions. |
| Warranty has no start date or length | right | Clause 28 gives a warranty without a start or a length, and clause 6.1 says only 'within a reasonable time'. |
| Award date is not stated, so the kickoff deadline is unclear | overstated | It says the Attorney General approval 'has no date', but 2/5/2026 is written under that signature. Clause 1 makes the signed and approved award document the State's acceptance, so the last needed signature falls on 2/5/2026, the same day as the encumbrance date. What survives is weaker: no page uses the label 'award date', and an order date of 01-22-2026 is also printed. |

</details>

<details>
<summary>Required deliverables (35)</summary>

| The deliverable | Pages |
| --- | --- |
| Hold the first meeting and agree on a dated schedule with milestones. | contract 40 |
| Run the system on servers that the Office of Technology provides in the State Data Center, sized to the vendor's written advice. | contract 34, 68 |
| Install the software on the State's own premises. | contract 36 |
| Work with Windows Server 2019 or later and SQL Server 2019 or later. | contract 36 |
| Support eleven direct users and allow more to be added. | contract 36 |
| Load old and new data from the five named State systems. | contract 36 |
| Handle at least ten separate data streams. | contract 36 |
| Accept data by direct database connection, flat file, HL7 and AWS. | contract 36, 37 |
| Match people with the help of a reference dataset. | contract 37 |
| Match at least 100,000 patient records a day. | contract 37 |
| Give every patient one unique identifier. | contract 37 |
| Reach at least 95 percent matching accuracy. | contract 37 |
| Let the State set matching rules and trust levels for each data source. | contract 37 |
| Match records without a person when the score is above a cutoff the State sets. | contract 37 |
| Let staff review, accept or reject matches below the cutoff. | contract 37 |
| Use the nineteen required data fields for matching. | contract 37 to 39 |
| Export match results in several formats and ways, including to the Data Bridge. | contract 39 |
| Meet the health privacy laws and show proof when asked. | contract 39, 63 |
| Limit each user to the data and functions of the job. | contract 39 |
| Log all user activity so that tampering shows. | contract 39 |
| Keep detailed records of who opened, changed or merged records and who tried to sign in. | contract 39 |
| Be strong enough for critical work. | contract 39 |
| Offer a guided installation with expert help throughout. | contract 39 |
| Give every user, and every new user, at least five hours of free training. | contract 41 |
| Provide free technical help day and night by phone, email or chat. | contract 40 |
| Install updates at no charge within the set times. | contract 41 |
| List every kind of patient data on the privacy form before it is shared. | contract 67 |
| Report data leaks and suspected security incidents on time. | contract 63, 64 |
| Give the Department access to one person's data, corrections and disclosure lists soon after it asks. | contract 62 |
| Leave ownership of all data with the State and give it all back, free, in the State's format. | contract 40 |
| Destroy data only after written approval and by the federal standard. | contract 40 |
| Carry general liability insurance of at least $1,000,000 per occurrence for the whole contract. | contract 7 |
| Name a contract manager who can be reached in business hours. | contract 21, 43 |
| Hand over the support and third party software agreements for State approval. | contract 41 |
| Get approval from the Purchasing Division and the Attorney General's office before any extra work or cost. | contract 10 |

</details>
