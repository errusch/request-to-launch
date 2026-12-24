# Run it on your own deal

Put the PDFs of one deal into a folder of their own and describe them in a file called `deal.json`.

```text
deals/your-deal/
  deal.json
  pdf/request.pdf
  pdf/proposal.pdf
  pdf/contract.pdf
```

```json
{
  "id": "your-deal",
  "title": "Document system",
  "customer": "The customer's name",
  "vendor": "The vendor's name",
  "value": "87955.25",
  "source_url": "https://where-the-files-are.example/deal",
  "documents": [
    { "role": "request", "label": "Customer's request", "pdf": "pdf/request.pdf", "url": "https://where-the-files-are.example/request.pdf" },
    { "role": "proposal", "label": "Vendor's proposal", "pdf": "pdf/proposal.pdf", "url": "https://where-the-files-are.example/proposal.pdf" },
    { "role": "contract", "label": "Contract", "pdf": "pdf/contract.pdf", "url": "https://where-the-files-are.example/contract.pdf" }
  ]
}
```

- Only the contract is required. With all three documents, the tool can also show what changed before the contract was signed.
- Each role takes one PDF. Join a contract and its amendments into one file first.
- `value` is the total shown in the contract. Leave it out if there isn't one.
- A fourth role, `background`, takes documents that explain the deal but aren't binding, such as a staff report.
- `url` is where your colleagues can open that document. Every task in Jira links to the page a requirement came from.
- If all the documents come from one large file, leave `url` out and use that file's address as `source_url`. Then add `first_page` to each document, which is the page it starts on in the large file.
- `title` and `customer` have to match the deal in Salesforce, unless you let the tool make the deal.
- `not_read` is a sentence of your own about pages you left out. The approval page shows it with the list of documents.

Then start the reading.

```bash
uv run launch read deals/your-deal
```

This uses the `claude` command of [Claude Code](https://code.claude.com/docs) and counts toward its plan. To use the Claude API, sign in once and choose that engine:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
uv run --extra api launch read deals/your-deal --engine api
```

The documents are sent to Claude, so first check that you're allowed to share them. The model is Claude Opus 5.6, which needs 30 days of data retention on your account. With `--engine api`, another Claude model answers when this one declines a question. Every answer is saved in the deal's `work` folder. If the reading stops, start it again and it picks up where it left off.

Plan on 20 to 40 minutes. At API prices, 37 scanned pages cost about $10 and 44 cost about $11. The 161 pages of the Cooper City deal cost about $24 without the step that asks for missing facts.

When it is done, open the approval page.

```bash
uv run launch review deals/your-deal
```

If a document counts in business days, the plan leaves out weekends and US federal holidays.

Let the reading finish before you approve or change anything. If you run it again, it can group the requirements differently, and the tool undoes any decision on a requirement whose wording has changed.

## Write the project documents

Once the launch is over, the tool can write its documents, from the traceability matrix to the closeout. For that it needs one more file in the deal's folder. `history.json` is the launch record: who owned what, the planned and the real dates, every answer, every test run and a note for each week. The [one in the example](../deals/cooper-city/history.json) shows what goes where.

Some parts are optional: the goals and scope, the process before and after, the system design, the data move, the switch to the new system and the invoices. Leave out what your launch didn't have, and the documents skip it.

```bash
uv run launch report deals/your-deal out/your-deal-launch
```

The tool compares the record with the requirements first. If something is missing, or two entries can't both be true, it says what and writes nothing. People are listed by their role.

The approval page then has a link to the weekly status. Until you decide something on the page yourself, it also opens with the answers and results from the record. To start without them, add `--from-start` to `launch review`.

## Show it to someone who has nothing installed

`launch copy` writes the approval page as plain files into `out/your-deal`. Put that folder on any web host. A visitor can open every page and try every button, and nothing they do is saved. If the deal has a launch record, the copy opens with its results, and the visitor can go back to the beginning and decide everything again.

The form for changing a requirement is shorter in that copy. It leaves out the stage, the due date and the list of lines.

```bash
uv run launch copy deals/your-deal out/your-deal
```

The copy holds every page the tool read, so only do this with documents you're allowed to publish.
