# Crosscutting

## Privacy

- **Only car fields.** The allow-list in `extension/lib/extract.ts` picks them. Seller names, seller and dealer ids,
  contact details and profile photos never leave the browser.
- **No contacts in descriptions.** Phone numbers and e-mail addresses are removed from ad descriptions.
- **Nothing outside the contract.** The host ignores any field that `models.py` does not define.
- **Raw captures expire.** When a run finishes, raw page data received more than `capture_retention_days` ago is
  emptied. The parsed ads and sightings stay.
- **The data stays on this machine.** The extension talks to the host over stdin and stdout, and Chrome starts
  the host only for the extension id named in its manifest.

## Security of the UI

- It listens on `CARWATCH_HOST` (127.0.0.1 by default) and refuses any Host header not in `allowed_hosts`, which
  blocks DNS-rebinding pages.
- Every POST (start, cancel, pause, resume, revalue) also checks that the `Origin` header is one of
  `allowed_hosts`, so another site cannot press the buttons.

## Errors

- The host answers `{"ok": false, "error": ..., "retry": true}` when the request was fine but Car Watch failed
  (a locked or unreadable database). The extension keeps such a capture in its outbox; a request the host
  rejects is dropped and shown as the last error in the popup.
- The host logs to stderr at warning level; Chrome forwards it to its own log.
