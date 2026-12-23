---
name: search-prior-art
description: Find 3GPP documents about a technical feature that were public before a given date, with dates and quotes. Use for prior-art searches, novelty checks and finding who proposed something first.
---

Find the 3GPP documents that described this feature before the cut-off date, using the 3GPP Scout tools.

1. Split the feature into its elements and number them.
2. For each element, search meeting documents and specs. Filter meeting documents by upload date (posted_until, set to the day before the cut-off), not by meeting date, because papers are often uploaded before the meeting. Repeat with synonyms and the terms used at the time, which can differ from today's. For older meetings Scout matches titles, not text, so try short title words too.
3. Spec search shows the newest version. For each clause that shows an element, use clause_history to find a version uploaded before the cut-off, and read and quote that version. Scout keeps only the last version or two of each release, so if no version from before the cut-off shows the element, look for the change request or paper that added the text.
4. Open every document you list. Quote the passage that shows the element, and say "partly" when its wording is looser than the element. If a quote is another company's comment, name that company.
5. Give each document's date and say what kind of date it is: upload or publication.
6. Put a document in the table only if that date is before the cut-off. List separately, and do not count, documents without such a date and later ones that are close in content.

Answer with a table: document, source company, date and kind of date, elements shown, quote. Then say which elements you did not find in any document, which groups and meetings you could not search, that papers without an upload date were not searched, and which single document in the table shows the most elements clearly, without counting "partly". On a tie, name the earliest. Do not give a legal opinion on novelty.
