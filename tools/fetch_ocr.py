"""Install selected OCR language packs in the local checkout."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import languages
import ocr_languages as ocr


def main():
    languages.select("en")
    parser = argparse.ArgumentParser(description="Download and verify GlyphSkiff OCR models")
    parser.add_argument("languages", nargs="+", choices=[*ocr.LANGUAGES, "all"])
    codes = parser.parse_args().languages
    done = set()
    for code in ocr.LANGUAGES if "all" in codes else codes:
        spec = ocr.pack(code)
        if not spec or spec["file"] in done:
            continue
        ocr.download(code)
        done.add(spec["file"])
        print("Verified", spec["file"])


if __name__ == "__main__":
    main()
