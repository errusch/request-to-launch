# Test results

Laserfiche document management system for Cooper City, Florida, September 2025 to March 2026. A dry run on paper, based on the published request, proposal and contract.

The 45 requirements have 285 checks. 249 passed the first time and 17 passed after a fix. 14 weren't needed, and 5 can only be run after the project.

## Defects

|  | Severity | What was wrong | Cause | Fix | Found | Closed |
| --- | --- | --- | --- | --- | --- | --- |
| D01<br>[R24](07-test-results.md#r24-set-up-the-hosted-system-and-open-it-on-all-devices) | Low | An install on a scanning computer stopped and waited for a server address. | The settings file for unattended installs had no address in it. | The address is in the file. | Nov 25 | Nov 26 |
| D02<br>[R25](07-test-results.md#r25-set-up-folders-templates-versions-and-everyday-document-tools) | Medium | The template for permits accepted a permit number that was one digit short. | The field had no format. | The field takes the two forms of number the city has used. The old permits were checked against them. | Dec 2 | Dec 3 |
| D03<br>[R27](07-test-results.md#r27-set-up-search-by-document-details-text-and-spoken-words) | Medium | A search for words in a scanned letter didn't find the letter. | The system wasn't reading the text of scanned files in that folder. | It reads every folder now, and the test files were read again. | Dec 4 | Dec 5 |
| D04<br>[R40](07-test-results.md#r40-set-up-user-licenses-sign-in-rules-and-permissions) | High | A user who did nothing for 15 minutes was still signed in. | The limit was set for the web version and not for the desktop program. | The limit is set in both. | Dec 5 | Dec 9 |
| D05<br>[R40](07-test-results.md#r40-set-up-user-licenses-sign-in-rules-and-permissions) | High | A read-only user could see a pay field of Human Resources. | The field took its rights from the folder above it. | The field has rights of its own. | Dec 5 | Dec 9 |
| D06<br>[R36](07-test-results.md#r36-show-files-can-be-imported-stored-and-taken-out-again) | Medium | Sticky notes were gone after a folder was exported and imported again. | The export was set to leave notes out. | Notes are part of every export. | Dec 9 | Dec 10 |
| D07<br>[R28](07-test-results.md#r28-set-up-scanning-and-automatic-capture-of-paper-and-files) | Low | Blank back pages stayed in the scan. | On thin paper the print of the front shows through, and the page counted as written on. | The limit for a blank page is higher, tested with 50 thin sheets. | Dec 9 | Dec 11 |
| D08<br>[R31](07-test-results.md#r31-connect-microsoft-office-e-signature-and-other-business-systems) | Low | Emails from Outlook arrived without their sender and date. | The fields of the add-on weren't matched to the template. | All five fields are matched. | Dec 11 | Dec 12 |
| D09<br>[R41](07-test-results.md#r41-turn-on-the-advanced-audit-trail-and-activity-reports) | High | A user could export a document without giving a reason. | The rule covered one of the two user groups. | The rule covers both groups. | Dec 12 | Dec 15 |
| D10<br>[R32](07-test-results.md#r32-set-up-records-management-with-retention-holds-and-destruction) | High | A policy that had been replaced kept its old closing date. | The rule had no step for replaced records. | All rules were rebuilt with that step, and the City Clerk checked them again. | Dec 12 | Dec 19 |
| D11<br>[R30](07-test-results.md#r30-set-up-the-electronic-forms-designer-and-form-routing) | Medium | A form that was sent back for a correction reached nobody. | Nobody was assigned to the step that returns a form. | It goes back to the person who sent it. | Dec 15 | Dec 17 |
| D12<br>[R42](07-test-results.md#r42-show-that-stored-shared-and-printed-documents-are-protected) | High | A social security number at the edge of a page stayed readable. | The project team had set the search area to stop half an inch before the edge. | The search covers the whole page. | Dec 15 | Dec 18 |
| D13<br>[R29](07-test-results.md#r29-build-the-agreed-workflows-and-set-up-the-workflow-designer) | Medium | A task that was past its time stayed with the same person. | The timer counted weekend days and ran out on a Sunday, when nothing is sent. | The timer counts business days. The second test failed too. The reminder went back to the person who was already late. It goes to the department lead now. | Dec 18 | Dec 23 |
| D14<br>[R33](07-test-results.md#r33-set-up-the-read-only-public-portal) | High | A hidden folder still came up in the search of the public portal. | The search list has to be rebuilt after a folder is hidden, and the setup steps didn't say so. | Hiding a folder rebuilds the list now. | Dec 19 | Dec 23 |
| D15<br>[R35](07-test-results.md#r35-move-existing-records-into-the-new-system) | High | 5,941 of 403,030 files were missing, and 11 of 400 sampled records had a wrong type or date. The limit is 4. | Files from Fortis only carry a code for their document type. For 35,584 of them the type was taken from the name of the cabinet, which didn't always match. The other 5,622 were in cabinets without a clear name, and the new system refused them. A table in the old Fortis database explains the codes, but it wasn't on the export list both sides had approved. The last 319 files were damaged in DocuWare already. | The table was exported, and its codes were matched to the new document types. The first copies were taken out, and all 41,206 files from Fortis were loaded again. The 319 damaged files are public records too, so they are kept in a closed folder with a list. | Jan 8 | Jan 20 |
| D16<br>[R34](07-test-results.md#r34-complete-the-final-test-and-put-the-city-wide-system-in-service) | Medium | Human Resources couldn't find its forms by employee number. | The number was on the form but not in the search list. | The number is in the search list. | Jan 28 | Feb 4 |
| D17<br>[R34](07-test-results.md#r34-complete-the-final-test-and-put-the-city-wide-system-in-service) | Medium | The test users gave the screens 68 of 100 points. The agreed score is 75. | Everybody started on a page with every folder of the city. | Each department starts in its own folder, with its three most used searches. The second score was 81. | Jan 28 | Feb 4 |

## Final test by the departments (UAT)

The department leads picked records of their own from January 21 on, and the test users were trained on January 26 and 27. On Jan 28 people from each department took a document through all 7 functions. What failed was tested again on Feb 4. After the go-live, on Feb 12, each department did the same once more in the live system, and every step worked.

| Department | Scan | File | Index | Search | Workflow | Archive | Retention |
| --- | --- | --- | --- | --- | --- | --- | --- |
| City Clerk | passed | passed | passed | passed | passed | passed | passed |
| Human Resources | passed | passed | passed | failed, [D16](07-test-results.md#defects), passed Feb 4 | passed | passed | passed |
| Finance | passed | passed | passed | passed | passed | passed | passed |
| Grants Management | passed | passed | passed | passed | passed | passed | passed |
| Utilities | passed | passed | passed | passed | passed | passed | passed |
| Parks and Recreation | passed | passed | passed | passed | passed | passed | passed |
| Community Development | passed | passed | passed | passed | passed | passed | passed |

### One test case in full

The test user in Human Resources ran it with the paper form of somebody who had moved to a new address.

|  | Function | What the test user does | What should happen | Jan 28 | Feb 4 |
| --- | --- | --- | --- | --- | --- |
| 1 | Scan | Scan both pages of the form. | Both pages are straight and can be read. | passed |  |
| 2 | File | Put the scan into the folder of Human Resources. | Only Human Resources and the City Clerk can open it. | passed |  |
| 3 | Index | Choose the type Personnel file and save without an employee number. Then enter the number. | The system only saves it with the number, and names it from its details. | passed |  |
| 4 | Search | Search for the form by the employee number. | It comes up in under a minute. | failed, [D16](07-test-results.md#defects) | passed |
| 5 | Workflow | Open the records request in the task list, add the form and pass it on. | The City Clerk is next, and the request shows who passed it on and when. | passed |  |
| 6 | Archive | Export the form as PDF/A and open the copy. | The copy looks like the paper and has all its details. | passed |  |
| 7 | Retention | Look up how long the form is kept. | 25 fiscal years after the last day of work, because the person is in the state's retirement system. | passed |  |

## Every requirement and its checks

### R01 Fill in the contract's missing dates and names and assemble the full file

Signed off by the City Attorney's office on Sep 17, 2025. Proof: Complete contract file with an index and the corrected pages.

<details>
<summary>5 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R01.1 | Passes when a reader sees a full start date on the first page and an end date that is the last day of month 36 or another date both sides agreed on. | request pages [903][request 903], [963][request 963]; contract pages [712][contract 712], [713][contract 713] | Passed Sep 17 |
| R01.2 | Passes when a reader opens the agreement and sees a full award date that matches the record of the award. | request pages [899][request 899], [962][request 962]; contract page [713][contract 713] | Passed Sep 17 |
| R01.3 | Passes when a reader finds the names of the services and the specifications in the scope clause and no error text. | request pages [962][request 962], [963][request 963]; contract page [713][contract 713] | Passed Sep 17 |
| R01.4 | Passes when both sides have agreed on the due, proposal and opening dates, and the bid record matches them. | request pages [898][request 898], [962][request 962]; proposal page [771][proposal 771]; contract pages [712][contract 712], [713][contract 713] | Passed Sep 17 |
| R01.5 | Passes when a reader finds in one file the agreement, both appendixes, the request, its addenda and attachments, the sealed bid package, the Commission award with proposal form and the proposal dated August 8, 2024. | request pages [922][request 922], [942][request 942]; proposal page [772][proposal 772]; contract pages [712][contract 712], [713][contract 713], [722][contract 722], [723][contract 723] | Passed Sep 17 |

</details>

### R02 Correct the request number in the clause that ranks the contract documents

Signed off by the city project manager on Sep 16, 2025. Both sides signed the corrected page that day. The agreement itself followed on September 24 and 30. Proof: Corrected page or signed amendment.

<details>
<summary>1 check</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R02.1 | Passes when a reader sees the same request number in both clauses of the signed documents. | contract pages [712][contract 712], [713][contract 713] | Passed Sep 16 |

</details>

### R03 Confirm in writing whether the vendor must supply any bond

Signed off by the vendor project manager on Sep 9, 2025. Proof: Written confirmation from the customer.

<details>
<summary>1 check</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R03.1 | Passes when both sides have agreed in writing whether a bond is needed, and the contract file matches that answer. | request pages [920][request 920], [941][request 941] | Passed Sep 9 |

</details>

### R04 Settle whether the anti-lobbying certification applies, and file it if so

Signed off by the city project manager on Sep 9, 2025. Proof: Certification, or a note that it is not needed.

<details>
<summary>1 check</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R04.1 | Passes when both sides have agreed in writing whether the federal grant rules apply and, if they do, the award is checked against the filing level and the certification is on file if the award reaches it. | request pages [922][request 922], [926][request 926], [969][request 969] | Passed Sep 9 |

</details>

### R05 Settle whether the vendor must help with state or federal reimbursement forms

Signed off by the city project manager on Sep 9, 2025. Proof: Written answer and any completed reimbursement forms.

<details>
<summary>1 check</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R05.1 | Passes when both sides have agreed in writing whether the federal grant rules apply and, if they do, the customer asks for help with a reimbursement form and receives the vendor's completed part. | request pages [922][request 922], [923][request 923], [969][request 969] | Passed Sep 9 |

</details>

### R06 File the vendor's company forms, registrations and permits

Signed off by the city project manager on Sep 18, 2025. 3 checks passed later, the last one on Feb 12, 2026. Proof: Vendor file with a checklist of forms, registrations and permits.

<details>
<summary>6 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R06.1 | Passes when the file holds a statement that has not passed December 31 of its filing year, with any changes reported before the contract was made. | request page [949][request 949] | Passed Sep 18 |
| R06.2 | Passes when the file holds a certificate from the Department of State dated before the vendor did business in Florida, or the signed form with the reason for an exemption checked. | request page [952][request 952]; contract page [712][contract 712] | Passed Sep 18 |
| R06.3 | Passes when a reader sees the vendor's certification, checks the state's lists and finds neither the vendor nor its affiliates. | request pages [916][request 916], [969][request 969]; contract page [720][contract 720] | Passed Sep 18 |
| R06.4 | Passes when the vendor shows its E-Verify registration and records of its use during the contract. | request page [917][request 917]; contract page [720][contract 720] | Passed Oct 31. It had to wait for the records of the first month. |
| R06.5 | Passes when the customer's vendor file holds a completed W-9 and proof of liability insurance, with the insurance proof received before the project starts. | request page [942][request 942]; contract page [716][contract 716] | Passed Oct 3. The proof of insurance had to wait for the answer on the insurance list (P05). |
| R06.6 | Passes when both sides have agreed on the list of licenses and permits needed for work on customer property, each is on file and paid by the vendor, no insurance cost was charged to the customer, and the work complies with county and city building requirements and the Florida Building Code. | request pages [920][request 920], [965][request 965]; contract page [715][contract 715] | Passed Feb 12. It had to wait for the finished work. |

</details>

### R07 Return the vendor-signed agreement with the other required documents

Signed off by the City Clerk on Sep 24, 2025. Proof: Agreement signed by the vendor and the notary page.

<details>
<summary>1 check</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R07.1 | Passes when the customer checks the agreement and sees the vendor's signature, the notary statement and every required document. | request pages [941][request 941], [942][request 942]; contract page [724][contract 724] | Passed Sep 24 |

</details>

### R08 Get the agreement approved, signed for the customer and exchanged

Signed off by the City Commissioners on Sep 30, 2025. Proof: Fully signed agreement with the Commission approval.

<details>
<summary>5 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R08.1 | Passes when a reader opens the signature page and sees the City Manager's signature and the City Clerk's witness signature. | request page [973][request 973]; contract page [724][contract 724] | Passed Sep 30 |
| R08.2 | Passes when a reader opens the signature page and sees the City Attorney's office approval line signed. | request pages [903][request 903], [973][request 973]; contract page [724][contract 724] | Passed Sep 30 |
| R08.3 | Passes when a check of work logs and payments shows nothing dated before full signing and the City Commissioners' approval. | request page [905][request 905] | Passed Sep 30 |
| R08.4 | Passes when each side shows it received the signed agreement from the other side electronically. | request page [972][request 972]; contract page [723][contract 723] | Passed Sep 30 |
| R08.5 | Passes when the signed agreement shows the vendor confirms receipt of the agreed payment for this promise. | request page [965][request 965]; contract page [715][contract 715] | Passed Sep 30 |

</details>

### R09 Decide whether the work needs more insurance or higher limits

Signed off by the city project manager on Sep 23, 2025. Proof: Customer's written decision.

<details>
<summary>1 check</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R09.1 | Passes when the file shows the customer's decision and, if more coverage is required, a certificate that matches it. | request page [968][request 968]; contract page [718][contract 718] | Passed Sep 23 |

</details>

### R10 Get the vendor's insurance filed and approved by the Risk Manager

Signed off by the Risk Manager on Oct 3, 2025. One check can only be run after the project. Proof: Risk Manager's written approval with the certificates and policy pages.

<details>
<summary>14 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R10.1 | Passes when the Risk Manager's file shows valid certificates for all required insurance, with no temporary binders, dated before the agreement starts. | request pages [919][request 919], [921][request 921], [966][request 966]; contract page [716][contract 716] | Passed Oct 3 |
| R10.2 | Passes when the file shows the Risk Manager's approval dated before the first work. | request page [965][request 965]; contract page [716][contract 716] | Passed Oct 3 |
| R10.3 | Passes when the customer opens both documents before the project starts and sees the liability coverage and its own name as an additional insured. | request pages [919][request 919], [966][request 966]; contract page [716][contract 716] | Passed Oct 3 |
| R10.4 | Passes when the certificate shows at least the contract limit for each occurrence, fire damage, personal and advertising injury, the general total, and the products and completed operations total. | request pages [918][request 918], [966][request 966]; contract page [717][contract 717] | Passed Oct 3 |
| R10.5 | Passes when the certificate shows statutory workers' compensation and the contract limits per accident, for the disease policy and for disease per employee. | request pages [919][request 919], [942][request 942], [954][request 954], [967][request 967]; contract page [717][contract 717] | Passed Oct 3 |
| R10.6 | Passes when the certificate shows the contract limit per accident for each of the three auto types. | request pages [919][request 919], [967][request 967]; contract page [717][contract 717] | Passed Oct 3 |
| R10.7 | Passes when both sides have agreed on whether this insurance applies and, if so, certificates show the contract limit per wrongful act until two years after final payment. | request page [967][request 967]; contract page [718][contract 718] | After the project. The policy is on file. The vendor has to keep it until two years after the last payment. |
| R10.8 | Passes when the certificate shows at least the requested limit per claim for sudden and gradual events. | request page [919][request 919] | Not needed. The Risk Manager doesn't require pollution coverage for this work. |
| R10.9 | Passes when a reader looks up each insurer and sees a rating at or above both levels in the contract. | request pages [918][request 918], [966][request 966]; contract page [716][contract 716] | Passed Oct 3 |
| R10.10 | Passes when the policy pages or the agent's written agreement show 30 days' notice, and the policies say they are primary and non-contributory. | request pages [919][request 919], [967][request 967]; contract pages [716][contract 716], [718][contract 718] | Passed Oct 3 |
| R10.11 | Passes when the liability certificate shows a waiver of subrogation for both policies and the file holds the waiver of subrogation endorsement. | request pages [919][request 919], [966][request 966]; contract pages [716][contract 716], [717][contract 717] | Passed Oct 3 |
| R10.12 | Passes when a reader sees the severability or cross liability clause in every policy with no premium due from the customer, and the customer named as loss payee on any property or inland marine policy. | request page [967][request 967]; contract page [718][contract 718] | Passed Oct 3 |
| R10.13 | Passes when a reader checks the exclusions of every policy and finds none for sexual abuse. | request page [967][request 967]; contract page [718][contract 718] | Passed Oct 3 |
| R10.14 | Passes when each claims-made certificate shows a retroactive date on or before the first contract's effective date. | request page [919][request 919] | Passed Oct 3 |

</details>

### R11 Get every subcontractor and any disposal site approved before use

Signed off by the Risk Manager on Sep 26, 2025. Proof: Subcontractor approval file.

<details>
<summary>5 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R11.1 | Passes when every subcontractor used has a written customer approval dated before its first service. | request page [963][request 963]; contract page [713][contract 713] | Not needed. The vendor uses no subcontractor. Its written statement is on file. |
| R11.2 | Passes when each subcontractor's file shows insurance and its approval dated before that subcontractor's first work. | request page [965][request 965]; contract page [716][contract 716] | Not needed. The vendor uses no subcontractor. Its written statement is on file. |
| R11.3 | Passes when the customer checks each subcontractor and sees either a certificate and policy page with the same limits and terms and the customer named as an additional insured, or proof that the vendor's insurance covers that subcontractor. | request pages [966][request 966], [968][request 968]; contract pages [716][contract 716], [718][contract 718] | Not needed. The vendor uses no subcontractor. Its written statement is on file. |
| R11.4 | Passes when the vendor shows a signed statement for every subcontractor, kept for the whole contract. | request page [917][request 917]; contract page [720][contract 720] | Not needed. The vendor uses no subcontractor. Its written statement is on file. |
| R11.5 | Passes when the file shows no disposal site was chosen, or a certificate from the site with the requested limits per claim, including non-sudden events. | request page [919][request 919] | Passed Sep 26 |

</details>

### R12 Issue the notice to proceed and agree on the missing start deadline

Signed off by the vendor project manager on Oct 14, 2025. Proof: Notice to proceed with its receipt date and the first work log.

<details>
<summary>1 check</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R12.1 | Passes when both sides have agreed on the missing number of days, and the first work log falls within it after receipt of the notice. | request page [933][request 933]; proposal page [786][proposal 786]; contract page [756][contract 756] | Passed Oct 14 |

</details>

### R13 Settle whether Year 2 and Year 3 support costs extra

Signed off by the city project manager on Sep 12, 2025. Proof: Signed clarification or amendment to the price pages.

<details>
<summary>1 check</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R13.1 | Passes when both sides have agreed in writing what the Year 2 and Year 3 support charges buy, or that they are removed, and the price tables and summary match. | request pages [944][request 944], [945][request 945]; proposal pages [766][proposal 766] to [768][proposal 768]; contract pages [759][contract 759] to [761][contract 761] | Passed Sep 12 |

</details>

### R14 Settle whether the vendor must repay reimbursement money the customer is denied

Signed off by the city project manager on Sep 9, 2025. Proof: Written answer and any demand and payment record.

<details>
<summary>1 check</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R14.1 | Passes when both sides have agreed in writing whether the federal grant rules apply and, if they do, any written demand has a matching repayment of the denied amount. | request pages [922][request 922], [923][request 923], [969][request 969] | Passed Sep 9 |

</details>

### R15 Agree on one corrected price schedule for all three years

Signed off by the city project manager on Sep 19, 2025. 4 checks passed later, the last one on Mar 12, 2026. 3 checks can only be run after the project. Proof: Signed price schedule and work agreement.

<details>
<summary>11 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R15.1 | Passes when the invoices for Years 1, 2 and 3 add up to the agreed three-year price, with value-added items and signed changes shown apart. | request page [946][request 946]; proposal pages [768][proposal 768], [769][proposal 769]; contract page [761][contract 761] | After the project. The three-year total can be checked with the Year 3 invoice. |
| R15.2 | Passes when Year 1 invoices add up to the agreed prices for licensing and implementation and show no charge for support and maintenance. | request page [946][request 946]; proposal pages [768][proposal 768], [769][proposal 769]; contract pages [759][contract 759] to [761][contract 761] | Passed Feb 27. It had to wait for all invoices of the project. |
| R15.3 | Passes when Year 2 invoices match the agreed price for licensing and the support charge both sides settled. | request page [946][request 946]; proposal page [768][proposal 768]; contract page [761][contract 761] | After the project. Year 2 is invoiced on November 24, 2026. |
| R15.4 | Passes when Year 3 invoices match the agreed price for licensing and the support charge both sides settled. | request page [946][request 946]; proposal page [768][proposal 768]; contract page [761][contract 761] | After the project. Year 3 is invoiced on November 24, 2027. |
| R15.5 | Passes when a reader finds no unnamed price line and no blank subtotal in the implementation, support and value-added tables. | proposal page [767][proposal 767]; contract pages [759][contract 759], [760][contract 760] | Passed Sep 19 |
| R15.6 | Passes when the vendor's price sheet lists every service, an hourly rate for professional, technical and support staff, and a clear reason for each extra cost. | request page [946][request 946]; proposal page [768][proposal 768] | Passed Sep 19 |
| R15.7 | Passes when each line's unit price times its quantity equals its total, or the total is corrected to the unit price. | request page [946][request 946]; proposal page [768][proposal 768] | Passed Sep 19 |
| R15.8 | Passes when both sides have agreed on the discount tiers and amounts, and license invoices match them for both license types. | contract pages [746][contract 746], [753][contract 753] | Passed Nov 26. It had to wait for the license invoice. |
| R15.9 | Passes when both sides have agreed on what the 1,000 counts, and the portal account shows that limit at the agreed price for this portal. | request page [944][request 944]; proposal pages [766][proposal 766], [769][proposal 769]; contract page [759][contract 759] | Passed Dec 23. It had to wait for the finished portal. |
| R15.10 | Passes when both sides have agreed on which date starts the 120 days, and the prices are unchanged through that period. | request pages [904][request 904], [941][request 941], [946][request 946]; proposal pages [768][proposal 768], [769][proposal 769] | Passed Sep 19 |
| R15.11 | Passes when each paid work item traces to a written agreement signed by both sides. | request page [964][request 964]; contract page [714][contract 714] | Passed Mar 12. It had to wait for the payment of the last invoice. |

</details>

### R16 Decide which value-added products and larger portals to buy

Signed off by the City Manager on Sep 26, 2025. 3 checks passed later, the last one on Dec 23, 2025. Proof: Written decision for each item.

<details>
<summary>6 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R16.1 | Passes when the customer records a yes or no for each value-added item, and invoices show only the items chosen at the agreed price. | request page [935][request 935]; proposal page [768][proposal 768]; contract pages [758][contract 758], [761][contract 761] | Passed Nov 26. It had to wait for the invoice for the option that was bought. |
| R16.2 | Passes when both sides have agreed in writing what the item is, and any item delivered matches that name at the agreed price for it. | proposal pages [767][proposal 767], [769][proposal 769]; contract page [760][contract 760] | Passed Sep 26 |
| R16.3 | Passes when both sides have agreed on whether the Forms Portal is needed, which monthly submission limit applies and the agreed price for it, and a person without a login opens and sends a public form from a web link and from a web page. | proposal pages [767][proposal 767], [769][proposal 769]; contract pages [752][contract 752], [760][contract 760], [761][contract 761] | Passed Dec 23. It had to wait for the finished portal. |
| R16.4 | Passes when an outside user opens a document but cannot change it, and the account shows a limit of 10,000 views a month at the agreed price for this portal. | proposal page [767][proposal 767]; contract page [760][contract 760] | Not needed. The city stays with the portal in the base price. |
| R16.5 | Passes when an outside user submits a form, it arrives in the system, and the account shows a limit of 1,000 submissions a month at the agreed price for this portal. | proposal pages [767][proposal 767], [769][proposal 769]; contract page [760][contract 760] | Passed Dec 23. It had to wait for the finished portal. |
| R16.6 | Passes when an outside user submits a form, it arrives in the system, and the account shows a limit of 10,000 submissions a month at the agreed price for this portal. | proposal pages [767][proposal 767], [769][proposal 769]; contract page [760][contract 760] | Not needed. The city bought the smaller Forms Portal. |

</details>

### R17 Set up monthly invoices that Accounts Payable can check and pay

Signed off by Accounts Payable on Dec 10, 2025. Proof: Checked invoice with its time records and payment log.

<details>
<summary>7 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R17.1 | Passes when Accounts Payable checks an invoice and sees the service date, time spent, description, detailed costs, status against the schedule and the order and proposal numbers. | request pages [905][request 905], [963][request 963]; contract page [714][contract 714] | Passed Dec 10 |
| R17.2 | Passes when the invoice log shows no more than one invoice a month, each for services already performed. | request page [905][request 905]; contract page [714][contract 714] | Passed Dec 10 |
| R17.3 | Passes when the payment log shows proper invoices paid in full within 30 days of receipt, or a record of the best efforts made, and payment follows the Florida Prompt Payment Act. | request pages [905][request 905], [964][request 964]; contract page [714][contract 714] | Passed Dec 10 |
| R17.4 | Passes when the customer compares invoiced hours and expenses with the vendor's records and each entry is complete and matches. | request page [970][request 970]; contract page [721][contract 721] | Passed Dec 10 |
| R17.5 | Passes when each invoiced rate is compared with the agreed unit prices and none is higher. | request page [963][request 963]; proposal page [765][proposal 765]; contract page [714][contract 714] | Passed Dec 10 |
| R17.6 | Passes when a reader checks an invoice and finds no federal excise tax and no state tax. | request page [907][request 907] | Passed Dec 10 |
| R17.7 | Passes when invoices show no separate charge for royalties or for patented or copyrighted designs, devices or materials. | request page [908][request 908] | Passed Dec 10 |

</details>

### R18 Decide which extra classes, services and storage to buy

Signed off by the City Manager on Jan 16, 2026. Proof: Signed list of optional services with decisions and prices.

<details>
<summary>7 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R18.1 | Passes when both sides have agreed on the price and contents of the package, and the customer has recorded a yes or no. | proposal page [791][proposal 791] | Passed Jan 16 |
| R18.2 | Passes when both sides have agreed on a yes or no, a price and a date for Workflow Admin, Audit Trail, Quick Fields, Forms, Application, Search and Retrieval, Records Management, Integration and Scanning, and people took any required class first. | proposal page [788][proposal 788] | Passed Jan 16 |
| R18.3 | Passes when both sides have agreed on how often, in what form and at what price, and the vendor's schedule of workshops, webinars or online sessions matches. | proposal pages [786][proposal 786], [787][proposal 787], [791][proposal 791] | Passed Jan 16 |
| R18.4 | Passes when both sides have agreed on whether these programs cost extra, and a customer user can sign up for one. | proposal page [787][proposal 787] | Passed Jan 16 |
| R18.5 | Passes when both sides have agreed on the price and content of a requested review, and the customer has the written results. | proposal page [791][proposal 791] | Not needed. The city asked for no yearly review in Year 1. |
| R18.6 | Passes when both sides have agreed on the scope and price of the advice, and the customer has written recommendations on departments and indexing. | proposal page [791][proposal 791] | Not needed. All seven departments are in the plan already. |
| R18.7 | Passes when both sides have agreed on whether the charge is one-time or yearly, and an order adds 100 GB for each block at the agreed price for storage. | proposal page [769][proposal 769] | Not needed. The records take 248 GB of the 800 GB that come with the licenses. |

</details>

### R19 Name the vendor's project staff and show they are cleared to work

Signed off by the city project manager on Sep 25, 2025. One check passed later, on Feb 12, 2026. Proof: Staff list by role with check results and work histories.

<details>
<summary>6 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R19.1 | Passes when the vendor gives a staff list by role and each person is shown as available from the award date. | proposal pages [791][proposal 791], [793][proposal 793] | Passed Sep 25 |
| R19.2 | Passes when both sides have agreed on how long the engineer is assigned, and the log shows this engineer answering questions during deployment. | proposal pages [790][proposal 790], [791][proposal 791] | Passed Feb 12. It had to wait for the engineer's log of the whole setup. |
| R19.3 | Passes when the staff list by role shows senior consultants on site and off-site consultants at the vendor's US-based centers. | proposal page [792][proposal 792] | Passed Sep 25 |
| R19.4 | Passes when the vendor shows, for each person on the work, a passed background check, a passed drug test and proof of the right to work. | request page [957][request 957] | Passed Sep 25 |
| R19.5 | Passes when the customer confirms three past clients of similar size and complexity served by the vendor or its key staff, and each supervisor's record shows at least three years in document management services. | request page [909][request 909]; proposal pages [774][proposal 774], [794][proposal 794] | Passed Sep 25 |
| R19.6 | Passes when the vendor shows the rule given to its employees covering convictions, guilty pleas and no-contest pleas, and any report is dated within three days after the conviction. | request page [956][request 956] | Passed Sep 25 |

</details>

### R20 Get the project plan, schedule and risk assessment approved

Signed off by the city project manager on Oct 24, 2025. 3 checks passed later, the last one on Mar 13, 2026. Proof: Approved project plan.

<details>
<summary>6 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R20.1 | Passes when the customer has reviewed and approved a plan that shows steps, timelines, resources and an owner for every task, and no planned work started before the approval. | proposal pages [786][proposal 786], [789][proposal 789], [790][proposal 790], [793][proposal 793] | Passed Oct 24 |
| R20.2 | Passes when the plan shows estimated days or hours for assessing records, system and procedures, and covers all requirements. | request page [934][request 934]; proposal pages [789][proposal 789], [790][proposal 790]; contract page [757][contract 757] | Passed Oct 24 |
| R20.3 | Passes when both sides have agreed on the milestones, phases and dates, and the schedule shows them for each recommendation. | request page [935][request 935]; proposal page [790][proposal 790]; contract page [758][contract 758] | Passed Nov 20. It had to wait for the recommendations. |
| R20.4 | Passes when both sides have agreed on the list of phases, and the project record shows each phase done in that order. | request page [933][request 933]; proposal page [790][proposal 790]; contract page [756][contract 756] | Passed Feb 12. It had to wait for the record of every phase. |
| R20.5 | Passes when the customer has the assessment and each risk has a way to reduce it. | proposal page [789][proposal 789] | Passed Oct 24 |
| R20.6 | Passes when both sides have agreed on what one unit is, how often status reports come and what they show, and the reports arrive as agreed and the invoices match the agreed price for project management. | request page [944][request 944]; proposal pages [766][proposal 766], [793][proposal 793]; contract pages [759][contract 759], [761][contract 761] | Passed Mar 13. It had to wait for all reports and invoices of the project. |

</details>

### R21 Assess current records and systems and present the findings

Signed off by the City Clerk on Nov 14, 2025. Proof: Findings Report with the Assessment Report and roadmap.

<details>
<summary>12 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R21.1 | Passes when the customer has the report and finds results for every assessment task and the on-site meeting. | request page [934][request 934]; proposal page [789][proposal 789]; contract page [757][contract 757] | Passed Nov 14 |
| R21.2 | Passes when both sides have agreed on the list of departments, and on-site interview notes for each one name its record stores and the processes that create records. | request page [931][request 931]; proposal page [779][proposal 779]; contract page [726][contract 726] | Passed Nov 14 |
| R21.3 | Passes when the customer has session notes, a detailed assessment of records, systems and policies, and a roadmap for the document and records program. | request page [931][request 931]; proposal page [779][proposal 779]; contract page [726][contract 726] | Passed Nov 14 |
| R21.4 | Passes when the written assessment lists the current records requirements and each record type, including paper and electronic ones. | request page [931][request 931]; proposal page [779][proposal 779]; contract page [726][contract 726] | Passed Nov 14 |
| R21.5 | Passes when the written assessment names each system that stores current or older documents and what it holds. | request page [931][request 931]; proposal page [779][proposal 779]; contract page [726][contract 726] | Passed Nov 14 |
| R21.6 | Passes when the written assessment lists the filing categories and descriptive details now in use. | request page [931][request 931]; proposal page [780][proposal 780]; contract page [726][contract 726] | Passed Nov 14 |
| R21.7 | Passes when the written assessment names each offsite provider and describes its inventory system. | request page [931][request 931]; proposal page [780][proposal 780]; contract page [726][contract 726] | Passed Nov 14 |
| R21.8 | Passes when the written assessment compares paper and electronic records with the retention schedule, the destruction policy and federal, state and local laws, and lists each gap. | request page [931][request 931]; proposal pages [780][proposal 780], [781][proposal 781]; contract page [726][contract 726] | Passed Nov 14 |
| R21.9 | Passes when the written assessment describes the current storage system for both current and archived records. | request page [931][request 931]; proposal pages [779][proposal 779], [781][proposal 781], [789][proposal 789]; contract page [726][contract 726] | Passed Nov 14 |
| R21.10 | Passes when the written assessment lists each place where records may be duplicated. | request page [931][request 931]; proposal page [781][proposal 781]; contract page [726][contract 726] | Passed Nov 14 |
| R21.11 | Passes when the customer has the report and finds an evaluation of its existing system. | request page [931][request 931]; proposal page [789][proposal 789]; contract page [726][contract 726] | Passed Nov 14 |
| R21.12 | Passes when the project team attends one on-site presentation that covers each gap found. | request page [934][request 934]; proposal page [789][proposal 789]; contract page [757][contract 757] | Passed Nov 14 |

</details>

### R22 Deliver recommendations on retention, cost, legal risk and change

Signed off by the City Clerk on Nov 20, 2025. Proof: Recommendations report.

<details>
<summary>9 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R22.1 | Passes when the vendor's report suggests retention processes and shows which record-creating systems and processes each one fits. | request page [934][request 934]; proposal page [789][proposal 789]; contract page [757][contract 757] | Passed Nov 20 |
| R22.2 | Passes when the vendor's report gives both a cost and a strategy for each automated process across the customer's systems. | request page [934][request 934]; proposal page [789][proposal 789]; contract page [757][contract 757] | Passed Nov 20 |
| R22.3 | Passes when the vendor's report covers keeping and destroying documents and names the rules and laws each recommendation follows. | request page [934][request 934]; proposal page [789][proposal 789]; contract page [757][contract 757] | Passed Nov 20 |
| R22.4 | Passes when the vendor's report covers onsite and offsite filing, storing and retrieving, and storing and backing up electronic documents. | request page [934][request 934]; proposal page [789][proposal 789]; contract page [757][contract 757] | Passed Nov 20 |
| R22.5 | Passes when the vendor's report gives recommendations on availability and accessibility for both business and public openness. | request page [934][request 934]; proposal page [789][proposal 789]; contract page [757][contract 757] | Passed Nov 20 |
| R22.6 | Passes when the vendor's report covers current and future users and the processes that access, use, generate, store or destroy documents. | request page [934][request 934]; proposal page [789][proposal 789]; contract page [757][contract 757] | Passed Nov 20 |
| R22.7 | Passes when the vendor's report lists the space and equipment needed and says whether less offsite storage would save money. | request page [934][request 934]; proposal page [789][proposal 789]; contract page [757][contract 757] | Passed Nov 20 |
| R22.8 | Passes when the vendor's report has recommendations on change management, training and self-auditing. | request page [934][request 934]; proposal page [790][proposal 790]; contract page [758][contract 758] | Passed Nov 20 |
| R22.9 | Passes when both sides have agreed on which added topics are needed, and the vendor's report covers each one or records that none was needed. | request page [934][request 934]; proposal page [790][proposal 790]; contract page [758][contract 758] | Passed Nov 20 |

</details>

### R23 Deliver the requirements analysis, solution design and test plan

Signed off by the city project manager on Nov 21, 2025. Proof: Requirements Analysis with the design and test plan.

<details>
<summary>5 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R23.1 | Passes when the customer checks the analysis against the meeting notes and finds its functional needs, technical needs and current business processes. | proposal pages [789][proposal 789], [790][proposal 790], [794][proposal 794] | Passed Nov 21 |
| R23.2 | Passes when the customer opens the completed list and finds an answer for every requirement on it. | request page [932][request 932]; proposal page [784][proposal 784]; contract page [728][contract 728] | Passed Nov 21 |
| R23.3 | Passes when the customer has the document and finds the recommended solution, its technical specifications and its design points. | proposal page [789][proposal 789] | Passed Nov 21 |
| R23.4 | Passes when the customer has the plan and each of its requirements has a test and an expected result. | proposal page [789][proposal 789] | Passed Nov 21 |
| R23.5 | Passes when the customer has the analysis and sees the costs set against the benefits of the new system. | proposal page [789][proposal 789] | Passed Nov 21 |

</details>

### R24 Set up the hosted system and open it on all devices

Signed off by the system administrator on Nov 26, 2025. One check passed later, on Feb 4, 2026. Proof: Configuration record and signed requirements checklist.

<details>
<summary>12 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R24.1 | Passes when both sides have agreed on the list of functional requirements and what one unit is, each requirement is shown working, and the invoice matches the agreed price for setup. | request pages [933][request 933], [944][request 944]; proposal pages [766][proposal 766], [786][proposal 786], [793][proposal 793], [794][proposal 794]; contract pages [756][contract 756], [759][contract 759], [761][contract 761] | Passed Feb 4. It had to wait for every other function to be shown working. |
| R24.2 | Passes when the customer signs in to the cloud version, stores a document there, and a feature list shows the same features as the version run on its own servers. | request pages [930][request 930], [932][request 932]; proposal pages [769][proposal 769], [781][proposal 781], [783][proposal 783]; contract pages [727][contract 727], [753][contract 753], [754][contract 754] | Passed Nov 25 |
| R24.3 | Passes when an administrator sees one repository, and sample records from different departments are all found in it. | request page [930][request 930]; proposal page [769][proposal 769]; contract page [725][contract 725] | Passed Nov 25 |
| R24.4 | Passes when the system's storage report shows the customer's data in US West (Oregon), and the vendor shows that the service has multiple data centers. | contract page [754][contract 754] | Passed Nov 25 |
| R24.5 | Passes when the storage screen shows at least 100 GB times the number of full user licenses, open to the whole system. | request page [932][request 932]; proposal pages [769][proposal 769], [782][proposal 782]; contract page [727][contract 727] | Passed Nov 25 |
| R24.6 | Passes when both sides have agreed on how uptime is measured and any maintenance window, and a user opens a document from outside the office on Windows, Mac, Android and iOS at any hour. | request page [930][request 930]; proposal page [777][proposal 777]; contract page [725][contract 725] | Passed Nov 25 |
| R24.7 | Passes when a City administration user finds and opens the same document in the desktop program and in the web version. | request page [930][request 930]; proposal page [777][proposal 777]; contract pages [725][contract 725], [735][contract 735] | Passed Nov 25 |
| R24.8 | Passes when a user signs in, searches and opens a document in Edge, Firefox, Chrome and Safari. | request page [931][request 931]; proposal page [781][proposal 781]; contract page [727][contract 727] | Passed Nov 25 |
| R24.9 | Passes when a user opens a document and completes a task on an iOS device and an Android device, and the screen fits both. | request page [932][request 932]; proposal page [781][proposal 781]; contract pages [727][contract 727], [735][contract 735] | Passed Nov 25 |
| R24.10 | Passes when an administrator opens the console in a web browser and changes a setting. | contract page [746][contract 746] | Passed Nov 25 |
| R24.11 | Passes when an administrator follows the Administrator's Reference and an install finishes with no one at the screen. | contract page [746][contract 746] | Failed Nov 25, passed Nov 26, [D01](07-test-results.md#defects) |
| R24.12 | Passes when both sides have agreed on the size of the test file, up to the 200 GB limit, and it uploads and opens. | proposal page [769][proposal 769] | Passed Nov 25 |

</details>

### R25 Set up folders, templates, versions and everyday document tools

Signed off by the system administrator on Dec 3, 2025. Proof: Test record for folders and document tools.

<details>
<summary>14 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R25.1 | Passes when the Application Administrator creates a folder, a subfolder, an attribute and a document type without vendor help, and a user can use them. | request page [932][request 932]; proposal page [782][proposal 782]; contract page [727][contract 727] | Passed Dec 2 |
| R25.2 | Passes when a user adds a document, indexes it, enters its details and sees them saved with it. | request page [930][request 930]; proposal page [777][proposal 777]; contract page [725][contract 725] | Passed Dec 2 |
| R25.3 | Passes when a template blocks a missing or wrongly formatted entry, offers a choice list, can be changed later, and a new document takes its details from the parent folder. | contract pages [729][contract 729], [731][contract 731], [732][contract 732] | Failed Dec 2, passed Dec 3, [D02](07-test-results.md#defects) |
| R25.4 | Passes when a user creates a folder from the import window, names it, puts a folder inside it and moves a file by drag and drop. | request page [932][request 932]; proposal page [779][proposal 779]; contract pages [730][contract 730], [736][contract 736] | Passed Dec 2 |
| R25.5 | Passes when the Application Administrator uploads a template and a user creates a document from it. | request page [932][request 932]; proposal page [784][proposal 784]; contract page [727][contract 727] | Passed Dec 2 |
| R25.6 | Passes when a user adds a file and a folder by drag and drop and by the import command, in both the desktop program and the web version. | request page [932][request 932]; proposal page [783][proposal 783]; contract pages [727][contract 727], [729][contract 729] | Passed Dec 2 |
| R25.7 | Passes when a user checks out a document and a second user cannot edit it, and after check-in a user with rights sees each version, compares two side by side in Word and goes back to an earlier one. | request page [930][request 930]; proposal page [778][proposal 778]; contract pages [725][contract 725], [736][contract 736] | Passed Dec 2 |
| R25.8 | Passes when a user puts two copies of a document in a folder and the system identifies them as duplicates. | request page [932][request 932]; proposal page [784][proposal 784]; contract page [727][contract 727] | Passed Dec 2 |
| R25.9 | Passes when a user links an attachment to its email and opens one from the other. | contract page [737][contract 737] | Passed Dec 2 |
| R25.10 | Passes when an administrator moves and reindexes test files and a user still finds them by search. | contract page [736][contract 736] | Passed Dec 2 |
| R25.11 | Passes when a user adds a highlight, a stamp, a Bates page number, lookup data and a sticky note with a link, finds the note by search, and the original document is unchanged. | contract pages [731][contract 731], [737][contract 737] | Passed Dec 2 |
| R25.12 | Passes when a user previews a document with its details and text, arranges the image, text, thumbnail and field windows, moves a page, makes a new document from a page and views two documents side by side. | contract pages [736][contract 736] to [738][contract 738] | Passed Dec 2 |
| R25.13 | Passes when a toolbar icon starts a custom action, and a second user receives a shared saved search and column layout. | contract pages [738][contract 738], [747][contract 747] | Passed Dec 2 |
| R25.14 | Passes when both sides have agreed on the print settings to check, and a user changes each one and the printout matches. | contract page [734][contract 734] | Passed Dec 2 |

</details>

### R26 Confirm whether common searches can run from a search toolbar

Signed off by the City Clerk on Dec 8, 2025. Proof: Written answer and test record.

<details>
<summary>1 check</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R26.1 | Passes when both sides have agreed on the right answer in writing and, if the toolbar is available, a user runs text, field, annotation, name and custom searches from it. | contract page [733][contract 733] | Passed Dec 8 |

</details>

### R27 Set up search by document details, text and spoken words

Signed off by the City Clerk on Dec 5, 2025. Proof: Search test record.

<details>
<summary>7 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R27.1 | Passes when a user searches for a sample document by each named detail and by one other entered detail, and finds it each time. | request page [932][request 932]; proposal page [782][proposal 782]; contract page [727][contract 727] | Passed Dec 4 |
| R27.2 | Passes when a user builds a search using reference number, date received and document type, saves it and runs it again. | request page [932][request 932]; proposal page [783][proposal 783]; contract pages [727][contract 727], [733][contract 733] | Passed Dec 4 |
| R27.3 | Passes when a user finds test documents by fuzzy, word form, synonym, nearby word, wild card and sound-alike searches, by tag, volume, date, note, version and comment, and can combine terms and limit results to one folder. | proposal page [782][proposal 782]; contract pages [733][contract 733], [734][contract 734] | Failed Dec 4, passed Dec 5, [D03](07-test-results.md#defects) |
| R27.4 | Passes when a user searches for a word, sees a line of context without opening the document, then opens it and sees the word highlighted. | contract page [734][contract 734] | Passed Dec 4 |
| R27.5 | Passes when a second user opens the link and sees the same search, and the first user publishes the results as a set others can open. | contract pages [734][contract 734], [735][contract 735] | Passed Dec 4 |
| R27.6 | Passes when the vendor's list shows over 60 languages, and a non-English test document is stored, read and found by its text and details. | contract pages [730][contract 730], [732][contract 732] | Passed Dec 4 |
| R27.7 | Passes when a user imports an audio file and a video file and finds each by a word spoken in it. | contract page [755][contract 755] | Passed Dec 4 |

</details>

### R28 Set up scanning and automatic capture of paper and files

Signed off by the City Clerk on Dec 11, 2025. One check passed later, on Dec 23, 2025. Proof: Scan and restore test record.

<details>
<summary>10 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R28.1 | Passes when both sides have agreed on who scans, how many pages and the backup schedule, and a scanned paper file is indexed, stored, found by search and restored from backup. | request page [930][request 930]; proposal page [778][proposal 778]; contract page [725][contract 725] | Passed Dec 9 |
| R28.2 | Passes when a mixed batch is scanned and the system separates and identifies each document, reads text, zones, barcodes and marks, and uses the data to name, index and start a workflow. | proposal page [769][proposal 769]; contract page [730][contract 730] | Passed Dec 23. It had to wait for the finished workflows. |
| R28.3 | Passes when both sides have agreed on the scanner models to test, each one scans a page into the system, and the Kofax VRS interface is shown. | contract page [728][contract 728] | Passed Dec 9 |
| R28.4 | Passes when files, including one placed by another application, are put in several watched folders and appear in the system at the scheduled time. | proposal pages [769][proposal 769], [783][proposal 783]; contract pages [728][contract 728], [731][contract 731] | Passed Dec 9 |
| R28.5 | Passes when a user scans a poor test page and the tools remove noise and lines, straighten, crop and rotate it, drop a blank page, read its text and barcode, fill a field and black out marked text. | contract page [728][contract 728] | Failed Dec 9, passed Dec 11, [D07](07-test-results.md#defects) |
| R28.6 | Passes when a session starts by schedule and by event, and a user without rights cannot change its settings. | contract page [731][contract 731] | Passed Dec 9 |
| R28.7 | Passes when scans are named by user, by date and by field value, and a page scanned later joins the chosen document. | contract page [728][contract 728] | Passed Dec 9 |
| R28.8 | Passes when a user imports a PDF and another electronic document and gets readable TIFF or archive images of both, and the vendor shows whether compression can be set. | contract page [729][contract 729] | Passed Dec 9 |
| R28.9 | Passes when two or more workstations extract text at the same time, and a user edits the text and pans, rotates and changes the contrast of the image. | proposal page [769][proposal 769]; contract pages [729][contract 729], [732][contract 732], [737][contract 737] | Passed Dec 9 |
| R28.10 | Passes when both sides have agreed on the sample documents, the fields and the accuracy target, and the feature meets that target. | contract page [755][contract 755] | Passed Dec 9 |

</details>

### R29 Build the agreed workflows and set up the workflow designer

Signed off by the department leads on Dec 23, 2025. One check passed later, on Dec 31, 2025. Proof: Agreed build list with workflow test records.

<details>
<summary>9 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R29.1 | Passes when both sides have agreed on the list of workflows, forms and integrations to build, each one works for its users, and hours charged stay within the agreed price for customization. | request pages [931][request 931], [944][request 944]; proposal pages [766][proposal 766], [778][proposal 778]; contract pages [726][contract 726], [759][contract 759], [761][contract 761] | Passed Dec 31. It had to wait for the invoice for the custom work. |
| R29.2 | Passes when both sides have agreed on the list of processes to automate, and a document in each one is routed, versioned and filed as a record without manual steps. | request page [930][request 930]; proposal page [778][proposal 778]; contract page [725][contract 725] | Passed Dec 18 |
| R29.3 | Passes when a tester builds a workflow by drag and drop that routes by rule, adds a person, calculates, picks a value from text, runs a script and starts another workflow, then starts it by event, by schedule and from the designer, stops it by hand, exports it and imports it. | request page [931][request 931]; proposal page [778][proposal 778]; contract pages [742][contract 742] to [744][contract 744] | Passed Dec 18 |
| R29.4 | Passes when a test workflow sends a formatted email, shows its progress and escalates a task left past its time. | proposal pages [778][proposal 778], [788][proposal 788]; contract pages [742][contract 742], [744][contract 744] | Failed Dec 18, failed Dec 22, passed Dec 23, [D13](07-test-results.md#defects) |
| R29.5 | Passes when a user starts a workflow from the main program, sees its current step on the dashboard and as a picture, and finds the document in the approval queue. | contract pages [738][contract 738], [744][contract 744] | Passed Dec 18 |
| R29.6 | Passes when a tester causes an error, the workflow follows its error path, and the run shows the error and warning messages. | contract page [743][contract 743] | Passed Dec 18 |
| R29.7 | Passes when an authorized user can change a workflow and a user without rights cannot. | contract page [743][contract 743] | Passed Dec 18 |
| R29.8 | Passes when a user draws a test process with BPMN symbols, saves it and runs it. | contract page [751][contract 751] | Passed Dec 18 |
| R29.9 | Passes when a user opens the library, picks a template, changes it and saves it. | proposal page [778][proposal 778] | Passed Dec 18 |

</details>

### R30 Set up the electronic forms designer and form routing

Signed off by the department leads on Dec 17, 2025. Proof: Test form with its history.

<details>
<summary>10 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R30.1 | Passes when a user with little technical knowledge builds a form by drag and drop with each of the 11 named field types and changes its color, font and picture. | contract pages [747][contract 747], [750][contract 750], [751][contract 751], [753][contract 753] | Passed Dec 15 |
| R30.2 | Passes when picking a state limits the city list, picking "YES" shows an "Explain" field, and a form with an empty required field cannot be sent. | contract pages [732][contract 732], [733][contract 733], [751][contract 751] | Passed Dec 15 |
| R30.3 | Passes when a user enters a unique value in a form and the other fields fill with the right details from an outside database and from a table. | contract pages [730][contract 730], [732][contract 732], [751][contract 751] | Passed Dec 15 |
| R30.4 | Passes when a form goes from one user to another, an error follows its set path, and an approver's comment is saved with the user name, date and time. | contract pages [733][contract 733], [752][contract 752] | Failed Dec 15, passed Dec 17, [D11](07-test-results.md#defects) |
| R30.5 | Passes when a value entered in one form appears in a second form. | contract page [751][contract 751] | Passed Dec 15 |
| R30.6 | Passes when a submitted form and a workflow each produce a PDF form with the right data in its fields. | contract pages [743][contract 743], [752][contract 752] | Passed Dec 15 |
| R30.7 | Passes when a test form uses CSS, JavaScript and HTML and shows an outside web page inside it. | contract page [752][contract 752] | Passed Dec 15 |
| R30.8 | Passes when a user sees a form needing attention under Tasks, a form to begin under Start and a form just sent under Submissions. | contract page [753][contract 753] | Passed Dec 15 |
| R30.9 | Passes when a user uploads a document and an e-form and finds both in the repository. | request page [932][request 932]; proposal page [783][proposal 783]; contract page [751][contract 751] | Passed Dec 15 |
| R30.10 | Passes when an allowed user and an allowed group member can open a protected form after login, and other people cannot. | proposal page [782][proposal 782]; contract pages [751][contract 751], [752][contract 752] | Passed Dec 15 |

</details>

### R31 Connect Microsoft Office, e-signature and other business systems

Signed off by the system administrator on Dec 12, 2025. Proof: Written integration scope and test records.

<details>
<summary>11 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R31.1 | Passes when a user saves an item to the system from Word, Excel, PowerPoint and Outlook, and opens and manages each one there. | request page [932][request 932]; proposal pages [769][proposal 769], [783][proposal 783]; contract pages [729][contract 729], [745][contract 745] | Passed Dec 11 |
| R31.2 | Passes when a user sends an email from Outlook into the system and its details fill the fields automatically. | request page [932][request 932]; proposal page [783][proposal 783]; contract pages [727][contract 727], [729][contract 729] | Failed Dec 11, passed Dec 12, [D08](07-test-results.md#defects) |
| R31.3 | Passes when two users edit one Office document at the same time and both sets of changes are saved. | proposal page [769][proposal 769]; contract page [746][contract 746] | Passed Dec 11 |
| R31.4 | Passes when both sides have agreed on who holds the DocuSign license, and a user sends a document for signature and the signed copy returns to the system. | proposal page [769][proposal 769]; contract page [746][contract 746] | Passed Dec 11 |
| R31.5 | Passes when a user signs a test document in the system and a second user can check the signature. | contract page [749][contract 749] | Passed Dec 11 |
| R31.6 | Passes when both sides have agreed on a test database and application, and a workflow reads and updates the database without code, calls the application's web service and gets data through a remote agent. | request page [931][request 931]; proposal page [778][proposal 778]; contract pages [743][contract 743], [745][contract 745], [746][contract 746], [755][contract 755] | Passed Dec 11 |
| R31.7 | Passes when both sides have agreed on what is included and who pays for custom work, and a user reaches the system from SharePoint and adds and deletes a document. | proposal page [769][proposal 769]; contract pages [744][contract 744], [745][contract 745] | Not needed. SharePoint isn't part of this launch. |
| R31.8 | Passes when both sides have agreed on whether the customer needs each link and what is included, and a test record passes between the system and each chosen CRM. | proposal pages [769][proposal 769], [780][proposal 780]; contract page [754][contract 754] | Not needed. Neither CRM is part of this launch. |
| R31.9 | Passes when both sides have agreed on a routine task and a system to link, the bot completes the task without a person, and the link passes test data. | request page [931][request 931]; proposal page [769][proposal 769]; contract page [755][contract 755] | Passed Dec 11 |
| R31.10 | Passes when both sides have agreed on whether these tools cost extra and what the "Laserfiche 50K" price line covers, and a developer uses the REST API and the .NET, C# and Java libraries and runs one sample from the code library against the system. | proposal pages [767][proposal 767], [769][proposal 769]; contract pages [745][contract 745], [760][contract 760] | Passed Dec 11 |
| R31.11 | Passes when a user opens the Marketplace, sees the current add-ons and finds the Zapier and MuleSoft connectors. | proposal page [778][proposal 778]; contract pages [745][contract 745], [746][contract 746] | Passed Dec 11 |

</details>

### R32 Set up records management with retention, holds and destruction

Signed off by the City Clerk on Dec 19, 2025. Proof: Retention settings and records test record.

<details>
<summary>14 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R32.1 | Passes when a user assigns a retention rule to a file and sees its retention status tracked, and the invoice matches the agreed price for the module. | request pages [932][request 932], [944][request 944]; proposal pages [766][proposal 766], [778][proposal 778], [784][proposal 784]; contract pages [727][contract 727], [759][contract 759], [760][contract 760] | Passed Dec 12 |
| R32.2 | Passes when both sides have agreed on the archive period for each record type, and a user scans a record into the system and sees it archived with that period. | request page [930][request 930]; proposal pages [777][proposal 777], [780][proposal 780]; contract page [725][contract 725] | Passed Dec 12 |
| R32.3 | Passes when test records close by time and by several events, a trigger event picks the right schedule, a period is set in years and months, and a replaced record goes to its final step. | request page [932][request 932]; proposal pages [780][proposal 780], [784][proposal 784]; contract pages [740][contract 740], [741][contract 741] | Failed Dec 12, passed Dec 19, [D10](07-test-results.md#defects) |
| R32.4 | Passes when a user signs in once and takes one document through document management, a workflow and records management. | request page [930][request 930]; proposal page [777][proposal 777]; contract page [739][contract 739] | Passed Dec 12 |
| R32.5 | Passes when a user turns a stored document into a record, adds a paper record beside it, transfers a record and sees its new location. | contract pages [739][contract 739], [741][contract 741] | Passed Dec 12 |
| R32.6 | Passes when a records manager defines a records series and changes the structure for one business unit, and the original records stay intact. | contract pages [739][contract 739], [740][contract 740] | Passed Dec 12 |
| R32.7 | Passes when both sides have agreed on the filing rules and acceptance criteria, and sample incoming records go to the right class and folder without manual steps. | proposal pages [780][proposal 780], [783][proposal 783], [784][proposal 784]; contract page [740][contract 740] | Passed Dec 12 |
| R32.8 | Passes when a user finds test records due for cut-off, transfer, archive handover and destruction, finds records by status and location, puts a hold on one, and sees confirmation that an eligible record was destroyed. | contract pages [739][contract 739] to [741][contract 741] | Passed Dec 12 |
| R32.9 | Passes when two test records are destroyed, neither can be opened again, and the metadata remains for one and is gone for the other. | contract page [741][contract 741] | Passed Dec 12 |
| R32.10 | Passes when both sides have agreed on how many days ahead to warn, and a records manager gets an automatic notice for a test cutoff date and a test final action date. | contract page [742][contract 742] | Passed Dec 12 |
| R32.11 | Passes when a user sets a review date on a vital record and changes a property of one record without changing others. | contract page [741][contract 741] | Passed Dec 12 |
| R32.12 | Passes when a user adds an older file, changes its file date and sees the new date saved. | contract page [741][contract 741] | Passed Dec 12 |
| R32.13 | Passes when a user archives a record to write-once storage and an attempt to erase it fails. | contract page [735][contract 735] | Passed Dec 12 |
| R32.14 | Passes when the vendor gives the certificate and it names the product supplied to the customer. | contract page [739][contract 739] | Passed Dec 12 |

</details>

### R33 Set up the read-only public portal

Signed off by the City Clerk on Dec 23, 2025. Proof: Portal test record with the accessibility check.

<details>
<summary>8 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R33.1 | Passes when a member of the public searches for a file in a web browser, opens it and sees the folder's correct document count, but cannot add, change or delete anything. | request pages [932][request 932], [933][request 933]; proposal page [784][proposal 784]; contract pages [734][contract 734], [755][contract 755] | Passed Dec 19 |
| R33.2 | Passes when a public user downloads a document and prints a document from the portal. | request page [933][request 933]; proposal page [784][proposal 784]; contract page [755][contract 755] | Passed Dec 19 |
| R33.3 | Passes when the administrator blacks out text and a public user cannot read it on screen, in a printed copy or in a downloaded copy. | request page [933][request 933]; proposal page [785][proposal 785]; contract pages [749][contract 749], [756][contract 756] | Passed Dec 19 |
| R33.4 | Passes when the administrator hides a confidential folder and a public user cannot see it, then shows it and the public user can. | request page [932][request 932]; proposal page [783][proposal 783]; contract page [727][contract 727] | Failed Dec 19, passed Dec 23, [D14](07-test-results.md#defects) |
| R33.5 | Passes when both sides have agreed on the Section 508 and WCAG version and level to test, and an accessibility check of the portal meets them. | request page [933][request 933]; proposal page [785][proposal 785]; contract pages [746][contract 746], [756][contract 756] | Passed Dec 19 |
| R33.6 | Passes when a user adds status details to an application folder and to a document, and the web page shows the right status. | request page [933][request 933]; proposal page [785][proposal 785]; contract page [756][contract 756] | Passed Dec 19 |
| R33.7 | Passes when a user puts a document's link in a report and an email, and each link opens that document. | request page [933][request 933]; proposal page [785][proposal 785]; contract pages [745][contract 745], [756][contract 756] | Passed Dec 19 |
| R33.8 | Passes when both sides have agreed on the languages and photo choices, and a portal user selects each one and sees the screen change. | request page [933][request 933]; proposal page [785][proposal 785]; contract page [756][contract 756] | Passed Dec 19 |

</details>

### R34 Complete the final test and put the city-wide system in service

Signed off by the City Clerk on Feb 12, 2026. Proof: Signed final test results and issue log.

<details>
<summary>8 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R34.1 | Passes when both sides have agreed on the test cases, the acceptance criteria and who signs off, and every setting and function meets them before final deployment. | request page [933][request 933]; proposal pages [786][proposal 786], [794][proposal 794]; contract page [756][contract 756] | Failed Jan 28, passed Feb 4, [D16](07-test-results.md#defects) |
| R34.2 | Passes when both sides have agreed on the list of departments that will use the system, and a user in each one takes a sample document through imaging, management, indexing, searching, workflow, archiving and retention in the live system and each step works. | request page [930][request 930]; proposal pages [764][proposal 764], [777][proposal 777]; contract page [725][contract 725] | Passed Feb 12 |
| R34.3 | Passes when each service the customer chooses to test has a pass or fail record against the specifications, the customer can reject one that fails, and its return costs the customer nothing. | request page [908][request 908] | Passed Jan 28 |
| R34.4 | Passes when both sides have agreed on the sample tasks, the test users and the passing score for ease of use, and the test users reach that score. | request page [932][request 932]; proposal page [783][proposal 783]; contract page [727][contract 727] | Failed Jan 28, passed Feb 4, [D17](07-test-results.md#defects) |
| R34.5 | Passes when both sides have agreed on a checklist of the request's terms, and a review shows each one met without an exception. | request page [941][request 941]; proposal page [765][proposal 765]; contract pages [712][contract 712], [713][contract 713] | Passed Jan 28 |
| R34.6 | Passes when both sides have agreed on which industry standards apply, and a review of the work finds that it meets them. | request page [931][request 931]; proposal page [779][proposal 779]; contract page [726][contract 726] | Passed Jan 28 |
| R34.7 | Passes when a check of the project plan shows every needed service, person, item of equipment and material came from the vendor, except where the agreement says otherwise. | request page [963][request 963]; proposal page [765][proposal 765]; contract page [713][contract 713] | Passed Jan 28 |
| R34.8 | Passes when both sides have agreed on how many people and days, and the on-site record at go-live matches. | proposal page [787][proposal 787] | Passed Feb 12 |

</details>

### R35 Move existing records into the new system

Signed off by the City Clerk on Jan 20, 2026. Proof: Migration count comparison and sample check.

<details>
<summary>2 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R35.1 | Passes when both sides have agreed on the sources (such as DocuWare and department files), the number of records, the sample size, the error limit and what one unit is, and a check of moved records meets them at the agreed price for migration. | request pages [930][request 930], [944][request 944]; proposal pages [766][proposal 766], [780][proposal 780], [792][proposal 792]; contract pages [725][contract 725], [759][contract 759], [761][contract 761] | Failed Jan 8, passed Jan 20, [D15](07-test-results.md#defects) |
| R35.2 | Passes when both sides have agreed on the document volume to plan for, and a user imports an electronic document and a scanned paper document and finds both. | request page [930][request 930]; proposal page [777][proposal 777]; contract page [725][contract 725] | Passed Jan 8 |

</details>

### R36 Show files can be imported, stored and taken out again

Signed off by the system administrator on Dec 10, 2025. One check passed later, on Jan 23, 2026. Proof: Import and export test record with the count comparison.

<details>
<summary>10 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R36.1 | Passes when the customer runs a full extract and its document count matches the count in the system. | request page [932][request 932]; proposal page [783][proposal 783]; contract page [727][contract 727] | Passed Jan 23. It had to wait for the second load of the older files. |
| R36.2 | Passes when a user exports a folder and imports it again with its documents, notes and metadata intact, and an exported document opens in its original format. | request pages [930][request 930], [932][request 932]; proposal page [777][proposal 777]; contract pages [729][contract 729], [735][contract 735] | Failed Dec 9, passed Dec 10, [D06](07-test-results.md#defects) |
| R36.3 | Passes when both sides have agreed on the formats and the retrieval time, and a user exports to each format, such as PDF, Word, Excel or CSV, and finds sample records within that time. | request page [930][request 930]; proposal page [777][proposal 777]; contract page [725][contract 725] | Passed Dec 9 |
| R36.4 | Passes when a user imports one file of each named type and opens each one in the system. | request page [932][request 932]; proposal page [783][proposal 783]; contract page [727][contract 727] | Passed Dec 9 |
| R36.5 | Passes when a user stores a PowerPoint file, a photograph and a video and opens each one again. | request page [932][request 932]; proposal page [784][proposal 784]; contract page [727][contract 727] | Passed Dec 9 |
| R36.6 | Passes when a user archives one file of each named kind and gets each back in its original format. | request page [932][request 932]; proposal pages [783][proposal 783], [784][proposal 784]; contract pages [728][contract 728], [739][contract 739] | Passed Dec 9 |
| R36.7 | Passes when a user stores a record in an open long-term format such as PDF/A, moves it to another medium and opens it there unchanged. | request page [930][request 930]; proposal page [777][proposal 777]; contract page [725][contract 725] | Passed Dec 9 |
| R36.8 | Passes when a user retrieves sample records by date, by type and by number range, and can remove test records by each one. | request page [930][request 930]; proposal page [777][proposal 777]; contract page [725][contract 725] | Passed Dec 9 |
| R36.9 | Passes when a user exports a list and the CSV file shows the same rows as the screen. | request page [930][request 930]; proposal page [777][proposal 777]; contract page [738][contract 738] | Passed Dec 9 |
| R36.10 | Passes when both sides have agreed on the formats the customer's systems can read, and the customer opens the records in its own systems. | request page [916][request 916]; contract page [719][contract 719] | Passed Dec 9 |

</details>

### R37 Deliver written guidelines for keeping, converting and destroying records

Signed off by the City Clerk on Jan 14, 2026. Proof: Written guidelines with the public records list.

<details>
<summary>3 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R37.1 | Passes when the customer has written guidelines with steps for destruction, transfer and conversion. | request page [934][request 934]; proposal page [789][proposal 789]; contract page [757][contract 757] | Passed Jan 14 |
| R37.2 | Passes when the customer has guidance that covers new policies, processes and procedures. | request page [934][request 934]; proposal page [789][proposal 789]; contract page [758][contract 758] | Passed Jan 14 |
| R37.3 | Passes when both sides have agreed on the list of public records to keep, and the vendor can show each one. | request page [968][request 968]; contract page [719][contract 719] | Passed Jan 14 |

</details>

### R38 Settle whether the vendor must report restricted telecom equipment

Signed off by the city project manager on Sep 9, 2025. Proof: Written answer and any report with dates found and sent.

<details>
<summary>1 check</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R38.1 | Passes when both sides have agreed in writing whether the federal grant rules apply and, if they do, any finding has a report with the contract number, any order numbers and supplier details, sent within one business day. | request pages [922][request 922], [928][request 928], [969][request 969] | Passed Sep 9 |

</details>

### R39 Settle whether telecom equipment reports need a follow-up on actions taken

Signed off by the city project manager on Sep 9, 2025. Proof: Written answer and any follow-up report with the date sent.

<details>
<summary>1 check</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R39.1 | Passes when both sides have agreed in writing whether the federal grant rules apply and, if they do, any first report has a follow-up on actions taken or recommended and on efforts to prevent use, sent within ten business days. | request pages [922][request 922], [928][request 928], [969][request 969] | Passed Sep 9 |

</details>

### R40 Set up user licenses, sign-in rules and permissions

Signed off by the system administrator on Dec 9, 2025. 3 checks passed later, the last one on Dec 23, 2025. Proof: License screen and permission test record.

<details>
<summary>14 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R40.1 | Passes when the license screen shows 8 full users at the agreed license price, and a full user can add a document, retrieve one and take part in a form and a workflow. | request pages [932][request 932], [944][request 944]; proposal pages [766][proposal 766], [769][proposal 769], [782][proposal 782]; contract pages [727][contract 727], [753][contract 753], [759][contract 759] | Passed Dec 23. It had to wait for the finished forms and workflows. |
| R40.2 | Passes when the license screen shows 8 participants at the agreed license price, and a participant can retrieve a document and take part in a form and a workflow but cannot add or change a document. | request page [932][request 932]; proposal pages [766][proposal 766], [769][proposal 769], [782][proposal 782]; contract pages [727][contract 727], [754][contract 754], [759][contract 759] | Passed Dec 23. It had to wait for the finished forms and workflows. |
| R40.3 | Passes when the System Administrator sets rights for a role, a group and one user, and each test user can retrieve allowed images and documents, cannot open others, and cannot use administrative functions without that role. | request page [932][request 932]; proposal page [782][proposal 782]; contract pages [725][contract 725], [727][contract 727], [748][contract 748] | Passed Dec 5 |
| R40.4 | Passes when an administrator adds a user and a license in the Directory Server, a license is given at first sign-in, and an account syncs through SCIM. | contract page [747][contract 747] | Passed Dec 5 |
| R40.5 | Passes when a test person is added to an Active Directory group and a SAML group and each appears as a user in the system. | contract page [747][contract 747] | Passed Dec 5 |
| R40.6 | Passes when a user signed in to the customer's network opens the system without a second login, and the vendor shows support for both SAML and OAuth. | contract pages [747][contract 747], [749][contract 749] | Passed Dec 5 |
| R40.7 | Passes when a user with the right password cannot sign in until the second check is completed. | contract page [749][contract 749] | Passed Dec 5 |
| R40.8 | Passes when both sides have agreed on the three values, and the system refuses a short password, a simple password and an expired one. | contract page [748][contract 748] | Passed Dec 5 |
| R40.9 | Passes when both sides have agreed on the length of the period, and an idle test user is logged off when it ends. | contract page [747][contract 747] | Failed Dec 5, passed Dec 9, [D04](07-test-results.md#defects) |
| R40.10 | Passes when a user with rights can scan, print, search, import and see and edit a field, and a user without them can do none of these. | contract page [748][contract 748] | Failed Dec 5, passed Dec 9, [D05](07-test-results.md#defects) |
| R40.11 | Passes when an administrator allows one right and denies another on a folder, limits how far they pass down, and the rights shown for a test user match. | contract pages [748][contract 748], [749][contract 749] | Passed Dec 5 |
| R40.12 | Passes when a central administrator can change any department's rights, and a department head can change only those handed over. | contract page [749][contract 749] | Passed Dec 5 |
| R40.13 | Passes when a user without the tag cannot open a tagged document or folder, and a rule changes the security of a test document and folder automatically. | contract pages [744][contract 744], [749][contract 749] | Passed Dec 5 |
| R40.14 | Passes when other users can open a public folder but not a private one, and both a mail folder and a one-off workflow work from a folder. | contract page [737][contract 737] | Passed Dec 23. It had to wait for the finished workflows. |

</details>

### R41 Turn on the Advanced Audit Trail and activity reports

Signed off by the system administrator on Dec 15, 2025. Proof: Audit log extract and sample reports.

<details>
<summary>7 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R41.1 | Passes when the license screen shows the Advanced Audit Trail at the agreed price for it, and a test event appears in its log and in a report. | request pages [932][request 932], [944][request 944]; proposal pages [766][proposal 766], [769][proposal 769], [784][proposal 784]; contract pages [728][contract 728], [759][contract 759], [760][contract 760] | Passed Dec 12 |
| R41.2 | Passes when a tester opens, views, changes and downloads a document and tries one blocked action, and the log shows all of them with the right time. | request page [933][request 933]; proposal page [785][proposal 785]; contract pages [750][contract 750], [756][contract 756] | Passed Dec 12 |
| R41.3 | Passes when a tester does each of the five actions, and the report shows the right counts and can be narrowed to that one user. | request page [933][request 933]; proposal page [785][proposal 785]; contract page [756][contract 756] | Passed Dec 12 |
| R41.4 | Passes when an administrator changes the audit level, filters a report by event type, date range and user, and sees it on the web as a table and a chart. | request pages [932][request 932], [933][request 933]; proposal pages [784][proposal 784], [785][proposal 785]; contract pages [749][contract 749], [750][contract 750] | Passed Dec 12 |
| R41.5 | Passes when a user cannot export without entering a reason, and the reason appears in the audit record. | contract page [750][contract 750] | Failed Dec 12, passed Dec 15, [D09](07-test-results.md#defects) |
| R41.6 | Passes when an administrator runs the report and sees the total data size and the storage location. | request page [933][request 933]; proposal page [786][proposal 786]; contract page [756][contract 756] | Passed Dec 12 |
| R41.7 | Passes when a test error and a test warning both appear in the Windows Event Log. | contract page [747][contract 747] | Passed Dec 12 |

</details>

### R42 Show that stored, shared and printed documents are protected

Signed off by the system administrator on Dec 18, 2025. Proof: Security check results with the SOC 2 Type 2 Plus report.

<details>
<summary>11 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R42.1 | Passes when both sides have agreed on the security checks, and results show protection of data accuracy, availability, identity checks, privacy and proof of who did what, and against environmental threats. | proposal pages [790][proposal 790], [793][proposal 793] | Passed Dec 15 |
| R42.2 | Passes when the vendor shows the encryption setting turned on for the customer's stored data. | proposal page [769][proposal 769]; contract page [750][contract 750] | Passed Dec 15 |
| R42.3 | Passes when both sides have agreed on the backup schedule and recovery time, a test file is restored from an encrypted backup within them, and the vendor shows intrusion detection and automatic growth turned on. | proposal pages [769][proposal 769], [778][proposal 778] | Passed Dec 15 |
| R42.4 | Passes when the connection shows as encrypted, and an administrator can control the recycle bin while an ordinary user cannot. | contract page [749][contract 749] | Passed Dec 15 |
| R42.5 | Passes when the customer asks for the report and receives it for the hosted service. | contract page [754][contract 754] | Passed Dec 15 |
| R42.6 | Passes when both sides have agreed on which laws apply to the customer, and a check of the system finds the storage and security features that support each one, and the privacy controls for GDPR, CCPA and PIPEDA. | contract pages [748][contract 748], [754][contract 754] | Passed Dec 15 |
| R42.7 | Passes when the setting is on, a user opens a file through the Laserfiche program, and the same user cannot reach it any other way. | contract page [750][contract 750] | Passed Dec 15 |
| R42.8 | Passes when a shared document opens only with its password, stops opening after its end date, and its use shows in the tracking record. | contract page [735][contract 735] | Passed Dec 15 |
| R42.9 | Passes when a user emails one image as TIFF and one as PDF, and an encrypted PDF cannot be opened without the right access. | contract page [735][contract 735] | Passed Dec 15 |
| R42.10 | Passes when the setting is turned on and a user's printout always shows the watermark. | contract page [749][contract 749] | Passed Dec 15 |
| R42.11 | Passes when test pages with social security numbers in different places come out with every number blacked out. | contract page [731][contract 731] | Failed Dec 15, passed Dec 18, [D12](07-test-results.md#defects) |

</details>

### R43 Deliver the training plans, guides and learning modules

Signed off by the city project manager on Jan 15, 2026. 2 checks passed later, the last one on Feb 12, 2026. Proof: Training package with both plans and the editable guides.

<details>
<summary>6 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R43.1 | Passes when the customer has both plans, covering content and delivery, and the trainers' records show experience in writing and giving training. | request page [933][request 933]; proposal page [786][proposal 786]; contract page [756][contract 756] | Passed Jan 15 |
| R43.2 | Passes when both sides have agreed on the list of modules, and each has a scenario based on the customer's own work. | proposal page [786][proposal 786] | Passed Jan 15 |
| R43.3 | Passes when the customer opens and edits a guide for end users, one for administrators and one for developers, and finds the agreed project documents. | proposal pages [765][proposal 765], [786][proposal 786], [794][proposal 794] | Passed Jan 15 |
| R43.4 | Passes when both sides have agreed on the list of user groups, each has had its own training, and the customer has the first-level support guides. | proposal page [786][proposal 786] | Passed Feb 4. It had to wait for the four training sessions. |
| R43.5 | Passes when both sides have agreed on the number and topics of the modules, and a user opens and completes each one. | proposal page [786][proposal 786] | Passed Jan 15 |
| R43.6 | Passes when each project phase has a record of a knowledge session held in person or by call and the written procedures handed over. | request page [933][request 933]; proposal page [791][proposal 791]; contract page [756][contract 756] | Passed Feb 12. It had to wait for the record of every phase. |

</details>

### R44 Train administrators, end users and the customer's own trainers

Signed off by the department leads on Feb 4, 2026. One check passed later, on Feb 27, 2026. Proof: Training record with agendas and attendance lists by role.

<details>
<summary>6 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R44.1 | Passes when both sides have agreed on the length and audience of each session and when Year 1 begins, and the record shows four sessions held in Year 1 at the agreed price for training. | request page [944][request 944]; proposal pages [766][proposal 766], [786][proposal 786], [787][proposal 787]; contract pages [759][contract 759], [761][contract 761] | Passed Feb 27. It had to wait for the invoice for the last session. |
| R44.2 | Passes when the training record shows users and security, user activity, licensing, cloud navigation, metadata, settings, folder security, audit trail and troubleshooting, plus the promised workflow and report training, in at least the promised five hours. | request page [933][request 933]; proposal pages [765][proposal 765], [787][proposal 787], [788][proposal 788]; contract page [756][contract 756] | Passed Feb 4 |
| R44.3 | Passes when the training record shows import and scanning, search, metadata and reports, navigation, export, and OCR and text, in the promised eight-hour course. | request page [934][request 934]; proposal pages [765][proposal 765], [786][proposal 786]; contract page [757][contract 757] | Passed Feb 4 |
| R44.4 | Passes when both sides have agreed on the routine tasks, and a customer trainer teaches a colleague each one without vendor help. | proposal page [787][proposal 787] | Passed Feb 4 |
| R44.5 | Passes when training takes place at the customer's facility and covers the system components, who gives ongoing support and the parts that are not standard to the customer's technical staff. | proposal page [786][proposal 786] | Passed Feb 4 |
| R44.6 | Passes when the customer gives an attendee list by role for each session, with a yes or no for system administrators in the user training. | proposal page [787][proposal 787] | Passed Feb 4 |

</details>

### R45 Put the support, update and warranty terms in writing

Signed off by the city project manager on Dec 19, 2025. One check passed later, on Feb 24, 2026. One check can only be run after the project. Proof: Signed support and warranty terms.

<details>
<summary>7 checks</summary>

|  | Test | Pages | Result |
| --- | --- | --- | --- |
| R45.1 | Passes when both sides have agreed on the warranty start, length, conditions and response times, and a signed document shows them because later claims are barred. | request page [931][request 931]; proposal page [779][proposal 779]; contract pages [715][contract 715], [726][contract 726] | Passed Dec 19 |
| R45.2 | Passes when both sides have agreed on the vendor's business hours, the response times, any hour limit and whether support costs extra after Year 1, a test request by phone, by email and by ticket is answered within them, online support works 24/7, and a technician connects remotely. | request page [945][request 945]; proposal pages [765][proposal 765], [767][proposal 767], [790][proposal 790], [791][proposal 791], [794][proposal 794]; contract pages [759][contract 759], [761][contract 761] | Passed Dec 19 |
| R45.3 | Passes when both sides have agreed in writing who installs updates and that major upgrades are covered, updates typically come each quarter, and the customer can download a fix from the support site at no added charge. | request page [945][request 945]; proposal pages [765][proposal 765], [767][proposal 767], [769][proposal 769], [791][proposal 791]; contract pages [747][contract 747], [760][contract 760] | Passed Feb 24. It had to wait for the first quarterly update. |
| R45.4 | Passes when both sides have agreed on which items are covered and how fast they are fixed, and each fault report shows a repair that meets this. | proposal page [765][proposal 765] | Passed Dec 19 |
| R45.5 | Passes when both sides have agreed on which professional standards apply, and each shortfall the customer promptly reports in writing within one year after completion is redone without charge. | request page [963][request 963] | After the project. The year of free rework runs until February 9, 2027. |
| R45.6 | Passes when the vendor's document lists any equipment supplied and gives parts availability, expected life in normal use and the return policy for each. | request page [931][request 931]; proposal page [779][proposal 779]; contract page [726][contract 726] | Not needed. The vendor supplied no equipment. |
| R45.7 | Passes when the customer inspects each delivered item and finds it new, of good quality and without defects. | request page [931][request 931]; proposal page [779][proposal 779]; contract page [726][contract 726] | Not needed. The vendor supplied no equipment. |

</details>

[contract 712]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=712
[contract 713]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=713
[contract 714]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=714
[contract 715]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=715
[contract 716]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=716
[contract 717]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=717
[contract 718]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=718
[contract 719]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=719
[contract 720]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=720
[contract 721]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=721
[contract 722]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=722
[contract 723]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=723
[contract 724]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=724
[contract 725]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=725
[contract 726]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=726
[contract 727]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=727
[contract 728]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=728
[contract 729]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=729
[contract 730]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=730
[contract 731]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=731
[contract 732]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=732
[contract 733]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=733
[contract 734]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=734
[contract 735]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=735
[contract 736]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=736
[contract 737]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=737
[contract 738]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=738
[contract 739]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=739
[contract 740]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=740
[contract 741]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=741
[contract 742]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=742
[contract 743]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=743
[contract 744]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=744
[contract 745]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=745
[contract 746]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=746
[contract 747]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=747
[contract 748]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=748
[contract 749]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=749
[contract 750]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=750
[contract 751]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=751
[contract 752]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=752
[contract 753]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=753
[contract 754]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=754
[contract 755]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=755
[contract 756]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=756
[contract 757]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=757
[contract 758]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=758
[contract 759]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=759
[contract 760]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=760
[contract 761]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=761
[proposal 764]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=764
[proposal 765]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=765
[proposal 766]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=766
[proposal 767]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=767
[proposal 768]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=768
[proposal 769]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=769
[proposal 771]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=771
[proposal 772]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=772
[proposal 774]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=774
[proposal 777]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=777
[proposal 778]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=778
[proposal 779]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=779
[proposal 780]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=780
[proposal 781]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=781
[proposal 782]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=782
[proposal 783]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=783
[proposal 784]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=784
[proposal 785]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=785
[proposal 786]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=786
[proposal 787]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=787
[proposal 788]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=788
[proposal 789]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=789
[proposal 790]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=790
[proposal 791]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=791
[proposal 792]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=792
[proposal 793]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=793
[proposal 794]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=794
[request 898]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=898
[request 899]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=899
[request 903]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=903
[request 904]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=904
[request 905]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=905
[request 907]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=907
[request 908]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=908
[request 909]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=909
[request 916]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=916
[request 917]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=917
[request 918]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=918
[request 919]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=919
[request 920]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=920
[request 921]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=921
[request 922]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=922
[request 923]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=923
[request 926]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=926
[request 928]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=928
[request 930]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=930
[request 931]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=931
[request 932]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=932
[request 933]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=933
[request 934]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=934
[request 935]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=935
[request 941]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=941
[request 942]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=942
[request 944]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=944
[request 945]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=945
[request 946]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=946
[request 949]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=949
[request 952]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=952
[request 954]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=954
[request 956]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=956
[request 957]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=957
[request 962]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=962
[request 963]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=963
[request 964]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=964
[request 965]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=965
[request 966]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=966
[request 967]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=967
[request 968]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=968
[request 969]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=969
[request 970]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=970
[request 972]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=972
[request 973]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=973
