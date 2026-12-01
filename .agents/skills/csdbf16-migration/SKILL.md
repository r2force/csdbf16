---
name: csdbf16-content-migration
description: Safe, auditable migration of the csdbf16 library site's articles and in-article images to AFCMS 0.1.0.
---

# csdbf16 content migration skill

1. Read root `AGENTS.md` and the complete migration plan. Preserve the current branch and all owner-provided source files.
2. Establish source availability with HTTP requests to the homepage, `robots.txt`, and sitemap. Establish AFCMS availability by downloading the exact release wheel and checking its pinned SHA-256. Do not work around a failed source using search snippets or guessed content.
3. Inventory first; do not mass-convert until articles, canonical URLs, page types, taxonomy and image references have been reconciled. Keep source URL, CMS ID (only if observed), category ancestry, extraction status, and target mapping auditable.
4. Select extraction logic by inspecting semantic HTML only. Never read design CSS/JS or visually inspect the old site. Preserve headings, paragraphs, lists, quotes, tables, links, image order, alt text and captions.
5. Match supplied images by reliable path/content evidence; when needed download referenced media and verify actual bytes, format, dimensions and SHA-256. Never choose a same-basename candidate without corroboration.
6. Derive content format, front matter, routes, CLI commands and preset behavior only from the pinned AFCMS wheel. Keep design/preset files untouched.
7. Make scripts deterministic and safe to rerun; produce CSV/JSON manifests and explicit unresolved records. Validate generated content against source inventory and build output.
8. Report what could not be completed and why. A blocked fetch, missing wheel, or unresolved mapping is not a successful migration.
