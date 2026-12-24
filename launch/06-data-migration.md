# Data migration

Laserfiche document management system for Cooper City, Florida, September 2025 to March 2026. A dry run on paper, based on the published request, proposal and contract.

408,829 of 409,148 files are in the new system. That includes 6,118 files that were added after the count and followed during the [switch](08-cutover-plan.md#the-last-files). In the second check 2 of 400 sampled records were wrong, and the limit is 4.

## Scope

DocuWare is the city's old document system, and Laserfiche is the new one. Everything in DocuWare moves, for all seven departments. Several of them used another system before, Fortis (staff report page [708][background 708]), and 41,206 of the files come from there. The staff report expected about 250 GB (page [710][background 710]). Paper that was never scanned stays where it is, and so do files on the departments' own drives. After the count on November 19, files in DocuWare could be added but not changed or deleted.

|  | Requirement | Asked | Promised | Contract |
| --- | --- | --- | --- | --- |
| [R35](07-test-results.md#r35-move-existing-records-into-the-new-system) | Move existing records into the new system | [930][request 930], [944][request 944] | [766][proposal 766], [777][proposal 777], [780][proposal 780], [792][proposal 792] | [725][contract 725], [759][contract 759], [761][contract 761] |
| [R36](07-test-results.md#r36-show-files-can-be-imported-stored-and-taken-out-again) | Show files can be imported, stored and taken out again | [916][request 916], [930][request 930], [932][request 932] | [777][proposal 777], [783][proposal 783], [784][proposal 784] | [719][contract 719], [725][contract 725], [727][contract 727] to [729][contract 729], [735][contract 735], [738][contract 738], [739][contract 739] |
| [R37](07-test-results.md#r37-deliver-written-guidelines-for-keeping-converting-and-destroying-records) | Deliver written guidelines for keeping, converting and destroying records | [934][request 934], [968][request 968] | [789][proposal 789] | [719][contract 719], [757][contract 757], [758][contract 758] |

## Records by department

| Department | Files | GB | From Fortis | Missing Jan 8 | Missing Jan 20 | Sampled | Wrong Jan 8 | Wrong Jan 20 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| City Clerk | 96,412 | 61 | 14,020 | 2,025 | 88 | 90 | 4 | 0 |
| Human Resources | 38,254 | 14 | 4,310 | 583 | 12 | 45 | 1 | 0 |
| Finance | 112,870 | 58 | 12,896 | 1,845 | 97 | 100 | 4 | 1 |
| Grants Management | 9,746 | 5 | 0 | 3 | 3 | 30 | 0 | 0 |
| Utilities | 54,318 | 31 | 0 | 41 | 41 | 50 | 0 | 1 |
| Parks and Recreation | 17,605 | 9 | 0 | 9 | 9 | 30 | 0 | 0 |
| Community Development | 73,825 | 70 | 9,980 | 1,435 | 69 | 55 | 2 | 0 |
| All | 403,030 | 248 | 41,206 | 5,941 | 319 | 400 | 11 | 2 |

## Loads and checks

| When | What | Result |
| --- | --- | --- |
| Dec 10 to Dec 12 | Trial load with Parks and Recreation | 17,596 of 17,605 files arrived. The other 9 were damaged before. |
| Dec 15 to Jan 6 | Load of the other six departments | 397,089 of all 403,030 files were in at the end. |
| Jan 8 | First check: counts and 400 sampled records | Failed. 5,941 files missing, 11 records wrong. |
| Jan 14 to Jan 16 | Second load of the files from Fortis | The 35,584 files that were in already were taken out first. Then all 41,206 went in with their document types. |
| Jan 20 | Second check: counts and 400 new samples | Passed. 2 records wrong, and the limit is 4. |
| Feb 7 to Feb 9 | Load and check of the files added since the count | All 6,118 files arrived. None of 60 was wrong. |

## What went wrong

[D15](07-test-results.md#defects): 5,941 of 403,030 files were missing, and 11 of 400 sampled records had a wrong type or date. The limit is 4.

Cause: Files from Fortis only carry a code for their document type. For 35,584 of them the type was taken from the name of the cabinet, which didn't always match. The other 5,622 were in cabinets without a clear name, and the new system refused them. A table in the old Fortis database explains the codes, but it wasn't on the export list both sides had approved. The last 319 files were damaged in DocuWare already.

Fix: The table was exported, and its codes were matched to the new document types. The first copies were taken out, and all 41,206 files from Fortis were loaded again. The 319 damaged files are public records too, so they are kept in a closed folder with a list.

Cost: $2,100.00. 14 more hours to get the table of document types out of the old Fortis database and match its codes. Amendment 1 was approved on January 13, 2026.

## The ways to go on after the first check

The one in bold was chosen on January 13, 2026.

| Option | What it means |
| --- | --- |
| Go live on February 2 and repair the records afterward | The type of a document decides how long it's kept, so a record with the wrong type could be destroyed too early. The City Clerk's rule from October also says that nothing goes live with a serious defect open. |
| Load only the 5,941 missing files | 5,622 of them can't go in yet, because the table that explains their document codes wasn't on the export list. The other 319 were already damaged. The wrong types would stay as well. All 11 wrong records come from the four departments with files from Fortis, the system several departments used before DocuWare. |
| **Load all 41,206 Fortis files again** | The go-live moves by six business days. The city pays $2,100.00 for the 14 hours it takes to get the table and match its codes, and the vendor does the second load at its own cost. |

## Data mapping

| New field | In DocuWare | Rule |
| --- | --- | --- |
| Reference number | Number | Moves as text, so a zero at the start isn't lost. |
| Document type | Type. Files from Fortis only carry a code, and a table in the old Fortis database explains it | Every file needs one of the types from the approved design. It decides how long the file is kept. |
| Application name | Subject | Moves as it is. |
| Date received | Store date | The date of the stamp counts when there is one, so files from Fortis keep their first date. |
| Site address | Address, for Utilities and Community Development | Street names are written out the same way. |
| Department | The name of the file cabinet | It decides the folder and who may open it. |
| Keep until | Not in DocuWare | Worked out from the document type and the day its time starts. Invoices were filed after the payment, so their store date counts. For contracts, personnel files, grants and permits the departments gave lists with the day each one ended. |

## What is still open

- 319 files were damaged in DocuWare before the move. On January 20 the City Clerk accepted that they stay in a closed folder. The departments look for the paper originals.
- 2 wrong records in 400 mean that about 2,000 of all files could have a wrong type or date. Anybody who finds one reports it, and the City Clerk looks at both again before a record is destroyed.
- 3,912 contracts, personnel files, grants and permits weren't on the lists of the departments, so the system doesn't know when their time starts. None of them can be destroyed before somebody fills in the day.

[background 708]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=708
[background 710]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=710
[contract 719]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=719
[contract 725]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=725
[contract 727]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=727
[contract 729]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=729
[contract 735]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=735
[contract 738]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=738
[contract 739]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=739
[contract 757]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=757
[contract 758]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=758
[contract 759]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=759
[contract 761]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=761
[proposal 766]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=766
[proposal 777]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=777
[proposal 780]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=780
[proposal 783]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=783
[proposal 784]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=784
[proposal 789]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=789
[proposal 792]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=792
[request 916]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=916
[request 930]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=930
[request 932]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=932
[request 934]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=934
[request 944]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=944
[request 968]: https://mccmeetings.blob.core.usgovcloudapi.net/coopercity-pubu/MEET-Packet-c4d11038f9e249548b731851eff8b9b0.pdf#page=968
