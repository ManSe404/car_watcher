---
flows:
  - name: "Page capture"
    steps:
      - text: "The user opens a search or an ad page on the site"
        components: [user, site, extension]
        status: ok
      - text: "The extension picks the allowed car fields and sends the capture to the host"
        components: [extension, host]
        status: ok
      - text: "The host validates and stores the capture and answers with what it knows about the ad"
        components: [host, db]
        status: ok
  - name: "Collection"
    steps:
      - text: "The background worker asks the host for work on its alarm"
        components: [extension, host, db]
        status: ok
      - text: "The pinned worker tab fetches one page of the site's own data and sends the capture"
        components: [extension, site, host]
        status: risk
      - text: "The host marks the task done, plans more pages, and finishes the run when no task is open"
        components: [host, db]
        status: ok
      - text: "When a run ends the host starts the valuation, which replaces the fair prices"
        components: [host, revalue, db]
        status: risk
---

# Runtime

The two flows of the header, drawn by hand in [flow-page-capture.md](../diagrams/flow-page-capture.md) and
[flow-collection.md](../diagrams/flow-collection.md) and described in [overview.md](overview.md#runtime). The
two steps marked risk are the open roadmap items 1 and 3: a capture the host rejects is not reported, and the
valuation starts after any run.
