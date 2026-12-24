# Does it ask what vendors ask?

Before vendors bid on public work, they send in questions about the request, and the agency publishes them all with its answers. Two of those lists became a test. The tool read the same requests, and its questions were compared with the vendors'.

| | Licensing system, first version | Licensing system, with the new step | Permitting portal |
| --- | ---: | ---: | ---: |
| Pages the tool read | 44 | 44 | 37 |
| Questions vendors asked about the work | 60 | 60 | 254 |
| Asked | 4 | 25 | 82 |
| Asked in part | 4 | 18 | 91 |
| Missed | 52 | 17 | 81 |
| Raised only by the new step | 0 | 35 | 61 |
| Entries on the tool's own list | 30 | 50 | 53 |
| Of those, held up on the pages | not checked | not checked | 52 |

## What the first result changed

The vendors wanted counts and facts: how many records have to move, which forms are in use, how many people work in the system and what each of them may do. The tool looked for conflicts, missing dates, money and who decides. It asked 4 of their 60 questions.

So it got one more step. After the list of requirements is done, it goes through every one of them again and asks for the facts the work needs and no page gives. A question about a subject the vendors had in mind now looks like this one from the licensing request:

> How large is your current licensing database, in gigabytes? Which version of Oracle does it run on? In which file formats can its data be exported?

On the licensing request the older steps raised 8 questions in both readings, and the new step added 35. Those questions had shown what the step has to do, so the second column only says that it works there. The permitting portal is the test. The code was frozen before the 254 questions were sorted and before the tool read the request. There the older steps raised 112 questions, and the new step added 61.

In the tables an asterisk marks an entry from the new step. A question counts for that step only when neither reader names an older entry.

## How it was done

1. The tool got the request and the contract terms, without the vendors' questions and the answers.
2. Every question about the work or the contract terms counts, also when several vendors asked the same thing. Questions about the bid itself don't count, like deadlines, forms and the budget. The same goes for questions whose answer only points back to a page of the request. The list was fixed before the tool read a page.
3. Two AI readers marked each question without knowing whose list was whose. Where they differ, the lower mark counts.
4. For the permitting portal, two more readers looked up everything the tool had raised on the pages. Again the lower verdict counts.

The marks mean:

- **Asked:** the answer to one of the tool's questions would also answer the vendor's.
- **Asked in part:** the tool asks about the same gap, but the answer would leave part of the vendor's question open.
- **Missed:** anything else.

The numbers and pages in the tables are those of the published files.

## Permitting portal

[The request, the questions and the answers](https://www.state.wv.us/admin/purchase/Awards/Documents/2026/Q1/A_0201_CMA_SEC2600000001.pdf). The tool read pages 4 to 40, the questions are on pages 45 to 102.

The request charges $10,000 for each day the portal isn't live after January 1, 2027 (page 19). The first question on the tool's list was what has to work for that, and for which agencies. Two vendors asked the same in numbers 162 and 215, and the state answered that the request doesn't define it.

About a third of the 81 questions the tool missed are about the vendor's own offer. Vendors wanted to know whether a system built on Salesforce, a team abroad or a certain security certificate would be accepted.

<details>
<summary>Asked (82)</summary>

| No. | Page | What the vendor asked | What the tool raised |
| --- | --- | --- | --- |
| 7 | 46 | Which other systems must the solution connect to? | Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \* |
| 15 | 48 | How many permit types and yearly permits does each department have? | Yearly number of applications, renewals and changes is not given \*; No list or count of the permits the portal must include |
| 18 | 49 | Which payment processing vendors does the State use, and which need connecting? | Digital wallet names no payment provider or fee rules; Permit fees and the accounting link are not given \* |
| 19 | 49 | What other software platforms must the solution connect to? | Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \* |
| 22 | 49 | Does the agency want a ready made product or one developed after award? | Unclear if the portal is custom-built or licensed |
| 24 | 50 | Should an actual permit system be custom developed or ready made? | Unclear if the portal is custom-built or licensed |
| 25 | 50 | Which existing permit systems need connecting, and can they exchange data? | Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \* |
| 26 | 50 | Is there a preferred digital wallet or payment provider for fees? | Digital wallet names no payment provider or fee rules |
| 28 | 50 | Must an existing document management system be used, or a new one proposed? | How long permit records are kept during the contract, and in which system \* |
| 40 | 55 | How many internal staff and external portal users must be supported? | No count of agency, field or public users |
| 43 | 56 | Which channels, such as email or text, are required for notifications? | Which events send notices, and how phones are reached \* |
| 44 | 56 | Which old systems are in use, and will their data move to Salesforce? | Existing agency systems are not listed or marked keep or replace; No page says whether existing permit records must be moved |
| 57 | 59 | What are the expected project start date and desired launch date? | The final signed cover page and award document are not in this copy; No dated steps lead up to the January 1, 2027 go-live |
| 62 | 60 | Does historical data need to be migrated? | No page says whether existing permit records must be moved |
| 68 | 63 | Do any records, such as licenses or permits, require renewal? | Yearly number of applications, renewals and changes is not given \* |
| 70 | 64 | How many digital and paper records must be migrated? | No page says whether existing permit records must be moved; Format, size and age of existing permit records are not given \* |
| 71 | 64 | What are all the permit and license types to be digitized? | No list or count of the permits the portal must include |
| 72 | 64 | Which SSO solution does the State currently use? | State sign-on product and who it covers are not named \* |
| 82 | 67 | Which vendor's software does the State use for Single Sign On? | State sign-on product and who it covers are not named \* |
| 86 | 68 | Which payment vendor is expected, or can vendors provide their own? | Digital wallet names no payment provider or fee rules |
| 90 | 69 | Which existing permitting and licensing systems should be connected first? | Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \* |
| 92 | 70 | Will the portal use existing sign in accounts or need a new system? | How public users sign up and prove who they are \*; State sign-on product and who it covers are not named \* |
| 93 | 70 | How important is it that agencies change forms and fees without vendors? | Staff roles and what each may do are not listed \* |
| 99 | 71 | Which cybersecurity standards must the vendor's solution meet? | FedRAMP level, full security list and accessibility standard are not stated |
| 102 | 72 | Which permits must be included in the first release, or MVP? | No list or count of the permits the portal must include |
| 105 | 73 | Are there standard platforms for connecting systems that vendors should use? | Data and access method for each system connection are not given \* |
| 115 | 75 | Can you share any policies on AI use and security? | Limits and sources for the AI assistant are not given \*; FedRAMP level, full security list and accessibility standard are not stated |
| 126 | 77 | How much legacy data and paper must be migrated, in what formats and locations? | Format, size and age of existing permit records are not given \*; No page says whether existing permit records must be moved |
| 131 | 79 | What support hours and problem resolution times does the State expect? | Service targets have no numbers, and the service agreement is missing; Who takes the first call from a user is not stated \* |
| 136 | 80 | Is there an existing text message service, or must the vendor provide one? | Which events send notices, and how phones are reached \* |
| 139 | 81 | What time must be tracked, such as how long applications take? | Times to track and permit decision deadlines are not given \* |
| 143 | 81 | Are there requirements for storing, accessing, or keeping documents? | How long permit records are kept during the contract, and in which system \*; Which application details are private and which are public \* |
| 144 | 81 | What existing tools for connecting systems and moving data can we use? | Data and access method for each system connection are not given \* |
| 145 | 82 | What is "the State's Single Sign-On Solution"? | State sign-on product and who it covers are not named \* |
| 147 | 82 | Will data be imported, and how many tables, records, and how much volume? | No page says whether existing permit records must be moved; Format, size and age of existing permit records are not given \* |
| 151 | 82 | Is customer support part of the solution, and through which channels? | Who takes the first call from a user is not stated \* |
| 155 | 83 | How many external users are expected to have public portal accounts? | No count of agency, field or public users |
| 159 | 83 | How many inspections are performed on average? | Inspection types, checklists, volumes and devices are not given \* |
| 162 | 84 | What counts as a successful launch, and must all permits be live to avoid penalties? | "Live" is not defined, but lateness costs $10,000.00 a day |
| 163 | 84 | Can the State list all in scope licenses, permits, and connectable systems? | No list or count of the permits the portal must include; Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \* |
| 166 | 85 | What can the State tell us about its current single sign on system? | State sign-on product and who it covers are not named \* |
| 167 | 85 | How will payments be processed, and must we connect to the State's processor? | Digital wallet names no payment provider or fee rules |
| 168 | 85 | What payment system connection is required? | Digital wallet names no payment provider or fee rules; Permit fees and the accounting link are not given \* |
| 174 | 86 | When is the project expected to start after contract award? | The final signed cover page and award document are not in this copy |
| 177 | 86 | How many permits, licenses, and approvals do the nine agencies process monthly? | Yearly number of applications, renewals and changes is not given \* |
| 178 | 87 | How many State employees and external users will need access? | No count of agency, field or public users |
| 181 | 87 | Which single sign on system must the portal integrate with? | State sign-on product and who it covers are not named \* |
| 182 | 87 | Which other state systems and payment gateways must the portal connect to? | Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \*; Digital wallet names no payment provider or fee rules |
| 183 | 87 | Is there one required statewide payment gateway, or several payment processors? | Digital wallet names no payment provider or fee rules |
| 192 | 88 | How much data, from how many old systems and formats, must be migrated? | No page says whether existing permit records must be moved; Format, size and age of existing permit records are not given \* |
| 196 | 89 | Are phased rollouts acceptable if everything is finished by January 1, 2027? | Order in which agencies start before the January 1, 2027 deadline is not given \* |
| 206 | 90 | Will agencies send nightly files or live data, or must portals be rebuilt? | Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \* |
| 207 | 91 | How many applications do the agencies receive daily, and currently? | Yearly number of applications, renewals and changes is not given \*; No page says whether existing permit records must be moved |
| 212 | 91 | What are the recovery time, data loss, and service level expectations? | Service targets have no numbers, and the service agreement is missing |
| 213 | 91 | How many LPI programs will the system integrate with or replace? | No list or count of the permits the portal must include; Existing agency systems are not listed or marked keep or replace |
| 215 | 92 | Can the State formally define what "live" means? | "Live" is not defined, but lateness costs $10,000.00 a day |
| 216 | 92 | Can each of the 7 agencies list the permits to be included? | No list or count of the permits the portal must include |
| 226 | 93 | When is the expected contract start date? | The final signed cover page and award document are not in this copy |
| 230 | 93 | Are workflows standard across license types, or do they vary significantly? | Approval steps for each permit are not described \* |
| 236 | 94 | Are there limits on AI use, and must the assistant be multilingual? | Limits and sources for the AI assistant are not given \* |
| 238 | 95 | How long must draft applications be kept before they expire? | How public users sign up and prove who they are \* |
| 240 | 95 | What devices do inspectors use, and will they attach photos or video? | Inspection types, checklists, volumes and devices are not given \* |
| 245 | 95 | Does the State have an integration platform, or should vendors propose one? | Data and access method for each system connection are not given \* |
| 249 | 96 | Is Microsoft or Google primary for email, calendar, and single sign on? | State sign-on product and who it covers are not named \*; Which agencies use Google, which use Microsoft, and for what \* |
| 251 | 96 | What are the business hours, and are there periods when changes are banned? | Business hours and no-change periods are not given \* |
| 253 | 96 | How many systems, and which ones, will be replaced or integrated? | Existing agency systems are not listed or marked keep or replace |
| 257 | 97 | What is the planned project start date after contract award? | The final signed cover page and award document are not in this copy |
| 259 | 97 | Will the State allow a phased rollout, or require full statewide launch? | Order in which agencies start before the January 1, 2027 deadline is not given \* |
| 260 | 97 | Are more than the nine listed agencies confirmed to join initially? | Which agencies may join later, and when, is not given \* |
| 261 | 97 | Will the first release include all permit types or only priority ones? | No list or count of the permits the portal must include |
| 262 | 97 | Will existing permit systems be integrated or replaced, and which exist? | Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \* |
| 263 | 97 | Must vendors use an existing State gateway or middleware for system connections? | Data and access method for each system connection are not given \* |
| 264 | 98 | Which single sign on and State cloud environments must be used? | State sign-on product and who it covers are not named \*; The move to the customer's cloud has no details |
| 267 | 98 | Will the portal store personal, payment, or other legally protected data? | Which application details are private and which are public \* |
| 273 | 98 | Which phone systems do inspectors prefer, and should notifications include texts? | Inspection types, checklists, volumes and devices are not given \*; Which events send notices, and how phones are reached \* |
| 274 | 99 | Must the digital wallet connect with existing State payment services? | Digital wallet names no payment provider or fee rules |
| 280 | 99 | What licenses and permits does each department issue, and how many yearly? | No list or count of the permits the portal must include; Yearly number of applications, renewals and changes is not given \* |
| 282 | 99 | Can the State provide workflow diagrams for each agency? | Approval steps for each permit are not described \* |
| 293 | 101 | What does "all data security requirements" include? | FedRAMP level, full security list and accessibility standard are not stated |
| 298 | 101 | Which existing permit systems must connect, and can they already exchange data? | Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \* |
| 299 | 101 | Is there a preferred digital wallet or payment provider for fees? | Digital wallet names no payment provider or fee rules |
| 301 | 102 | Must an existing document system be used, or should vendors propose one? | How long permit records are kept during the contract, and in which system \* |

</details>

<details>
<summary>Asked in part (91)</summary>

| No. | Page | What the vendor asked | What the tool raised |
| --- | --- | --- | --- |
| 2 | 45 | When will proposals be evaluated, and when should work start for January 2027? | The final signed cover page and award document are not in this copy |
| 8 | 46 | What data must be migrated, and does the January 2027 deadline apply? | No page says whether existing permit records must be moved; Format, size and age of existing permit records are not given \* |
| 9 | 46 | How much time will end user training need before launch, considering holidays? | Training has no number of sessions, people or places |
| 14 | 48 | When will all nine agencies move to the new system and retire old ones? | Order in which agencies start before the January 1, 2027 deadline is not given \*; Existing agency systems are not listed or marked keep or replace |
| 16 | 48 | Must the solution be custom built, or can vendors use their own cloud? | The move to the customer's cloud has no details; Unclear if the portal is custom-built or licensed |
| 17 | 49 | Which electronic plan review software is used, and must it be connected? | Existing agency systems are not listed or marked keep or replace |
| 23 | 49 | Is a full permit system wanted, or only oversight of the existing one? | Existing agency systems are not listed or marked keep or replace |
| 27 | 50 | How many internal and public users are expected at the same time? | No count of agency, field or public users |
| 29 | 50 | How many internal staff will attend training or train others? | Training has no number of sessions, people or places; No count of agency, field or public users |
| 37 | 53 | Can software services skip the requirement to move into State cloud accounts? | The move to the customer's cloud has no details |
| 38 | 54 | What does 3 tier outage reporting require, and are Salesforce outages included? | Service targets have no numbers, and the service agreement is missing |
| 39 | 55 | Must the permitting portal support multiple languages? | Limits and sources for the AI assistant are not given \* |
| 41 | 55 | Does ongoing support include updating reports, security settings, or both? | Staff roles and what each may do are not listed \*; Service targets have no numbers, and the service agreement is missing |
| 42 | 56 | Are there branding, accessibility or design guidelines vendors must follow? | FedRAMP level, full security list and accessibility standard are not stated |
| 45 | 56 | What does digital wallet mean, and is new payment processing needed? | Digital wallet names no payment provider or fee rules |
| 47 | 57 | What does the "Call Center Support" pricing item cover? | Who takes the first call from a user is not stated \* |
| 58 | 60 | Which systems must the software connect with, and for what uses? | Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \* |
| 66 | 63 | Does the data include active projects or open permits? | No page says whether existing permit records must be moved; Order in which agencies start before the January 1, 2027 deadline is not given \* |
| 67 | 63 | Will open applications need to be closed in OpenGov or the current system? | Order in which agencies start before the January 1, 2027 deadline is not given \* |
| 69 | 64 | Does the data include scanned documents, such as PDFs or images? | Format, size and age of existing permit records are not given \* |
| 73 | 64 | Will the State consider a more feasible approach for the 12 month timeline? | "Live" is not defined, but lateness costs $10,000.00 a day; Order in which agencies start before the January 1, 2027 deadline is not given \* |
| 74 | 65 | How many APIs are there, and how complex is each? | Data and access method for each system connection are not given \* |
| 81 | 67 | Is StateRAMP acceptable instead of FedRAMP, and if not, which level? | FedRAMP level, full security list and accessibility standard are not stated |
| 91 | 69 | Does the State have a preferred technology or hosting setup? | The move to the customer's cloud has no details |
| 96 | 71 | Will old data need cleaning or restructuring before migration? | Format, size and age of existing permit records are not given \*; No page says whether existing permit records must be moved |
| 98 | 71 | What training and change support is expected for agency staff? | Training has no number of sessions, people or places |
| 104 | 72 | Which sign in and payment systems are required, and what must be reused? | State sign-on product and who it covers are not named \*; How public users sign up and prove who they are \*; Digital wallet names no payment provider or fee rules |
| 106 | 73 | Which permitting agencies offer live APIs, with specifications and environments? | Data and access method for each system connection are not given \* |
| 109 | 73 | Can you confirm ADA Title II, language access, and reading level requirements? | FedRAMP level, full security list and accessibility standard are not stated |
| 111 | 74 | What uptime, speed, recovery, monitoring, and logging requirements must the system meet? | Service targets have no numbers, and the service agreement is missing |
| 116 | 75 | How does the existing portal relate to the new one requested? | Existing agency systems are not listed or marked keep or replace |
| 117 | 75 | What are the technical details and tools of the target cloud environment? | The move to the customer's cloud has no details |
| 118 | 76 | How can a shared vendor software service meet migration and state ownership requirements? | The move to the customer's cloud has no details; Unclear if the portal is custom-built or licensed |
| 119 | 76 | What old permitting systems do the 7 agencies use, and how can they connect? | Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \* |
| 121 | 76 | What single sign on technology and provider are used, and how are applications added? | State sign-on product and who it covers are not named \* |
| 122 | 76 | Does single sign on verify and log in both staff and public users? | How public users sign up and prove who they are \*; State sign-on product and who it covers are not named \* |
| 123 | 77 | Which other statewide systems, besides Google and Microsoft email, must we integrate with? | Data and access method for each system connection are not given \*; How long permit records are kept during the contract, and in which system \* |
| 124 | 77 | Which mobile management platform, devices, and operating system versions must inspectors' app support? | Inspection types, checklists, volumes and devices are not given \* |
| 125 | 77 | Can you share current permit processes, and how much customization is allowed? | Approval steps for each permit are not described \* |
| 133 | 79 | Will the $10,000 daily penalties allow time to fix problems and excusable delays? | No customer project lead or dates for customer tasks |
| 134 | 79 | Is 500 internal users firm, and how should additional users be priced? | No count of agency, field or public users |
| 137 | 80 | What portal and permitting systems are used now, and what are their biggest gaps? | Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \* |
| 138 | 80 | What help should the AI assistant give, and at which process steps? | Limits and sources for the AI assistant are not given \* |
| 140 | 81 | What information is collected during inspections, and how is it collected? | Inspection types, checklists, volumes and devices are not given \* |
| 141 | 81 | What existing notification and communication preference systems can the solution use? | Which events send notices, and how phones are reached \* |
| 142 | 81 | What existing document creation and management systems can the solution use? | How long permit records are kept during the contract, and in which system \* |
| 146 | 82 | What existing payment and refund systems can the solution use? | Digital wallet names no payment provider or fee rules; Permit fees and the accounting link are not given \* |
| 152 | 83 | How many internal and external users are expected, and how long is access needed? | No count of agency, field or public users |
| 153 | 83 | How many permits of each type are processed yearly, now and over 5 years? | Yearly number of applications, renewals and changes is not given \* |
| 156 | 83 | Will field inspectors use the mobile app, and how many dispatchers need access? | No count of agency, field or public users; Staff roles and what each may do are not listed \* |
| 157 | 83 | Which systems must the portal connect to, from which vendors, and why? | Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \* |
| 158 | 83 | How many permits and licenses are issued each year on average? | Yearly number of applications, renewals and changes is not given \* |
| 160 | 84 | Will penalty dates move if the start is delayed beyond the vendor's control? | No customer project lead or dates for customer tasks |
| 176 | 86 | Is a configurable existing product acceptable, or is fully custom software preferred? | Unclear if the portal is custom-built or licensed |
| 180 | 87 | What technology or paper processes support permitting today? | Existing agency systems are not listed or marked keep or replace; Format, size and age of existing permit records are not given \* |
| 185 | 87 | What data must be migrated, and how many paper records might need scanning? | Format, size and age of existing permit records are not given \*; No page says whether existing permit records must be moved |
| 186 | 88 | Who must work onsite in West Virginia, where, and for how long? | Who needs a background check, and how long it takes, is not given \*; Training has no number of sessions, people or places |
| 190 | 88 | Should hosting be vendor provided FedRAMP software service or the State's own cloud? | The move to the customer's cloud has no details |
| 193 | 89 | How much paper must be digitized, and must the vendor do the scanning? | No page says whether existing permit records must be moved; Format, size and age of existing permit records are not given \* |
| 197 | 89 | Are milestone payment percentages fixed, or can vendors propose another schedule? | No schedule for build invoices and no deadline to pay |
| 202 | 90 | Do access roles differ across internal agencies, external agencies, and the public? | Staff roles and what each may do are not listed \* |
| 204 | 90 | Can applications span agencies, and who on a project can see them all? | Rules for finding which permits a person needs are missing \*; How public users sign up and prove who they are \*; Which application details are private and which are public \* |
| 214 | 91 | Are damages waived for uncontrollable delays past the January 1, 2027 launch? | No customer project lead or dates for customer tasks |
| 218 | 92 | How many licensed users are there for each role? | Staff roles and what each may do are not listed \*; No count of agency, field or public users |
| 220 | 92 | Is onsite work required, or can the project be done remotely? | Who needs a background check, and how long it takes, is not given \*; Training has no number of sessions, people or places |
| 222 | 93 | How many external users are there by role, and how often logging in? | No count of agency, field or public users |
| 227 | 93 | What permit systems exist, and must their data be moved or replaced? | Existing agency systems are not listed or marked keep or replace; No page says whether existing permit records must be moved |
| 228 | 93 | How many users are expected across the public, businesses, and staff? | No count of agency, field or public users |
| 229 | 93 | Can the State list all license types and ways to qualify? | No list or count of the permits the portal must include |
| 232 | 94 | Is a separate West Virginia instance on our external software cloud acceptable? | The move to the customer's cloud has no details |
| 234 | 94 | Are security roles already defined, or should the vendor help define them? | Staff roles and what each may do are not listed \* |
| 235 | 94 | What application statuses must be tracked, and do they vary by permit? | Approval steps for each permit are not described \* |
| 239 | 95 | Is time tracked by step or permit, with deadline timers or reports? | Times to track and permit decision deadlines are not given \* |
| 241 | 95 | What exactly must the inspection module do while offline? | Inspection types, checklists, volumes and devices are not given \* |
| 242 | 95 | Are there existing text and email providers, and who controls message templates? | Which events send notices, and how phones are reached \* |
| 243 | 95 | Are digital signatures required, and are there file size or type limits? | Signature rules for applications and permits are not given \*; Number and format of application forms are not given \* |
| 244 | 95 | Which existing systems must connect, and will technical documentation and access be provided? | Existing agency systems are not listed or marked keep or replace; Data and access method for each system connection are not given \* |
| 246 | 96 | Will systems be integrated first or judged individually, and which may be replaced? | Existing agency systems are not listed or marked keep or replace |
| 247 | 96 | How many trainers per agency, and is training onsite, virtual, or mixed? | Training has no number of sessions, people or places |
| 250 | 96 | Will local governments join, and how many new agencies are expected yearly? | Which agencies may join later, and when, is not given \* |
| 266 | 98 | Will the State or the vendor provide hosting during development? | The move to the customer's cloud has no details |
| 269 | 98 | How much old data and paper records must be digitized? | No page says whether existing permit records must be moved; Format, size and age of existing permit records are not given \* |
| 271 | 98 | Are federal system connections expected, and must accessibility meet WCAG 2.1 or 2.2? | FedRAMP level, full security list and accessibility standard are not stated |
| 272 | 98 | Which languages and mobile or laptop devices must be supported? | Inspection types, checklists, volumes and devices are not given \*; Limits and sources for the AI assistant are not given \* |
| 281 | 99 | What systems does each agency use, and which still use paper? | Existing agency systems are not listed or marked keep or replace; Number and format of application forms are not given \*; Format, size and age of existing permit records are not given \* |
| 289 | 100 | What are examples of how public portal time tracking would be used? | Times to track and permit decision deadlines are not given \* |
| 294 | 101 | What does three tier outage reporting mean? | Service targets have no numbers, and the service agreement is missing |
| 296 | 101 | Is a full permit system wanted, or oversight and fraud detection over existing ones? | Existing agency systems are not listed or marked keep or replace |
| 297 | 101 | Should a permit system be custom built or bought off the shelf? | Unclear if the portal is custom-built or licensed |
| 300 | 102 | How many internal and public users will use the system at once? | No count of agency, field or public users |
| 302 | 102 | How many internal staff will be trained, including as trainers? | Training has no number of sessions, people or places; No count of agency, field or public users |

</details>

<details>
<summary>Missed (81)</summary>

| No. | Page | What the vendor asked |
| --- | --- | --- |
| 3 | 45 | Must the solution itself be FedRAMP compliant, or only the hosting provider? |
| 4 | 45 | Will the State accept a SaaS solution hosted on Microsoft Azure? |
| 5 | 45 | What are the requirements for a digital wallet? |
| 10 | 46 | Is the State open to different project milestones? |
| 11 | 47 | Will the new system include complaint and enforcement management? |
| 12 | 47 | Which plan review system is used now, and could it be replaced? |
| 13 | 47 | Is the State interested in vendors managing the live system's administration? |
| 31 | 51 | Are there minimum requirements for the number or type of project staff? |
| 32 | 51 | Will project staff work onsite, remotely, or both? |
| 35 | 52 | Will the State buy and maintain the necessary Salesforce licenses? |
| 36 | 52 | Does Salesforce Shield Encryption meet the State's encryption requirements? |
| 48 | 57 | Is scanning paper records part of implementation or an optional service? |
| 49 | 58 | Can cyber insurance coverage be lowered, or proof provided at award? |
| 59 | 60 | Can overseas staff do development or support if data stays in the US? |
| 61 | 60 | Is FedRAMP authorized hosting enough, or are SOC 2 and StateRAMP acceptable? |
| 63 | 61 | What are the goals for converting historical data? |
| 64 | 62 | How does the State hope to use the historical data? |
| 65 | 62 | Will old data be used for reference or for processing transactions? |
| 75 | 65 | How many manual processes will be replaced, and does training reflect that? |
| 80 | 66 | Must vendors accept credit cards, and what share of payments would be cards? |
| 83 | 67 | What digital wallet features does the State mean, with examples? |
| 84 | 67 | Would the State accept software that is only available in the cloud? |
| 85 | 68 | Does project management interface mean the delivered system or tracking tools? |
| 87 | 68 | How does the portal fit the State's broader digital government strategy? |
| 88 | 69 | Must all agencies share one look, or can they keep unique branding and workflows? |
| 89 | 69 | Will shared data be governed centrally or by each agency? |
| 94 | 70 | Should the vendor conduct new research with applicants, inspectors and agency staff? |
| 95 | 70 | Are there State requirements beyond WCAG 2.2 AA, such as translation? |
| 97 | 71 | Which performance measures, such as permit turnaround time, should dashboards show? |
| 100 | 72 | Will the portal later connect to business registration, tax or mapping systems? |
| 101 | 72 | Is this a one time build or a multiyear modernization partnership? |
| 103 | 72 | Are county and city permits in scope, and which localities go first? |
| 107 | 73 | Can agencies without APIs use temporary automation bridges in the first release? |
| 108 | 73 | What data sharing agreements or templates exist to speed exchange between agencies? |
| 110 | 74 | Is a headless content management system acceptable for managing multiple agencies' content? |
| 112 | 74 | Which performance measures will determine success, and are current baselines available? |
| 120 | 76 | Will we inherit the State's cloud security approval or must we obtain one? |
| 127 | 77 | What is the State's long term vision for data governance across agencies? |
| 128 | 78 | What maximum delay is acceptable for "real time" data exchange between agencies? |
| 129 | 78 | Has the State researched business and staff users, and can it share findings? |
| 130 | 78 | Will the State or vendor create training content and provide the learning platform? |
| 132 | 79 | Is the digital wallet for stored money, licenses, or outside wallet apps? |
| 135 | 80 | Is there an existing Microsoft email server, or must the vendor provide email? |
| 148 | 82 | What existing data migration tools can the solution use? |
| 149 | 82 | What existing backup and recovery tools can the solution use? |
| 150 | 82 | What existing software build and deployment tools can the solution use? |
| 164 | 84 | Will the vendor be solely responsible for building each agency's forms? |
| 165 | 84 | Will the vendor's analysis replace the analysis the State already completed? |
| 169 | 85 | Does the FedRAMP security requirement apply only to hosting? |
| 175 | 86 | Does the 3 year term include implementation, given the January 1, 2027 launch? |
| 179 | 87 | Is support for multiple languages required in the public portal or internal application? |
| 184 | 87 | Does West Virginia have a preferred AI vendor or AI strategy? |
| 187 | 88 | Can development or support staff be located nearshore or offshore? |
| 191 | 88 | Does maintenance cover only bug fixes, or also enhancements, security patches, and updates? |
| 201 | 90 | What are the "internal agency components" of the dashboard: screens, forms, or fields? |
| 205 | 90 | How many agencies are in scope, given the cost sheet and RFP conflict? |
| 208 | 91 | Does real time data exchange mean user chat or connecting backend systems? |
| 209 | 91 | Will uploaded documents require OCR? |
| 210 | 91 | Will the portal or the backend system apply business rules? |
| 211 | 91 | Will training cover permit rules too, and who writes that content? |
| 217 | 92 | How can the contractor get an uncooperative agency to share needed information? |
| 223 | 93 | Will the State accept solutions built on Salesforce? |
| 224 | 93 | Can offshore staff develop if sensitive data stays in the US, inaccessible? |
| 233 | 94 | Is one shared dashboard or separate agency dashboards required, with design standards? |
| 237 | 94 | Will users see internal review comments or only general status updates? |
| 248 | 96 | Does the State own a learning system, and must content be SCORM compliant? |
| 252 | 96 | Which project method and management tools does the State prefer? |
| 258 | 97 | Is launch preferred before the January 1, 2027 legal deadline? |
| 265 | 98 | Are there limits or preferences on public cloud providers during development? |
| 268 | 98 | Is there a State data governance framework, or should vendors propose one? |
| 270 | 98 | How fast is permit and license data expected to grow each year? |
| 275 | 99 | Should training be tailored to each user role? |
| 276 | 99 | Will help with change management and user adoption be wanted after launch? |
| 277 | 99 | Should the vendor provide on demand training portals for staff and public? |
| 278 | 99 | Should the vendor propose a detailed handover plan for contract end? |
| 290 | 100 | What does a self paced, on demand learning platform mean? |
| 291 | 101 | Must all work, including support after launch, be done in the US? |
| 292 | 101 | What does the State consider a digital wallet? |
| 295 | 101 | How does early sandbox access differ from early production access? |
| 304 | 102 | Are there minimum staffing requirements for implementation and ongoing support? |
| 305 | 102 | Will project staff work onsite, remotely, or both, including after launch? |

</details>

### What the tool raised itself

52 of the 53 entries on the tool's list held up. The checkers marked a wrong detail in seven of those. They had a text copy of the scans, and in four of the seven the page itself shows that the tool was right.

| What the tool raised | What the checkers said | What the page shows |
| --- | --- | --- |
| The vendor's company name is spelled three ways | Wrong. It's one name, written by hand. | One name on pages 27, 28 and 39, hard to read. |
| The final signed cover page and award document are not in this copy | The signature has another date than the tool says. | Page 39 has the tool's date, 12/3/25. |
| The vendor's bid and any addenda are missing from this copy | The signature has another date than the tool says. | Page 39 has the tool's date, 12/3/25. |
| Key features are written as "should", not "must" | Item 4.2.2.2 makes training a must. | Item 4.2.2.2 on page 32 is about the project method. Training is a "should" on page 31. |
| No schedule for build invoices and no deadline to pay | Nothing shows that this is an open end contract. | The box for it on page 16 is checked. |
| Service targets have no numbers, and the service agreement is missing | The tool calls uptime and recovery required. | Both are a "should" on page 31. |
| Inspection types, checklists, volumes and devices are not given | Page 6 is cited and says nothing about inspections. | The line cited there explains the word "must". |
| Business hours and no-change periods are not given | Page 6 is cited and says nothing about business hours. | The line cited there explains the word "must". |

## Licensing system

[The request, the questions and the answers](https://www.state.wv.us/admin/purchase/Awards/Documents/2026/Q4/10152026%20CMA%200945%20BOM2700000001.pdf). The tool read pages 3 to 46, the questions are on pages 50 to 71.

With the new step:

<details>
<summary>Asked (25)</summary>

| No. | Page | What the vendor asked | What the tool raised |
| --- | --- | --- | --- |
| 2 | 50 | How many of the 17 staff will use the system, by role? | User roles: people in each role and their rights not given \* |
| 5 | 50 | When would the Board ideally like the system to go live? | Go-live: wanted day, order of launch and quiet times not given \* |
| 10 | 51 | What old databases, file formats, and data sizes must be moved? | Records to move: size, version, export format and links not given \*; Electronic documents to move: number, size and location not given \* |
| 15 | 52 | Can the contract be renewed, or is 5 years the maximum? | Contract length is five years or six and a half years |
| 18 | 53 | Which systems must connect, and is each data exchange one-way or two-way? | Connections: full list, exact data and launch needs not given \*; Everyday tools the customer wants to keep are not named \* |
| 19 | 54 | Must VeriDoc and medical board connections be included at initial launch? | Connections: full list, exact data and launch needs not given \* |
| 20 | 54 | How many license applications and renewals are processed each year? | Yearly volumes and renewal dates not given \* |
| 22 | 54 | Can the Board list all reports the new system must recreate? | Reports and data exports: full list and number not given \* |
| 23 | 55 | Must stored documents be moved, and where and how are they indexed? | Electronic documents to move: number, size and location not given \* |
| 29 | 56 | Do the 5 maintenance years start after the 18 month implementation or immediately? | Contract length is five years or six and a half years; Paid Year 1 of support, warranty and hosting has no start date |
| 30 | 56 | About how many internal staff users will the system need? | User roles: people in each role and their rights not given \* |
| 34 | 57 | What format is the old data in, such as Oracle or HTML? | Records to move: size, version, export format and links not given \* |
| 36 | 57 | Are other outside tools, like video storage or legal databases, expected to connect? | Connections: full list, exact data and launch needs not given \*; Everyday tools the customer wants to keep are not named \* |
| 37 | 58 | Which outside systems, such as VeriDoc, must connect during implementation? | Connections: full list, exact data and launch needs not given \* |
| 42 | 59 | Do unchecked boxes mean the contract has no Liquidated Damages? | Preset damages clause has a blank amount and reason |
| 50 | 61 | How many license and application types, including renewals, should be included? | Application and renewal forms: number and list not given \*; License and credential types: sub-types, statuses and rules not given \* |
| 55 | 63 | Are the four listed connections complete, and is each one-way or two-way? | Connections: full list, exact data and launch needs not given \* |
| 74 | 67 | Should data be pulled from connected systems, sent to them, or both? | Connections: full list, exact data and launch needs not given \* |
| 77 | 67 | Where are documents currently stored? | Electronic documents to move: number, size and location not given \* |
| 79 | 68 | How many gigabytes or terabytes of data must be moved? | Records to move: size, version, export format and links not given \*; Electronic documents to move: number, size and location not given \* |
| 81 | 68 | What format and database technology does the current system use? | Records to move: size, version, export format and links not given \* |
| 82 | 68 | Are there rules for how long data must be kept or archived? | How long each kind of record is kept is not given \* |
| 84 | 69 | Which specific reports must the new system recreate or add? | Reports and data exports: full list and number not given \* |
| 88 | 69 | What user roles are expected, and how many users are in each? | User roles: people in each role and their rights not given \* |
| 89 | 69 | How many users in total need training? | User roles: people in each role and their rights not given \*; Training has no number of sessions, length or audience |

</details>

<details>
<summary>Asked in part (18)</summary>

| No. | Page | What the vendor asked | What the tool raised |
| --- | --- | --- | --- |
| 4 | 50 | What is the target timeline for signing the contract and starting work? | Cover page with contract dates and state signatures is missing; Go-live: wanted day, order of launch and quiet times not given \* |
| 6 | 51 | Is phased implementation acceptable, and in what order should processes launch? | Go-live: wanted day, order of launch and quiet times not given \* |
| 16 | 53 | Will Board staff or the vendor make system changes after launch? | User roles: people in each role and their rights not given \* |
| 17 | 53 | About how many standard email and letter templates must be automated? | Letters, certificates and email templates: list not given \* |
| 35 | 57 | Will the state give access to the current system to plan data migration? | Nobody is named to arrange or pay for the current provider's help |
| 38 | 58 | Are there blackout periods or other rules for system updates? | Go-live: wanted day, order of launch and quiet times not given \* |
| 46 | 60 | How much data must move, in what form, and is it accurate? | Records to move: size, version, export format and links not given \*; Electronic documents to move: number, size and location not given \*; No cleanup owner or check method for the moved data |
| 49 | 61 | Must physicians and staff sign in through Active Directory? | Staff sign-in service: name and users not given \* |
| 53 | 62 | Is the 18 month deadline firm or just a target? | Go-live: wanted day, order of launch and quiet times not given \* |
| 54 | 63 | Is 32 the exact current count of staff users needing licenses? | User roles: people in each role and their rights not given \* |
| 56 | 63 | What license types exist, how many hold each, and which online functions apply? | Application and renewal forms: number and list not given \*; License and credential types: sub-types, statuses and rules not given \*; Yearly volumes and renewal dates not given \* |
| 57 | 64 | What reports and letters are required, and who runs them from where? | Letters, certificates and email templates: list not given \*; Reports and data exports: full list and number not given \* |
| 73 | 67 | Must the vendor build APIs, and do standard specifications exist? | Connections: full list, exact data and launch needs not given \* |
| 75 | 67 | What payment functions does E-Gov provide, and are other financial systems involved? | Connections: full list, exact data and launch needs not given \*; Fees and payment rules not given \*; Everyday tools the customer wants to keep are not named \* |
| 78 | 68 | Is there a preferred digital signature tool, or can vendors propose one? | Everyday tools the customer wants to keep are not named \* |
| 80 | 68 | How many years of historical data must be moved? | Older historical data may not be in the fixed price; Records to move: size, version, export format and links not given \* |
| 85 | 69 | Is Single Sign-On required, and which identity provider does the State use? | Staff sign-in service: name and users not given \* |
| 94 | 70 | Can offshore workers configure, report, and test if data stays in the US? | Remote work by vendor staff during setup is not fully stated \* |

</details>

<details>
<summary>Missed (17)</summary>

| No. | Page | What the vendor asked |
| --- | --- | --- |
| 24 | 55 | Is the random audit for Continuing Education or other purposes? |
| 28 | 56 | Which audit processes must the system support, including audit trails and sampling? |
| 43 | 59 | Will other agencies use this contract, and how would that work? |
| 45 | 60 | Can an email list of several people serve as the security contact? |
| 47 | 60 | What sources report disciplinary cases, and must they approve or reject changes? |
| 48 | 61 | Will the Board share current processing times for applications and complaints? |
| 60 | 64 | Is mobile field inspection needed, and how many devices and forms? |
| 68 | 66 | Does the State prefer a particular cloud hosting platform? |
| 69 | 66 | What tools for connecting systems does the State use or prefer? |
| 70 | 66 | Does the State use or expect an Enterprise Service Bus? |
| 71 | 66 | What Extract, Transform, Load tool does the State use or recommend? |
| 72 | 67 | Does the current system offer APIs, and are they read-only or read/write? |
| 76 | 67 | Does the State have an Electronic Document Management System, and which one? |
| 83 | 68 | What reporting or business analysis tools does the State use or recommend? |
| 91 | 70 | Can licensing and document management be one combined solution or stay separate? |
| 92 | 70 | Must the system support letter templates and track communications with applicants? |
| 95 | 70 | Must the vendor provide Tier 1 help desk, or can the Board? |

</details>

The first version:

<details>
<summary>Asked (4)</summary>

| No. | Page | What the vendor asked | What the tool raised |
| --- | --- | --- | --- |
| 5 | 50 | When would the Board ideally like the system to go live? | Go-live deadline has no calendar date in this copy and names only the database |
| 15 | 52 | Can the contract be renewed, or is 5 years the maximum? | Contract length is five years or six and a half years |
| 29 | 56 | Do the 5 maintenance years start after the 18 month implementation or immediately? | Contract length is five years or six and a half years; Paid Year 1 of support, warranty and hosting has no start date |
| 42 | 59 | Do unchecked boxes mean the contract has no Liquidated Damages? | Preset damages clause has a blank amount and reason |

</details>

<details>
<summary>Asked in part (4)</summary>

| No. | Page | What the vendor asked | What the tool raised |
| --- | --- | --- | --- |
| 4 | 50 | What is the target timeline for signing the contract and starting work? | Cover page with contract dates and state signatures is missing |
| 35 | 57 | Will the state give access to the current system to plan data migration? | Nobody is named to arrange or pay for the current provider's help |
| 80 | 68 | How many years of historical data must be moved? | Older historical data may not be in the fixed price |
| 89 | 69 | How many users in total need training? | Training has no number of sessions, length or audience |

</details>

<details>
<summary>Missed (52)</summary>

| No. | Page | What the vendor asked |
| --- | --- | --- |
| 2 | 50 | How many of the 17 staff will use the system, by role? |
| 6 | 51 | Is phased implementation acceptable, and in what order should processes launch? |
| 10 | 51 | What old databases, file formats, and data sizes must be moved? |
| 16 | 53 | Will Board staff or the vendor make system changes after launch? |
| 17 | 53 | About how many standard email and letter templates must be automated? |
| 18 | 53 | Which systems must connect, and is each data exchange one-way or two-way? |
| 19 | 54 | Must VeriDoc and medical board connections be included at initial launch? |
| 20 | 54 | How many license applications and renewals are processed each year? |
| 22 | 54 | Can the Board list all reports the new system must recreate? |
| 23 | 55 | Must stored documents be moved, and where and how are they indexed? |
| 24 | 55 | Is the random audit for Continuing Education or other purposes? |
| 28 | 56 | Which audit processes must the system support, including audit trails and sampling? |
| 30 | 56 | About how many internal staff users will the system need? |
| 34 | 57 | What format is the old data in, such as Oracle or HTML? |
| 36 | 57 | Are other outside tools, like video storage or legal databases, expected to connect? |
| 37 | 58 | Which outside systems, such as VeriDoc, must connect during implementation? |
| 38 | 58 | Are there blackout periods or other rules for system updates? |
| 43 | 59 | Will other agencies use this contract, and how would that work? |
| 45 | 60 | Can an email list of several people serve as the security contact? |
| 46 | 60 | How much data must move, in what form, and is it accurate? |
| 47 | 60 | What sources report disciplinary cases, and must they approve or reject changes? |
| 48 | 61 | Will the Board share current processing times for applications and complaints? |
| 49 | 61 | Must physicians and staff sign in through Active Directory? |
| 50 | 61 | How many license and application types, including renewals, should be included? |
| 53 | 62 | Is the 18 month deadline firm or just a target? |
| 54 | 63 | Is 32 the exact current count of staff users needing licenses? |
| 55 | 63 | Are the four listed connections complete, and is each one-way or two-way? |
| 56 | 63 | What license types exist, how many hold each, and which online functions apply? |
| 57 | 64 | What reports and letters are required, and who runs them from where? |
| 60 | 64 | Is mobile field inspection needed, and how many devices and forms? |
| 68 | 66 | Does the State prefer a particular cloud hosting platform? |
| 69 | 66 | What tools for connecting systems does the State use or prefer? |
| 70 | 66 | Does the State use or expect an Enterprise Service Bus? |
| 71 | 66 | What Extract, Transform, Load tool does the State use or recommend? |
| 72 | 67 | Does the current system offer APIs, and are they read-only or read/write? |
| 73 | 67 | Must the vendor build APIs, and do standard specifications exist? |
| 74 | 67 | Should data be pulled from connected systems, sent to them, or both? |
| 75 | 67 | What payment functions does E-Gov provide, and are other financial systems involved? |
| 76 | 67 | Does the State have an Electronic Document Management System, and which one? |
| 77 | 67 | Where are documents currently stored? |
| 78 | 68 | Is there a preferred digital signature tool, or can vendors propose one? |
| 79 | 68 | How many gigabytes or terabytes of data must be moved? |
| 81 | 68 | What format and database technology does the current system use? |
| 82 | 68 | Are there rules for how long data must be kept or archived? |
| 83 | 68 | What reporting or business analysis tools does the State use or recommend? |
| 84 | 69 | Which specific reports must the new system recreate or add? |
| 85 | 69 | Is Single Sign-On required, and which identity provider does the State use? |
| 88 | 69 | What user roles are expected, and how many users are in each? |
| 91 | 70 | Can licensing and document management be one combined solution or stay separate? |
| 92 | 70 | Must the system support letter templates and track communications with applicants? |
| 94 | 70 | Can offshore workers configure, report, and test if data stays in the US? |
| 95 | 70 | Must the vendor provide Tier 1 help desk, or can the Board? |

</details>
