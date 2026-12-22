# DEPRECATED: the non-denim "mascot"

Deprecated on 2026-12-22 by the owner. **No further updates.** Use `mascot_blue` (navy denim jacket and white trousers) instead; its current file is `mascot_blue-openrive.v14.riv`.

This covers the original character only:

- `mascot-openrive.riv` and `mascot-openrive.v1.riv` to `.v9.riv`
- `layers/`, `layers-denim/body.png`, `layers-gesture/mascot/`, `layers-rig/mascot/`
- the `mascot` entries in `scripts/*.config.json`

The files are kept for history. `scripts/make_rig.py` is shared with `mascot_blue`, so do not rebuild `mascot`: a rebuild would no longer match its shipped files.

The artboard inside every `.riv` is still named `mascot` (including in `mascot_blue`). That is the runtime interface and was not renamed.
