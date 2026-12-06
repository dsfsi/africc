# Ethics, licensing & data governance

This document states how AfriCC is released, why, and how to request changes. It
covers the **corpus**; the `africc` **code** is Apache-2.0 (see [LICENSE](../LICENSE)).

## Release model: indices, not text

AfriCC is distributed as **per-document indices** — each document's Common Crawl
WARC pointer (`warc_filename` + byte offset + length + `crawl` id), plus this
`africc` tool, plus the human annotations keyed to document ids. The crawled
**text is not redistributed**; you reconstruct it locally with `africc populate`
and `africc extract`. The index and the released artifact are the same object.

Two reasons:

1. **Ethics and safety.** Re-shipping raw web text would mean redistributing
   whatever personal data (PII), unvetted, or otherwise sensitive content the
   crawled pages happen to contain. Releasing pointers + code instead means each
   user fetches the content themselves, under their own responsibility — we are
   not the redistributor of the page contents.
2. **Per-source licensing.** AfriCC integrates several upstream corpora, and some
   of their licences do not permit us to redistribute their text. Keeping to
   indices lets every source be included on equal terms, with provenance retained
   so any source can be filtered out on request.

## Provenance and per-source terms

Every document retains its `source` and provenance, so documents from a given
source can be included or excluded on request. The content derives from Common
Crawl and from CommonCrawl-derived corpora (FineWeb-2, MADLAD-400, HPLT-v2, WURA,
GlotCC-v1), **each under its own terms**. When you reconstruct the corpus you are
fetching from Common Crawl, and the resulting text remains subject to Common
Crawl's terms of use and the originating websites' rights.

> **Maintainers:** fill in the per-source licence table before public release —
> the governing licence for each of FineWeb-2 / MADLAD-400 / HPLT-v2 / WURA /
> GlotCC-v1 / the AfriCC crawl, and the overall release licence for the index +
> annotations. This mirrors the corpus paper's §10, which still lists these as to
> be finalised. Do not state a specific licence here until it is confirmed.

## Personal data (PII)

The corpus is built from public web pages and we do not deliberately collect
personal data beyond what those pages already expose publicly. Because the text
is not redistributed, no PII is published by this project directly. If you
reconstruct the corpus, you are responsible for handling any personal data it
contains in line with your jurisdiction's data-protection law.

> **Maintainers:** confirm the PII statement for the datacard — whether any PII
> scrubbing/entity-redaction is applied during `extract`, and if so, document it
> here and implement it as an option. As shipped, `africc extract` does **not**
> perform PII redaction.

## Takedown and opt-out

If you are a site owner or rights holder and want your content excluded, or a data
subject requesting removal of personal data: open an issue, or contact the
maintainers, with the URL(s) or host. Because the release is index-based, removal
is a matter of dropping the matching document ids / hosts from the published index
and annotations; downstream users are asked to refresh to the updated index.

> **Maintainers:** add the takedown contact (an email or issue-label) and the
> turnaround commitment before public release.

## Intended use and limitations

- **Intended use:** research on African-language NLP — corpus construction,
  continued pretraining, language identification, and evaluation.
- **Language labels are automatic.** Documents are labelled by AfroLID + GlotLID,
  not by native speakers; close languages are confused in systematic ways (see the
  corpus paper's LID-agreement analysis). A human-review effort is in progress.
- **Not a curated or safety-filtered corpus.** It is cleaned web text; it has not
  been filtered for toxicity, bias, or factual accuracy. Treat it accordingly in
  downstream models.

## Citation

If you use AfriCC, please cite the corpus paper (citation to be added on release).
