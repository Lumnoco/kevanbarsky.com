---
title: How to write a post
description: Template for new posts. Drafts only appear in local dev.
date: 2026-10-27
draft: true
---

This is a template, not a real post. It only shows up while running `npm run dev`
because `draft: true` keeps it out of the production build.

To write a post:

1. Copy this file to `src/content/blog/<short-name>.md`. The file name becomes the URL:
   `/blog/<short-name>/`.
2. Fill in `title`, `description` and `date` at the top.
3. Set `draft: false` (or delete the line) when it's ready to publish.

Markdown works as usual: **bold**, *italics*, [links](https://astro.build), lists,
and code blocks.
