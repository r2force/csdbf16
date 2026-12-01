# AFCMS 0.1.0 wheel inspection record

Source: only `migration/vendor/afcms-0.1.0-py3-none-any.whl` provided in the CI snapshot.
SHA-256 verified: `53cf903fb89bfdf242e65e76e5761c7d04ba14635925084a8516f1bcf7092a22`.
Python requirement from wheel metadata: `>=3.12`. The local runner is Python 3.11.2, so AFCMS was not installed or run locally. No GitHub AFCMS repository or external documentation was consulted.

Files listed in `migration/reports/wheel-files.txt`; the following wheel-internal documents/examples/schemas were actually read:

- `afcms/presets/common/README.md`
- `afcms/presets/common/AGENTS.md`
- skills: `cms-overview`, `content-authoring`, `content-modeling`, `image-optimization`, `publishing`, `quality-assurance` under `afcms/presets/common/skills/`
- `afcms/presets/editorial/content/articles/example-article.md`
- `afcms/presets/editorial/data/navigation.yml`, `data/categories.yml`, `data/collections/places.yml`
- `afcms/presets/editorial/components/gallery/schema.json`, `components/gallery/examples/basic.md`
- `afcms/presets/common/requirements.lock`
- `afcms-0.1.0.dist-info/METADATA`

Contracts directly evidenced by these files:

- AFCMS 0.1.0 requires Python 3.12+ and is a static Markdown/Jinja/data site generator.
- Article example demonstrates `id`, `title`, optional `description`, `status`, `route`, `date`, `image`, and `image_alt` in front matter.
- Common instructions specify `.md` for text, `.md.j2` for Markdown that uses data/components, `.html.j2` for exceptional pages; extra fields belong in `metadata`; IDs should be explicit; `url_for()` and `asset_url()` are used for local references.
- Editorial navigation is a flat sequence of `{id, label}` records. Categories are a separate flat list of `{id, label}`; collection example uses `paths` and `order`.
- `gallery` takes an `images` list with required non-empty `src` and `alt` strings; the example uses `component("gallery", images=[...])` from `.md.j2`.
- The exact dependency lock exists at `afcms/presets/common/requirements.lock` and was copied unchanged to `migration/vendor/afcms-requirements.lock`.

Not yet evidenced/executed: `site.yml` full schema, CLI command forms/output, `init-site --dry-run`, `afcms schema front_matter`, `validate`, `check`, `build`, `report`, `index`, and `preview`. Do not infer these from another AFCMS version. Use the 0.1.0 package's CLI/help or implementation (only if the bundled docs do not resolve the contract) on a Python 3.12+ runner before site initialization and validation.

No design/preset CSS, JS, layout, partial, macro, template, or visual asset was opened or modified as part of this inspection.
