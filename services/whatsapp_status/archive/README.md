Archived one-off debugging artifacts for the WhatsApp status service.

These files were useful while reverse-engineering the WhatsApp Web DOM, but
they are not part of the production service path or its clean architecture.
The active service surface is:

- `cli.py`
- `service.py`
- `config.py`
- `domain/`
- `ports/`
- `adapters/`
- `use_cases/`
- `tests/`

Keep new production behavior out of this archive folder.

Archived here:

- `debug_dom.py`
- `debug_page.py`
- `debug_status_screenshot.py`
- `debug_dom_output.txt`
- `debug_snapshot.txt`
- `DESIGN_LABELS_CDP.md`
