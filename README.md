<<<<<<< HEAD
# grub_bulk_price_updater
=======
# Grub Bulk Price Updater

A PySide6 desktop tool for bulk-updating Grubtech menu prices:

1. **Get a token** — drives a dedicated, isolated Chromium profile over the
   Chrome DevTools Protocol to read your Cognito id token, without touching
   your real browser session.
2. **Load your sheet** — export/edit a GrubCenter price sheet in Excel, then
   point this tool at the `.xlsx` file to preview every row.
3. **Push** — fetches the *current* live menu, diffs it against your sheet by
   ID (falling back to name matching if IDs have gone stale), and pushes back
   only the prices that actually changed, with a live audit log.

## Running

```bash
pip install -r requirements.txt
python main.py
```

## Project structure

```
main.py                          Application entry point

app/
  config.py                      API URLs, sheet layout, money precision

  assets/                        App icon, logo, documentation animation

  utils/
    text_utils.py                TextExtractor: safe string extraction from Grubtech's
                                  plain-string/localization-object name fields
    price_parser.py              PriceParser: forgiving parsing of price cells

  models/
    price_models.py              PriceRow, PriceChange, PushOptions, UpdateResult
    menu_models.py                MenuSummary, MenuDiagnostics

  services/                      Framework-agnostic, unit-testable, no Qt imports
    menu_api_service.py          MenuApiService: GET / PUT the menu JSON
    menu_flattener_service.py    MenuFlattenerService: nested JSON -> flat PriceRow list
    price_update_service.py      PriceUpdateService, MenuEntityIndexes, SheetPriceSyncService

    auth/
      browser_discovery_service.py  Finds installed Chromium-based browsers
      cdp_client.py                 Thin HTTP + WebSocket wrapper around CDP
      token_capture_service.py      Drives the automation browser, polls for the token
      token_validator.py            Decodes and validates a captured token

    excel/
      excel_export_service.py    ExcelExportService: writes a menu-shaped .xlsx
      excel_import_service.py    ExcelImportService, SheetColumnIndex: reads an edited sheet

  workers/                       QThread/QObject workers bridging services <-> UI
    token_fetch_worker.py
    load_sheet_worker.py
    push_updates_worker.py

  ui/
    main_window.py               Composes the four tabs
    theme.py                     Palette + QSS dark theme, button role variants
    asset_loader.py              Resolves asset paths in source and PyInstaller builds

    tabs/
      connect_tab.py             Step 1 + Step 2/3/4 side by side
      sheet_preview_tab.py       Full-width sheet preview table
      token_details_tab.py       Decoded token claims
      payload_tab.py             Fetch/preview/copy the raw live menu JSON
      documentation_tab.py       About / workflow / credits

    widgets/
      token_panel.py             Step 1: browser, profile, IDs, email, get/stop token
      token_preview_panel.py     Decoded token summary + raw claims
      excel_workflow_panel.py    Orchestrates load-sheet and push-updates threads
      update_options_panel.py    Load button, entity scope, validation mode, price scope controls
      price_scope_controls.py    Per-entity Global/Local scope + reconcile checkbox
      payload_panel.py           Fetch / preview / copy / save JSON payload
      push_log_panel.py          Push button, progress bar, live audit log
      sheet_preview_table.py     Chunked table population for large sheets
```

## Price validation & scope (Global vs Local)

Each of items / modifiers / sub-modifiers has its own **Price scope**, always
in effect (not gated behind a checkbox):

- **Global** -- an id or name match is resolved against every matching live
  entity anywhere in the menu, and they're all pushed the same price. Use
  this when you genuinely want one bulk price change everywhere that id/name
  appears.
- **Local** -- a sheet row only matches the live entity in the *same*
  category (for items), the *same* item (for modifiers), or the *same*
  item + modifier (for sub-modifiers). This is what lets "Americano Medium"
  carry a different price in two different categories, driven purely by how
  the sheet is laid out -- no separate ids required.

The **match strategy** controls how each row finds its live entity:

- **ID** -- match by the entity's id/recipeId only.
- **Name** -- match by the entity's name only.
- **Both** -- the live entity's id *and* name must both match the row
  (not either/or).

An extra **Hierarchy approach** checkbox validates every row against its full
root chain — leaf up to the category — instead of a flat id/name search:

- sub-modifier → modifier → modifier group → item → category
- modifier     → modifier group → item → category
- item         → category

It only works with **Local** scope, so enabling it switches all scopes to
Local and disables Global. Under the hierarchy approach the same id can carry
*different* prices in different parts of the menu (the same sub-modifier id
can be 66 in one category and 44 in another), and a live sub-modifier pointer
with no name is accepted as a match because its tree position already pins it
down. This is the recommended mode when the sheet reuses ids across
categories or when live sub-modifiers are nameless; plain Local + ID is the
fallback when you don't want the per-position behavior.

Matching follows the **price scope** below: **Global** resolves a match against
every matching entity anywhere in the menu; **Local** only against the entity
in the row's own category/item/modifier context.

**Reconcile** (per entity type) is a separate, optional step: if two or more
sheet rows land on the *same* target under the chosen scope but disagree on
price, it picks the majority price (ties -- first occurrence) instead of
silently pushing whichever row happened to be read last. It never crosses
scope boundaries -- a Local reconcile only reconciles rows that Local
matching would already treat as the same target.

A `[Nx matched under Global/Local scope]` note in the push log means N live
entities matched that key under that scope; under Global that's expected for
a bulk edit, under Local it's flagged as a warning since it usually means the
live menu itself has a genuine duplicate within that same category/item.

## Get Payload tab

Fetches the current live menu JSON (same GET the push step uses) using the
token / partner ID / menu ID from Step 1, pretty-prints it for preview, and
lets you copy it to the clipboard or save it to a `.json` file -- the same
thing `GetPayload.py` did standalone, now built into the app.

### Why "services", not literal microservices

Each concern (auth, menu API, Excel I/O, price diffing) is its own class with
a single responsibility, no Qt or `requests` leaking into the wrong layer,
and every service is usable and testable on its own — e.g. `PriceUpdateService`
can be called directly from a script or a test with no UI involved.

## Notes / assumptions worth checking

- **PUT** goes to the bare `https://internal-api.grubtech.io/gc-bff/menus`
  with the full menu JSON as the body — the menu id lives inside the payload,
  not the URL.
- **GET** goes to `https://internal-api.grubtech.io/gc-bff/menus/edit/{partnerId}/{menuId}`.
  `partnerId` is `menu.partnerId` in the response body, not the Cognito
  account id used for token validation — that's why there's a separate
  "Partner ID" field in Step 1, persisted via `QSettings`. It auto-fills the
  first time a push successfully fetches the live menu.
- `MoneyConfig.PRECISION = 2` (`200 == 2.00 AED`). If any menu uses a
  different currency precision, make this per-currency instead of a global
  constant.
- The importer expects the same column layout as the GrubCenter export
  (see `app/config.py::SheetConfig`), matched by header name rather than
  position, so extra/reordered columns are fine as long as the names match.
- Sub-modifier groups (`modifierGroupTemplates`) are supported end-to-end but
  worth testing against a menu that actually has nested modifiers.
- Push fetches the live menu right before diffing (not whatever was true
  when the sheet was exported) to avoid clobbering a change made by someone
  else in between, at the cost of one extra GET per push.
- The token is kept in memory only, never written to disk.

## Live logging

`PushUpdatesWorker` emits an `item_result` signal for every item/modifier it
compares, live, as it happens. Unchanged rows are intentionally not logged
(hundreds of "no change" lines would bury the actual updates), but everything
that did or couldn't change is.

## Token Details tab

Decodes whatever token was last captured and shows email, subject, issuer,
audience, issued-at / expires-at, a live valid/expired indicator, and the
full raw claims as JSON — pure inspection, useful for confirming a token is
valid before trying a push.

## Account ID vs Partner ID

These are two different identifiers and neither can be derived from the
other:

- **Account ID / email** is used only for token capture/validation — it's
  part of the Cognito localStorage key the browser automation looks for, and
  it's checked against the token's `email` claim.
- **Partner ID** is `menu.partnerId` from the menu JSON itself, and it's only
  used in the GET URL.
>>>>>>> 68592ab (first commit)
