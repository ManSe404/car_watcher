# Architecture overview

How Car Watch is built: a Chrome extension that collects, and a Python service on the same computer that stores,
plans and analyses. The diagrams are in [../diagrams/](../diagrams/): [context](../diagrams/context.md),
[containers](../diagrams/container.md), [pages you open](../diagrams/flow-page-capture.md) and
[planned collection](../diagrams/flow-collection.md). Each part has its own file under `components/`, the two
deployables first: [the extension](components/extension.md) and [the service](components/host.md), then the
[UI](components/ui.md), the [valuation](components/revalue.md) and the [database](components/db.md). The flows and
the failures are in [runtime.md](runtime.md), privacy, the security of the UI and errors in
[crosscutting.md](crosscutting.md), the stored data in [data.md](data.md). The rules every change must keep are in
[AGENTS.md](../../AGENTS.md).

## Context

- **The site.** polovniautomobili.com is a Next.js site. Each page carries its data as JSON (`__NEXT_DATA__` on a
  full load, `/_next/data/{build}/{locale}{path}.json` when you click inside the site). Car Watch reads that JSON
  and nothing else.
- **Your browser.** All requests to the site come from your own Chrome or Chromium session, either because you
  opened a page or from a pinned background tab the extension opens.
- **Your computer.** The service, the database and the UI run locally. Nothing listens on a network port except
  the UI, on 127.0.0.1, while you run it.

## Goals

- Keep the price history of every passenger-car ad on the site, and how long each ad has been listed.
- Show market statistics per model and flag ads listed below a fair price.
- Collect without getting in the site's way: slow, one request at a time, and stop when the site refuses.
- Keep seller data out: only car fields leave the browser.

## Constraints

- Chrome native messaging starts the host program for every message and takes its one reply, so the host
  cannot keep running after it answers. Long work (the fair-price model) runs in a separate, detached process,
  and only that process loads scikit-learn, so a message is answered without it.
- Chrome refuses native-messaging replies over 1 MB and sends at most 64 MiB (`MAX_REPLY_BYTES`,
  `MAX_REQUEST_BYTES` in `host.py`).
- The site stops paging deep result lists, so a full pass is split into price bands (`FULL_BANDS` in `crawl.py`);
  a band with more than `partition_cap` ads is halved.
- The host is registered on Linux only (`carwatch install` exits on other platforms), for Google Chrome and
  Chromium.
- The extension id is pinned by the public `key` in `extension/wxt.config.ts`; the host accepts only that id.

## Earlier version

The original 2023 requests + BeautifulSoup scraper was removed. It stopped working when the site moved to
Next.js behind a Cloudflare challenge. It is still in git history: `git show 2546d05:main.py`.

## Open

Known gaps and planned work, in priority order, are in the [roadmap](../roadmap.md). The UI is in Serbian only.
