# System design

Laserfiche document management system for Cooper City, Florida, September 2025 to March 2026. A dry run on paper, based on the published request, proposal and contract.

The design follows from the interviews in the seven departments. The City Clerk checked how long each document type is kept, and the city project manager approved the design on November 21, 2025, before the setup began.

The design covers these requirements: [R23](07-test-results.md#r23-deliver-the-requirements-analysis-solution-design-and-test-plan), [R24](07-test-results.md#r24-set-up-the-hosted-system-and-open-it-on-all-devices), [R25](07-test-results.md#r25-set-up-folders-templates-versions-and-everyday-document-tools), [R27](07-test-results.md#r27-set-up-search-by-document-details-text-and-spoken-words), [R29](07-test-results.md#r29-build-the-agreed-workflows-and-set-up-the-workflow-designer), [R30](07-test-results.md#r30-set-up-the-electronic-forms-designer-and-form-routing), [R31](07-test-results.md#r31-connect-microsoft-office-e-signature-and-other-business-systems), [R32](07-test-results.md#r32-set-up-records-management-with-retention-holds-and-destruction), [R33](07-test-results.md#r33-set-up-the-read-only-public-portal), [R40](07-test-results.md#r40-set-up-user-licenses-sign-in-rules-and-permissions), [R41](07-test-results.md#r41-turn-on-the-advanced-audit-trail-and-activity-reports), [R42](07-test-results.md#r42-show-that-stored-shared-and-printed-documents-are-protected).

## Folders

- Each department has its own folder. It holds a folder for each document type, with one for every year.
- Contracts and purchase orders are in one shared folder that all seven departments can read.
- Personnel files are in a folder that only Human Resources and the City Clerk can open.
- The system names each file from its details, like "Invoice 4471, order 20881".

## Document types

The design has 34 document types. These ten are the ones the departments file most. How long each one is kept follows Florida's general records schedule for state and local government (GS1-SL). The number in brackets is its item there.

| Document type | Filed by | Details it needs | Kept |
| --- | --- | --- | --- |
| Invoice | Finance | Vendor, order number, date, amount, day of the payment | 5 fiscal years after the payment (435) |
| Contract | Finance | Other party, start, end, department | 5 fiscal years after it ends (65) |
| Minutes of a public meeting | City Clerk | Board, day of the meeting | Permanently (32) |
| Records request | City Clerk | Request number, day received, day answered | 1 fiscal year (23) |
| Personnel file | Human Resources | Employee number, last day of work | 25 fiscal years after the last day of work, or 50 for people outside the state's retirement system (19, 162) |
| Grant file | Grants Management | Grant number, end of the grant | 5 fiscal years after the grant ends (422) |
| Work order | Utilities | Order number, address, date | 3 fiscal years (141) |
| Facility rental | Parks and Recreation | Facility, day of use, renter | 5 fiscal years (270) |
| Building permit | Community Development | Permit number, address, day it closed | 10 years after it closes or expires (286) |
| Letters and emails on daily business | Every department | Sender, day received, subject | 3 fiscal years (17) |

## Who may do what

| Group | Own folder | Contracts and orders | Workflow tasks | Public portal | Records past their date | Settings |
| --- | --- | --- | --- | --- | --- | --- |
| Full license<br>One person in each of the seven departments | Read, add and change | Read. Finance can add | Start and approve | no | no | no |
| Read-only license<br>One person in each of the seven departments | Read | Read | Approve | no | no | no |
| City Clerk<br>The full license of that department | Read, add and change | Read and add | Start and approve | Publish and hide | Hold, or approve that they are destroyed | no |
| System administrator<br>One full license | no | no | Build and change | no | no | Accounts, rights and settings |
| City Manager's office<br>One read-only license | Read every folder except personnel files | Read | Approve | no | no | no |
| Visitors of the public portal<br>Everybody, without a license | no | no | Send a form | Read and download | no | no |

## Workflows

| Workflow | Starts when | Goes to | Ends when |
| --- | --- | --- | --- |
| Invoice approval | An invoice arrives by email | Accounts Payable, the department that ordered the work, the Finance lead, Accounts Payable | The invoice is paid and filed with its approvals |
| Records request | Somebody sends the form on the public portal | City Clerk, the department that has the record, City Clerk | The record is sent with personal numbers blacked out, or the reason against it is on file |

## Forms

- Records request, for everybody on the public portal
- Question about a permit, for everybody on the public portal
- New employee, for Human Resources

## Sign-in, connections and safety

|  | How it is set up | Requirement |
| --- | --- | --- |
| Signing in | With the account each person already has in the city's network, and a second check. After 15 idle minutes the system signs the person out. | [R40](07-test-results.md#r40-set-up-user-licenses-sign-in-rules-and-permissions) |
| Connections | Word, Excel, PowerPoint and Outlook save into the system. DocuSign sends a paper out for signature, and the signed copy comes back. | [R31](07-test-results.md#r31-connect-microsoft-office-e-signature-and-other-business-systems) |
| Storage | In the US West (Oregon) region of the cloud service (contract page [754][contract 754]). The licenses come with 800 GB, and the records take 248. | [R24](07-test-results.md#r24-set-up-the-hosted-system-and-open-it-on-all-devices) |
| Backup | Every night, encrypted. A lost file has to be back within one business day. | [R42](07-test-results.md#r42-show-that-stored-shared-and-printed-documents-are-protected) |
| Audit trail | The system logs who opened, changed or exported a record. An export needs a reason. | [R41](07-test-results.md#r41-turn-on-the-advanced-audit-trail-and-activity-reports) |
| Personal numbers | Social security numbers are blacked out before a record goes into the public portal. | [R33](07-test-results.md#r33-set-up-the-read-only-public-portal), [R42](07-test-results.md#r42-show-that-stored-shared-and-printed-documents-are-protected) |

[contract 754]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=754
