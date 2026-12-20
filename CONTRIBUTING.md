# Contributing to GlyphSkiff

[Installation](docs/install.md) · [Open issues](https://github.com/yufengnigel/ShiziDesk/issues) · [License](LICENSE)

## Report a problem

Start with the [bug form](https://github.com/yufengnigel/ShiziDesk/issues/new?template=bug.yml). Include the release or commit, OS, CPU architecture, display server or scaling factor when relevant, interface language and OCR language. A short description of the smallest failing example helps us reproduce it.

Use synthetic documents. Remove personal data, tokens, active QR codes and private file paths. For OCR issues include the expected text and actual output.

## Make a change

1. Fork the repository, create a branch and [install the dependencies](docs/install.md) with CPython 3.12.
2. Keep the change focused. Add a test for behavior that changes.
3. Run the portable test suite from the project root. It uses Qt offscreen, generated samples and local HTTP requests.
4. Open a pull request with the reason for the change, the platforms tested and any remaining limitations. Include a screenshot for a visible change.

### macOS and Linux

```sh
.venv/bin/python -m pip check
.venv/bin/python -m unittest discover -s tests -v
```

### Windows

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe src\main.py --self-test
.\.venv\Scripts\python.exe tests\qr_check.py
```

The last two checks use generated Chinese documents. Install Microsoft YaHei for the Windows reference images. Test reports and screenshots go to the ignored `evidence/` directory.

### Optional checks

- Run `ruff check src tests tools` and `ruff format --check src tests tools` using the project's [Ruff configuration](ruff.toml).
- To test recognition models, install the six [optional packs](docs/languages.md#optional-language-packs) and run `tests/ocr_samples.py` with the virtual environment's Python. OCR results depend on fonts. Report the OS, fonts and observed differences.
- Check capture permissions, recording and keyboard shortcuts interactively on the affected desktop. CI runs offscreen.

## Web, extensions and Android

Follow [Build from source](docs/clients.md#build-from-source). Keep test images synthetic. Changes to the shared web reader should pass the browser test in both desktop and narrow layouts. Report the browser version, camera or picker behavior, and which extension triggers you verified. The [emulator test](android/smoke.py) is for a disposable Android virtual device only. Never commit a signing key, an APK, an extension archive or model files to the source branch.

## Translation changes

For the shared image reader, keep the language order in [strings.js](web/src/strings.js) and add the matching extension strings in [the locale folders](web/extension/_locales). For desktop, the source strings are Simplified Chinese. Keep display text separate from stored workflow identifiers. Add the same keys in every `src/locales/*.json` file and preserve placeholders like `{0}`. Preview long labels in the workbench, menus and preferences. Test switching languages with unsaved text and table edits.

## Review scope

Do not commit model weights, binaries, local credentials, clipboard history, work documents or private test images. Keep third-party licensing and model sources documented in [THIRD_PARTY.md](THIRD_PARTY.md).
