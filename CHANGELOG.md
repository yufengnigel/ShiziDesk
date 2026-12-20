# Changelog

## [2.2.0](https://github.com/yufengnigel/ShiziDesk/compare/v2.1.0...v2.2.0)

### Added

- Source installation on macOS for Apple Silicon and Intel, and Ubuntu Linux for x64 and ARM64.
- A local Finder app launcher and a Linux desktop entry, alongside the existing Windows launcher.
- Five-platform checks for native dependencies, Qt interface switching, OCR, PDF, QR decoding, the local API and launchers.

### Changed

- Use platform-specific fonts, workflow directories, process management and queue locks.
- Use an in-window capture shortcut on macOS and X11. On Wayland, paste or import a system screenshot.
- Separate [installation](docs/install.md), [language setup](docs/languages.md) and [contribution guidance](CONTRIBUTING.md) from the overview.

### Compatibility

Existing Windows source users keep the same settings and library directory. Install from a fresh virtual environment if you change Python version, CPU architecture or project location. GitHub delivers source archives. The desktop launchers depend on the local installation.

## [2.1.0](https://github.com/yufengnigel/ShiziDesk/compare/v2.0.1...v2.1.0)

- Added eight interface languages, 24 OCR language choices and an optional model downloader.
- Separated interface and recognition preferences. Added per-request language selection to the CLI and local API.

## [2.0.1](https://github.com/yufengnigel/ShiziDesk/tree/v2.0.1)

- First public Windows source release with local OCR, QR decoding, PDF import, table editing and Office exports.
