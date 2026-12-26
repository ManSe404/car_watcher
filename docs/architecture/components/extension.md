---
id: extension
name: "Chrome extension"
description: "Reads car fields from pages the user opens and from the pinned worker tab, and sends them to the host"
kind: service
zone: "Browser"
status: unchecked
evidence: code
checked: 2026-12-26
links:
  - to: site
    what: "fetches the site's own Next.js page data, same-origin, one request at a time"
    status: unchecked
  - to: host
    what: "sends captures and asks for work, Chrome native messaging"
    status: unchecked
open:
  - "The worker ignores a capture the host rejects (roadmap 1)."
  - "An unrecognised ad page is judged gone, not drift (roadmap 2)."
---

# Chrome extension

## What it does

Page hook, collector content script, background service worker with an outbox, popup and the badge on ad pages. Details: [reference/services/extension.md](../../reference/services/extension.md). The project is paused, so the status is `unchecked`: the code and its tests pass, and nothing is collected.

## Where it runs

In the user's Chrome, loaded unpacked from `extension/.output/chrome-mv3`.

## Code

`extension/` (WXT, TypeScript, Zod); the allow-list of fields is `extension/lib/extract.ts`.
