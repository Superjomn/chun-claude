# Deck

Replace this description with the topic, audience, and reading/presentation mode.

## Run and build

After the author installs compatible `@slidev/cli` and `@slidev/theme-default` versions
and commits the generated lockfile:

```bash
npm ci
npm run dev
npm run build
```

Edit `slides.md` and `styles/index.css`. Store local images in `public/images/` and
reference them as `/images/name.png`. Build output is in `dist/`.

## Cortex tags

Set deck tags in the opening YAML headmatter of `slides.md`, alongside the Slidev settings:

```yaml
---
theme: default
title: My deck
tags: [slidev, systems, project/cortex]
colorSchema: light
---
```

For new decks, keep `slidev` and add relevant topic tags, respecting user-supplied tags.
Preserve existing tags on revisions unless changes are requested. Cortex reads only the
opening frontmatter; tags on individual slides do not populate its document tag index.
Slash-separated tags such as `project/cortex` create a hierarchy. Cortex must index the
Markdown file for its tags to appear. The `slidev` tag classifies the deck; it does not
enable a Cortex renderer.

## Sources

Replace this section with source paths/URLs, relevant refs/commits, sections using them,
and any clearly labeled illustrative examples or outstanding evidence.
