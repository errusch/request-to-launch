# Process analysis: invoice approval

Laserfiche document management system for Cooper City, Florida, September 2025 to March 2026. A dry run on paper, based on the published request, proposal and contract.

The vendor's business analyst interviewed all seven departments between October 27 and November 7, 2025. Invoice approval touches every one of them. An invoice arrives by email, the department that ordered the work checks it, and Finance pays it. The contract asks for payment within 30 days where possible (page [714][contract 714]), and the request allows 45 (page [905][request 905]). Nobody had measured how long that takes, so the analyst followed 30 invoices from September 2025 from the email to the payment. They took 14 business days on average. The new system counts the days for every invoice.

<picture>
  <source media="(max-width: 600px)" srcset="process-phone.svg">
  <img src="process.svg" alt="Invoice approval, before and after. Before: 14 business days. Accounts Payable: Prints the email and passes the invoice on, 2 days; Department: Checks the work, signs the paper and sends it back, 6 days; Accounts Payable: Looks for the contract and the order and compares the prices, 2 days; Finance lead: Signs the payment, 3 days; Accounts Payable: Pays, then scans and files the paper, 1 day. With the new system: 5 business days. Accounts Payable: Enters the order number, and the system finds the contract, 1 day; Department: Checks the work and approves on screen, 2 days; Finance lead: Sees the contract next to the invoice and approves, 1 day; Accounts Payable: Pays. The invoice is filed already, 1 day." width="838">
</picture>

<details>
<summary>Open the steps as tables</summary>

### Before: 14 business days

|  | Who | Step | Business days |
| --- | --- | --- | ---: |
| 1 | Accounts Payable | Prints the email and passes the invoice on | 2 |
| 2 | Department | Checks the work, signs the paper and sends it back | 6 |
| 3 | Accounts Payable | Looks for the contract and the order and compares the prices | 2 |
| 4 | Finance lead | Signs the payment | 3 |
| 5 | Accounts Payable | Pays, then scans and files the paper | 1 |

### With the new system: 5 business days

|  | Who | Step | Business days |
| --- | --- | --- | ---: |
| 1 | Accounts Payable | Enters the order number, and the system finds the contract | 1 |
| 2 | Department | Checks the work and approves on screen | 2 |
| 3 | Finance lead | Sees the contract next to the invoice and approves | 1 |
| 4 | Accounts Payable | Pays. The invoice is filed already | 1 |

</details>

## What the interviews showed

| What people said | Requirement | How the system answers it |
| --- | --- | --- |
| Nobody can see where an invoice is, so people call or walk over. | [R29](07-test-results.md#r29-build-the-agreed-workflows-and-set-up-the-workflow-designer) | The workflow shows whose turn it is. A task that waits for more than two business days goes to the department lead, and after two more to the City Manager's office. |
| The contract, the order and the invoice are in three places under three names. | [R25](07-test-results.md#r25-set-up-folders-templates-versions-and-everyday-document-tools), [R27](07-test-results.md#r27-set-up-search-by-document-details-text-and-spoken-words) | All three carry the vendor and the order number, so one search shows them together. |
| An invoice without an order number goes around twice. | [R25](07-test-results.md#r25-set-up-folders-templates-versions-and-everyday-document-tools) | The template for invoices can't be saved without the number. |
| The approval is a signature on paper, and it isn't in the file until the paper is scanned. | [R29](07-test-results.md#r29-build-the-agreed-workflows-and-set-up-the-workflow-designer), [R41](07-test-results.md#r41-turn-on-the-advanced-audit-trail-and-activity-reports) | The approval is kept with the invoice, with the name, the day and the time. |
| It takes a call to the City Clerk to know when an old invoice can go. | [R32](07-test-results.md#r32-set-up-records-management-with-retention-holds-and-destruction) | The document type decides it. An invoice is kept for five fiscal years after the payment. |

## Where people disagreed

|  | What they wanted | Decision |
| --- | --- | --- |
| How long an approval may wait | Finance wanted one business day. The departments wanted five, because the person who approves is often out in the field. | Two business days. Then the task goes to the department lead, and after two more to the City Manager's office. If both approvals take all four days, the invoice is still paid on the tenth. (City project manager, Nov 13) |
| Small purchases without an order | Finance wanted an order number on every invoice. Parks and Recreation buys small things without an order. | Each department gets one order a year for small purchases, and those invoices carry its number. (City project manager, Nov 13) |
| Who may open a personnel file | The department leads wanted to open the files of their own people. Human Resources wanted nobody else in them. | Only Human Resources and the City Clerk, who answers records requests for them. A department lead asks Human Resources. (City Clerk, Nov 18) |

## After the go-live

412 invoices arrived between February 10 and March 6, 2026, and all of them were paid by March 12. They took 5 business days on average, and the slowest took 9. A department lead had to step in for 31 of them, because a task had waited for more than two business days.

[contract 714]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=714
[request 905]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=905
