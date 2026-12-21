# Law Delta

[Law Delta](https://coolcode.ca/lawdelta/) searches provincial legislation and compares selected wording. The [province finder](https://coolcode.ca/lawdelta/provinces/) explains what each collection covers.

<!-- coolcode:guide -->
Open Manitoba’s response comparison to see 30 days change to 45 in section 11. In Nova Scotia, compare the 1993 Act with the replacement and check its commencement date. Five provinces have searchable indexes and the other five have selected sources. Paste any two passages into the local editor to mark changed words. The BC watchlist compares full sections of four privacy laws. The federal Privacy Act chart links directly to dated comparisons such as section 27 in June 2019.
Follow the 2019 amendments to Privacy Act sections 27 and 72 through the annual statute and Canada Gazette, Part III.
<!-- /coolcode:guide -->

## Provincial coverage

The [province finder](https://coolcode.ca/lawdelta/provinces/) searches title words across all ten provinces. It includes BC catalogue metadata and English links drawn from four more official indexes. Each source has different inclusion rules. Counts refer to indexed links. A search miss cannot establish that a law is absent or repealed.

| Province | Title source | Weekly response excerpt |
| --- | --- | --- |
| [Manitoba](https://coolcode.ca/lawdelta/provinces/mb/#watch) | Continuing consolidation, English Act links | Freedom of Information and Protection of Privacy Act, s. 11(1) |
| [New Brunswick](https://coolcode.ca/lawdelta/provinces/nb/#watch) | Consolidated statutes, alphabetical pages | Right to Information and Protection of Privacy Act, s. 11(1) |
| [Newfoundland and Labrador](https://coolcode.ca/lawdelta/provinces/nl/#watch) | Assembly statute title links | Access to Information and Protection of Privacy Act, 2015, s. 16(1) |
| [Nova Scotia](https://coolcode.ca/lawdelta/provinces/ns/#watch) | Assembly public statute PDF links | 1993 Freedom of Information and Protection of Privacy Act, s. 7(2) |

Alberta, Ontario, Prince Edward Island, Québec and Saskatchewan have a smaller hand-selected set of legislation or government and commissioner guides. Ontario also has a worked third-party notice comparison. The seven worked examples in `data/provinces/changes.json` quote short English excerpts. Their links identify official publishers, annual statutes, historical versions or consolidations. Some publishers mark particular versions unofficial. Live links can advance. Always check the full source, exceptions, transitional provisions and commencement. This is an independent reading aid.

The existing weekly catalogue command also runs `scripts/provinces.py` and `scripts/provision_watch.py`. Each can run separately. Title snapshots retain source page hashes and additions and absences since the preceding successful check. A link change can come from a renamed or moved page. Each excerpt monitor checks only a short anchored phrase. Changes elsewhere in the section can go undetected. The first successful read establishes a baseline. Later distinct phrases retain the observation time and source hash. The latest check time advances even on a match. A parser or fetch failure warns and leaves that source’s previous dated file intact. Check each `data/provinces/{code}.json` and `{code}-watch.json` individually via `checked_at`. Monitor the Nova Scotia transition and review the watched document when the replacement takes effect. At the December 4, 2026 review the Assembly listed April 1, 2027.

The source selector combines selected historical or enacted phrases with observations. The dates have separate meanings. A matching phrase does not imply identical laws. The local comparison editor ignores whitespace, marks word differences, and asks for shorter passages above its browser processing limit. Pasted text stays in the tab. Only the source pair selector creates a shareable comparison URL.

## British Columbia search

BC catalogue results put exact titles first, then the same title ending in Act, other title prefixes, other title matches and catalogue path matches. Ties retain source order. Check the year, chapter and official source before choosing between editions. Full-text section matches come from the four-document BC watchlist.

Try **Find consent provisions**, then **BC privacy sections**. Each preview shows words around a search term when it appears in the section text. Open any match, step through the results with Previous and Next, or use Back to results to resume at that precise record. While reading a match, Export section CSV saves just that section for the selected captures. Editing the section search, change filter or capture dates restores normal watchlist filtering. The catalogue query stays in this tab.

## Federal Privacy Act editions

[Open federal section history](https://coolcode.ca/lawdelta/federal/privacy-act/) or [compare section 27](https://coolcode.ca/lawdelta/federal/privacy-act/section-27/). Each changed-section link in the edition chart opens the dated comparison, including its wording and two official sources, with JavaScript on or off. The English watchlist covers sections 4, 6, 8, 12, 27, 69 and 72. The initial five historical editions start June 17 and June 21, 2019, October 1, 2022, September 1, 2023 and March 6, 2025. Each archive period comes from its own [Justice Canada point-in-time document](https://laws-lois.justice.gc.ca/eng/acts/P-21/PITIndex.html). The [federal XML](https://laws-lois.justice.gc.ca/eng/XML/P-21.xml) supplies separately dated consolidations. Justice Canada’s website can post a newer edition than the saved XML. The federal archive covers selected consolidation dates, not every amendment, section or schedule.

`python3 scripts/federal.py` reads new configured archived documents, then checks the official XML. The existing Monday 08:27 UTC collector runs it alongside BC collection. The federal index at `data/federal/privacy-act.json` records the last successful XML check (`checked_at` and `xml_checked_sha256`), the selected edition IDs, date ranges, fetch times, URLs, original document hashes and deduplicated normalized paragraphs. Unmodified source XML bytes are retained in gzip form under their SHA-256 in `data/federal/xml/`. Historic version ranges, XML current-to and section last-amended fields retain different meanings. The same document date can cover different unchanged sections. The browser compares marginal notes and numbered paragraphs with a line diff and leaves the original words in the full-section views. Historical notes and amendment citations remain accessible at the linked official sources. The [Justice Laws reproduction terms](https://laws-lois.justice.gc.ca/eng/FAQ/) permit accurate unofficial reproductions.

When the Justice Laws XML endpoint returns HTTP 403, 502, 503 or 504, the collector tries [the same Act in Justice Canada’s XML repository](https://github.com/justicecanada/laws-lois-xml/blob/main/eng/acts/P-21.xml). Both sources must pass the same title, consolidation and section validation. A consolidation older than the one on file fails the check. The index records the actual URL in `xml_checked_url`, and a second URL alone does not create an edition.

To add a historical edition, choose its exact starting date from the Justice Laws index and add it to `HISTORICAL` in `scripts/federal.py`. To extend the section set, confirm a matching printed section exists in each selected edition, update `SECTIONS`, and rebuild all editions from their official source texts. Keep existing published observations when migrating the archive. For a routine update, run the collector, unit tests, build and Chromium smoke test before publishing. Text queries stay in the browser. Shared federal URLs contain the section and selected edition identifiers.

## Exact watchlist

| Document | CiviX document ID | Source XML |
| --- | --- | --- |
| Freedom of Information and Protection of Privacy Act | `96165_00_multi` | [Complete XML](https://www.bclaws.gov.bc.ca/civix/document/id/complete/statreg/96165_00_multi/xml) |
| Personal Information Protection Act | `03063_01` | [Complete XML](https://www.bclaws.gov.bc.ca/civix/document/id/complete/statreg/03063_01/xml) |
| Freedom of Information and Protection of Privacy Regulation | `155_2012` | [Complete XML](https://www.bclaws.gov.bc.ca/civix/document/id/complete/statreg/155_2012/xml) |
| Personal Information Protection Act Regulations | `473_2003` | [Complete XML](https://www.bclaws.gov.bc.ca/civix/document/id/complete/statreg/473_2003/xml) |

The initial real capture has **207 sections and schedules**. This is a complete-text watchlist of these four documents, not coverage of all BC law. The full FOIPPA document uses the API's documented `_multi` identifier; its unsuffixed `96165_00/xml` resource is an HTML table of contents and is rejected by the parser.

## Collection permission and source policy

[Official API overview](https://www.bclaws.gov.bc.ca/civix/template/complete/api/index.html) explicitly offers REST/XML retrieval for third-party applications under the [King's Printer Licence](https://www.bclaws.gov.bc.ca/standards/Licence.html). [Document API documentation](https://www.bclaws.gov.bc.ca/civix/template/complete/api/API_document.html) specifies `/xml` and full multi-document access.

The site's `robots.txt` observed on 2026-11-22 disallows generic crawlers (`User-agent: *; Disallow: /`) while allowing named search engines. This application uses the expressly offered, documented REST API for four fixed full-text resources and a paginated document-title catalogue; it never crawls HTML, follows discovered links, impersonates search engines, rotates IPs or bypasses blocks. The full-text collector spaces requests by two seconds. The title collector starts at most one request per second with at most four in flight, and caches completed pages for the day to resume transient failures. Both stop on denied responses. No API key is needed.

## Dates and comparison model

`captured_at` is our observation time. Per-source `retrieved_at`, HTTP Last-Modified/ETag when supplied, exact XML hash and original source URL are preserved. A missing source date is shown as missing.

Printed section numbers identify sections; schedule titles identify whole schedules. Generated XML IDs are evidence only and do not determine matching. Inline text is retained, whitespace normalized and block boundaries preserved. Section heading or text changes are visible; formatting-only whitespace is ignored. Schedules, including tables, are compared as entire units. The raw XML retains source comments and notices. Textual normalization is a reading aid and can omit visual layout, so consult the source for forms or complex tables.

Initial captures produce `baseline`, never additions. Later captures distinguish additions, removals, text changes and unchanged units. The browser lets readers choose any two retained captures in chronological order, search both versions, view changed lines and export section CSV. Observation intervals are not legal commencement dates.

Regulation `amend/@effective`, `regnum`, `added` and `bullId` fields are copied verbatim into a separate document-level annotation list. They are not assigned to section changes. The current Personal Information Protection Act Regulations XML includes a future `2027-08-01` annotation; it is explicitly labelled as future relative to the capture. Royal assent, deposition and original effective-date fields are kept separately. No commencement date is inferred where XML does not supply one. This is not a historical point-in-time reconstruction or legal advice.

## Reproducible data and deployment

- Schedule: **08:27 UTC Mondays**, `27 8 * * 1`, in `.github/workflows/pages.yml`.
- `python3 scripts/collect.py` fetches four XML resources, rejects HTML/DTD/entity documents, validates expected titles and nonempty unique numbered units, and saves only after all four parse successfully. HTTP 502, 503 and 504 are retried twice with waits of two and four seconds. Access denials stop the check immediately.
- Exact sources live under `data/raw/<sha256>.xml`; dated, immutable normalized captures are in `data/history/`. `data/manifest.json` verifies all raw and normalized hashes on every build. New captures never overwrite old captures.
- `data/index.json` is a small hub summary of coverage, unit count, capture timestamp, baseline/change status and latest path.
- Normal builds are offline. A scheduled/manual refresh must pass Node/Python/browser checks before its data is committed and the same build is deployed. If a source or validation fails, the prior deployment remains available.

```sh
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
```

CI performs Playwright checks at a Pages project subpath, including real baseline text, four-document navigation, search, change filters, annotations, CSV, safe literal input, desktop/mobile layout and screenshots. App/runtime dependencies: Python standard library and browser JavaScript only. Playwright is test-only. Do not commit `dist/` or add a `CNAME`.

## Privacy and related tools

Filters and CSV export run in tab memory. No pasted legal text is uploaded; the browser reads only static data files. A shared CoolCode counter records aggregate opens without search strings. [ATIP Records Explorer](https://coolcode.ca/atip/) provides a related path into access-to-information records.

## Required attribution

These materials contain information that has been derived from information originally made available by the Province of British Columbia at: http://www.bclaws.gov.bc.ca and this information is being used in accordance with the King's Printer Licence – British Columbia available at: https://www.bclaws.gov.bc.ca/standards/Licence.html. They have not, however, been produced in affiliation with, or with the endorsement of, the Province of British Columbia and THESE MATERIALS ARE NOT AN OFFICIAL VERSION.

Software: MIT. BC legislative data: King's Printer Licence – British Columbia (v1.1), not the Open Government Licence. The mandatory attribution also appears prominently in the app. No provincial logo or endorsement is claimed.


## Added browser workflow

Search the wider BC legislation title catalogue and full text across the four privacy laws in the selected capture. Each result list starts with up to 25 matches. Use Show more at the end of either list to reach all matches. Historical versions and legislative change tables are labelled separately. Open a section to inspect its recorded text and compare captures. Observation dates are distinct from effective dates. In the separate federal Privacy Act collection, search seven numbered sections, choose two Justice Canada editions, and open the official sources for both. The section 27 guide compares the June 17 and June 21, 2019 consolidations. Share the exact selection or export its wording, section links and capture receipts.

The weekly workflow refreshes the four immutable full-text captures and a separate static title catalogue through the documented CiviX search API. Catalogue metadata is replaced atomically only after complete pagination and validation. Identical documents indexed under different source parents are merged with all parent IDs retained; repeated or conflicting records fail validation. Source hit counts and merged alias counts are preserved. Browser searches never call BC Laws. The catalogue is not a full historical text archive.

<!-- schedule-reliability -->
## Schedule reliability

Public GitHub repositories can have scheduled workflows disabled after 60 days of inactivity. A separate weekly [schedule guard](.github/workflows/schedule-guard.yml) calls GitHub's enable-workflow API for an explicit list of refresh workflows and itself. It can restore workflows disabled for inactivity, preserves manually disabled workflows, and runs independently of collection failures.

The separate schedule guard remains a mitigation, not a scheduling guarantee. The independent [CoolCode refresh watchdog](https://github.com/jsdyer/jsdyer.github.io/blob/main/services/refresh-watchdog/README.md) is maintained in GitHub and uses the generated workflow and freshness registry; do not maintain another target list here. Using it requires installation on a Linux server and GitHub credentials with access to this repository. A generated target does not prove that a private server has adopted it; verify the installed service's report. The guard does not collect data, create dummy commits or change source/check timestamps. Successful collection and published data freshness still need monitoring.
<!-- /schedule-reliability -->

The two reviewed statutory links stay labelled 2019 when readers switch date pairs. Check the annual statute and commencement provisions before adding another instrument.
