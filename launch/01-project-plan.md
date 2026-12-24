# Project plan

Laserfiche document management system for Cooper City, Florida, September 2025 to March 2026. A dry run on paper, based on the published request, proposal and contract.

## Why the project began

The city keeps its records in DocuWare. DocuWare had bought Fortis, the system several departments used before, so the city had to move there. Staff found the screens hard to use. With turnover and weak rules for filing, documents became hard to find (staff report page [708][background 708]).

Support for DocuWare ended on February 28, 2022. Getting it back would have cost $14,000.00, and without it the city could lose vital records (page [708][background 708]).

The city asked for offers in July 2024 and got six. After two rounds of scoring, staff recommended Laserfiche as a cloud service, for $87,955.25 over three years (pages [708][background 708] to [710][background 710]).

## Goals

| Goal | How it is measured |
| --- | --- |
| People find their records without help. | In the final test, each department looks for five of its own records. The test users also score the screens, and 75 of 100 points are enough. |
| Every file that still opens moves out of DocuWare, and none gets lost. | The files of each department are counted before and after, and 400 of them are compared one by one. |
| Every file has a rule for how long it is kept. | A report lists the files without one. |
| An invoice is paid within ten business days. | The business days from the email to the payment, for 30 invoices from September 2025 and for every invoice after the go-live. |
| The first year stays within $42,365.00, the contract price plus the Forms Portal. | All invoices are added up. |

## Scope

Part of the project:

- The records of seven departments: City Clerk, Human Resources, Finance, Grants Management, Utilities, Parks and Recreation, and Community Development
- Folders, document types, search and rules for how long each type is kept
- Two workflows (invoice approval and records requests), three forms and a public portal
- Training for the 16 people with a license

Not part of it:

- Paper that was never scanned. The staff report plans that project by project (page [710][background 710])
- Building plans and permits on paper, which are being scanned in another project (page [710][background 710])
- Files on the departments' own drives. Each department files what it still needs after the go-live
- Links to ADP, SharePoint and the two CRM systems

## Dates

|  | Planned | Actual | Difference | Why it moved |
| --- | --- | --- | --- | --- |
| Kickoff | Sep 8 | Sep 8 | on time |  |
| Work starts | Oct 6 | Oct 14 | 5 business days later | The request and the contract ask for different insurance. It took until September 22 to settle which list counts, and the certificates have to be in ten days before work starts. |
| Final test starts | Jan 12 | Jan 21 | 6 business days later | The first check of the moved records failed, so the files from Fortis had to be loaded again. |
| Go-live | Feb 2 | Feb 10 | 6 business days later | The first check of the moved records failed, so the files from Fortis had to be loaded again. |
| Project closed | Mar 6 | Mar 13 | 5 business days later | It follows the go-live. |

<picture>
  <source media="(max-width: 600px)" srcset="timeline-phone.svg">
  <img src="timeline.svg" alt="The 45 requirements from the kickoff to the end of the project. Kickoff planned Sep 8, actual Sep 8; Work starts planned Oct 6, actual Oct 14; Final test starts planned Jan 12, actual Jan 21; Go-live planned Feb 2, actual Feb 10; Project closed planned Mar 6, actual Mar 13." width="880">
</picture>

## Who does what

Each requirement has one owner and one person who signs it off.

|  | Side | Part in the project | Owns | Signs off |
| --- | --- | --- | ---: | ---: |
| City project manager | Customer | Runs the project for the city and accepts the contract papers and the plan. | 6 | 15 |
| City Clerk | Customer | Owns the records, accepts everything that touches them and signs off the finished system. | 1 | 11 |
| City Manager | Customer | Signs the contract and its changes, and decides on the go-live. |  | 2 |
| City Commissioners | Customer | Approve the contract. |  | 1 |
| City Attorney's office | Customer | Approves the wording of the contract. | 1 | 1 |
| Risk Manager | Customer | Says which insurance is needed and approves it. | 1 | 2 |
| Accounts Payable | Customer | Checks and pays the invoices. |  | 1 |
| System administrator | Customer | Takes over accounts, rights and settings. |  | 7 |
| Department leads | Customer | One in each of the seven departments. They test with their own records. |  | 3 |
| Vendor project manager | Vendor | Runs the project for the vendor and answers its questions. | 14 | 2 |
| Vendor vice president | Vendor | Signs for the vendor. | 1 |  |
| Vendor business analyst | Vendor | Interviews the departments and writes the findings and the design. | 4 |  |
| Technical engineer | Vendor | Sets up the system and moves the records. | 15 |  |
| Trainer | Vendor | Writes the guides and teaches the four sessions. | 2 |  |

## Who hears from the project

| When | Who | What |
| --- | --- | --- |
| Every Monday | Both project managers | A call about what is late, due or waiting |
| Every Friday | City Manager, department leads and the vendor | The [status note](09-weekly-status.md) with the decisions that are needed |
| When a date moves | Department leads | The new date and the reason, by the next business day |
| During the switch | Everybody with a license | The messages in the [cutover plan](08-cutover-plan.md#who-was-told-what) |

## Risks

| Risk | Mitigation | Owner | What happened |
| --- | --- | --- | --- |
| The vendor's insurance isn't approved in time for the start of work. | Ask which insurance list counts before the kickoff. | Risk Manager | It happened. Work started five business days late. |
| Records get lost or changed in the data move. | Count the files of each department and check 400 records before anybody relies on them. | Technical engineer | It happened. The first check found 5,941 files missing, and the files from Fortis were loaded again before the go-live. |
| DocuWare fails before everything is out. Its support ended in February 2022. | Export all files first, and keep that copy until the second check has passed. | System administrator | It didn't happen. |
| The hours in the price run out. | Compare the hours used with the price on every invoice. | Vendor project manager | The data move needed 14 more hours. Amendment 1 pays for them. |
| Somebody sees personal numbers they shouldn't. | Test with sample numbers before a real record goes into the public portal. | City Clerk | A test on December 15 found a number that stayed readable. The portal wasn't open yet. |
| Files that are added during the move get left behind. | Close DocuWare before the go-live, load what was added since the count and compare again. | Technical engineer | It didn't happen. All 6,118 files arrived. |
| The departments have no time for the final test. | Each department lead names a second person who can step in. | City project manager | It didn't happen. All seven departments tested on both days. |

## Every date in the chart

<details>
<summary>Open the 45 requirements in the order they were planned</summary>

|  | Requirement | Owner | Planned start | Due | Started | Passed |
| --- | --- | --- | --- | --- | --- | --- |
| [R09](07-test-results.md#r09-decide-whether-the-work-needs-more-insurance-or-higher-limits) | Decide whether the work needs more insurance or higher limits | Risk Manager | Sep 8 | Sep 10 | Sep 8 | Sep 23 |
| [R03](07-test-results.md#r03-confirm-in-writing-whether-the-vendor-must-supply-any-bond) | Confirm in writing whether the vendor must supply any bond | City project manager | Sep 8 | Sep 12 | Sep 8 | Sep 9 |
| [R04](07-test-results.md#r04-settle-whether-the-anti-lobbying-certification-applies-and-file-it-if-so) | Settle whether the anti-lobbying certification applies, and file it if so | Vendor project manager | Sep 8 | Sep 12 | Sep 8 | Sep 9 |
| [R05](07-test-results.md#r05-settle-whether-the-vendor-must-help-with-state-or-federal-reimbursement-forms) | Settle whether the vendor must help with state or federal reimbursement forms | Vendor project manager | Sep 8 | Sep 12 | Sep 8 | Sep 9 |
| [R13](07-test-results.md#r13-settle-whether-year-2-and-year-3-support-costs-extra) | Settle whether Year 2 and Year 3 support costs extra | Vendor project manager | Sep 8 | Sep 12 | Sep 8 | Sep 12 |
| [R14](07-test-results.md#r14-settle-whether-the-vendor-must-repay-reimbursement-money-the-customer-is-denied) | Settle whether the vendor must repay reimbursement money the customer is denied | Vendor project manager | Sep 8 | Sep 12 | Sep 8 | Sep 9 |
| [R38](07-test-results.md#r38-settle-whether-the-vendor-must-report-restricted-telecom-equipment) | Settle whether the vendor must report restricted telecom equipment | Vendor project manager | Sep 8 | Sep 12 | Sep 8 | Sep 9 |
| [R39](07-test-results.md#r39-settle-whether-telecom-equipment-reports-need-a-follow-up-on-actions-taken) | Settle whether telecom equipment reports need a follow-up on actions taken | Vendor project manager | Sep 8 | Sep 12 | Sep 8 | Sep 9 |
| [R01](07-test-results.md#r01-fill-in-the-contracts-missing-dates-and-names-and-assemble-the-full-file) | Fill in the contract's missing dates and names and assemble the full file | City project manager | Sep 8 | Sep 17 | Sep 8 | Sep 17 |
| [R02](07-test-results.md#r02-correct-the-request-number-in-the-clause-that-ranks-the-contract-documents) | Correct the request number in the clause that ranks the contract documents | City Attorney's office | Sep 8 | Sep 17 | Sep 10 | Sep 16 |
| [R06](07-test-results.md#r06-file-the-vendors-company-forms-registrations-and-permits) | File the vendor's company forms, registrations and permits | Vendor project manager | Sep 8 | Sep 19 | Sep 8 | Sep 18 |
| [R10](07-test-results.md#r10-get-the-vendors-insurance-filed-and-approved-by-the-risk-manager) | Get the vendor's insurance filed and approved by the Risk Manager | Vendor project manager | Sep 11 | Sep 25 | Sep 23 | Oct 3 |
| [R11](07-test-results.md#r11-get-every-subcontractor-and-any-disposal-site-approved-before-use) | Get every subcontractor and any disposal site approved before use | Vendor project manager | Sep 11 | Sep 25 | Sep 23 | Sep 26 |
| [R15](07-test-results.md#r15-agree-on-one-corrected-price-schedule-for-all-three-years) | Agree on one corrected price schedule for all three years | Vendor project manager | Sep 15 | Sep 19 | Sep 15 | Sep 19 |
| [R19](07-test-results.md#r19-name-the-vendors-project-staff-and-show-they-are-cleared-to-work) | Name the vendor's project staff and show they are cleared to work | Vendor project manager | Sep 18 | Sep 26 | Sep 18 | Sep 25 |
| [R07](07-test-results.md#r07-return-the-vendor-signed-agreement-with-the-other-required-documents) | Return the vendor-signed agreement with the other required documents | Vendor vice president | Sep 22 | Sep 24 | Sep 22 | Sep 24 |
| [R16](07-test-results.md#r16-decide-which-value-added-products-and-larger-portals-to-buy) | Decide which value-added products and larger portals to buy | City project manager | Sep 22 | Sep 26 | Sep 22 | Sep 26 |
| [R08](07-test-results.md#r08-get-the-agreement-approved-signed-for-the-customer-and-exchanged) | Get the agreement approved, signed for the customer and exchanged | City Clerk | Sep 24 | Sep 30 | Sep 24 | Sep 30 |
| [R12](07-test-results.md#r12-issue-the-notice-to-proceed-and-agree-on-the-missing-start-deadline) | Issue the notice to proceed and agree on the missing start deadline | City project manager | Oct 1 | Oct 6 | Oct 7 | Oct 14 |
| [R20](07-test-results.md#r20-get-the-project-plan-schedule-and-risk-assessment-approved) | Get the project plan, schedule and risk assessment approved | Vendor project manager | Oct 6 | Oct 17 | Oct 14 | Oct 24 |
| [R21](07-test-results.md#r21-assess-current-records-and-systems-and-present-the-findings) | Assess current records and systems and present the findings | Vendor business analyst | Oct 20 | Nov 7 | Oct 27 | Nov 14 |
| [R17](07-test-results.md#r17-set-up-monthly-invoices-that-accounts-payable-can-check-and-pay) | Set up monthly invoices that Accounts Payable can check and pay | Vendor project manager | Nov 3 | Dec 12 | Nov 3 | Dec 10 |
| [R22](07-test-results.md#r22-deliver-recommendations-on-retention-cost-legal-risk-and-change) | Deliver recommendations on retention, cost, legal risk and change | Vendor business analyst | Nov 10 | Nov 14 | Nov 14 | Nov 20 |
| [R23](07-test-results.md#r23-deliver-the-requirements-analysis-solution-design-and-test-plan) | Deliver the requirements analysis, solution design and test plan | Vendor business analyst | Nov 10 | Nov 21 | Nov 5 | Nov 21 |
| [R24](07-test-results.md#r24-set-up-the-hosted-system-and-open-it-on-all-devices) | Set up the hosted system and open it on all devices | Technical engineer | Nov 24 | Nov 26 | Nov 24 | Nov 26 |
| [R25](07-test-results.md#r25-set-up-folders-templates-versions-and-everyday-document-tools) | Set up folders, templates, versions and everyday document tools | Technical engineer | Dec 1 | Dec 3 | Dec 1 | Dec 3 |
| [R45](07-test-results.md#r45-put-the-support-update-and-warranty-terms-in-writing) | Put the support, update and warranty terms in writing | Vendor project manager | Dec 1 | Dec 19 | Dec 1 | Dec 19 |
| [R27](07-test-results.md#r27-set-up-search-by-document-details-text-and-spoken-words) | Set up search by document details, text and spoken words | Technical engineer | Dec 3 | Dec 5 | Dec 3 | Dec 5 |
| [R40](07-test-results.md#r40-set-up-user-licenses-sign-in-rules-and-permissions) | Set up user licenses, sign-in rules and permissions | Technical engineer | Dec 4 | Dec 9 | Dec 4 | Dec 9 |
| [R26](07-test-results.md#r26-confirm-whether-common-searches-can-run-from-a-search-toolbar) | Confirm whether common searches can run from a search toolbar | Technical engineer | Dec 8 | Dec 9 | Dec 8 | Dec 8 |
| [R36](07-test-results.md#r36-show-files-can-be-imported-stored-and-taken-out-again) | Show files can be imported, stored and taken out again | Technical engineer | Dec 8 | Dec 10 | Dec 8 | Dec 10 |
| [R28](07-test-results.md#r28-set-up-scanning-and-automatic-capture-of-paper-and-files) | Set up scanning and automatic capture of paper and files | Technical engineer | Dec 8 | Dec 11 | Dec 8 | Dec 11 |
| [R31](07-test-results.md#r31-connect-microsoft-office-e-signature-and-other-business-systems) | Connect Microsoft Office, e-signature and other business systems | Technical engineer | Dec 8 | Dec 12 | Dec 8 | Dec 12 |
| [R32](07-test-results.md#r32-set-up-records-management-with-retention-holds-and-destruction) | Set up records management with retention, holds and destruction | Technical engineer | Dec 10 | Dec 16 | Dec 10 | Dec 19 |
| [R35](07-test-results.md#r35-move-existing-records-into-the-new-system) | Move existing records into the new system | Technical engineer | Dec 10 | Jan 9 | Dec 10 | Jan 20 |
| [R41](07-test-results.md#r41-turn-on-the-advanced-audit-trail-and-activity-reports) | Turn on the Advanced Audit Trail and activity reports | Technical engineer | Dec 11 | Dec 16 | Dec 11 | Dec 15 |
| [R30](07-test-results.md#r30-set-up-the-electronic-forms-designer-and-form-routing) | Set up the electronic forms designer and form routing | Technical engineer | Dec 11 | Dec 17 | Dec 11 | Dec 17 |
| [R29](07-test-results.md#r29-build-the-agreed-workflows-and-set-up-the-workflow-designer) | Build the agreed workflows and set up the workflow designer | Technical engineer | Dec 11 | Dec 23 | Dec 11 | Dec 23 |
| [R42](07-test-results.md#r42-show-that-stored-shared-and-printed-documents-are-protected) | Show that stored, shared and printed documents are protected | Technical engineer | Dec 12 | Dec 18 | Dec 12 | Dec 18 |
| [R33](07-test-results.md#r33-set-up-the-read-only-public-portal) | Set up the read-only public portal | Technical engineer | Dec 17 | Dec 23 | Dec 17 | Dec 23 |
| [R37](07-test-results.md#r37-deliver-written-guidelines-for-keeping-converting-and-destroying-records) | Deliver written guidelines for keeping, converting and destroying records | Vendor business analyst | Jan 5 | Jan 14 | Jan 5 | Jan 14 |
| [R43](07-test-results.md#r43-deliver-the-training-plans-guides-and-learning-modules) | Deliver the training plans, guides and learning modules | Trainer | Jan 5 | Jan 14 | Jan 5 | Jan 15 |
| [R18](07-test-results.md#r18-decide-which-extra-classes-services-and-storage-to-buy) | Decide which extra classes, services and storage to buy | City project manager | Jan 5 | Jan 16 | Jan 5 | Jan 16 |
| [R34](07-test-results.md#r34-complete-the-final-test-and-put-the-city-wide-system-in-service) | Complete the final test and put the city-wide system in service | City project manager | Jan 12 | Feb 4 | Jan 21 | Feb 12 |
| [R44](07-test-results.md#r44-train-administrators-end-users-and-the-customers-own-trainers) | Train administrators, end users and the customer's own trainers | Trainer | Jan 15 | Jan 23 | Jan 22 | Feb 4 |

</details>

[background 708]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=708
[background 710]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=710
