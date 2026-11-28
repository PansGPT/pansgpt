"""Build the synthetic staging ingestion handout from the checked-in Quiz cases."""

import hashlib
import json
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "apps/api/tests/fixtures/stabilization-quiz.json"
OUTPUT = ROOT / ".tmp/staging-acceptance-fixtures/pharmacy-handout.pdf"


def build_handout() -> bytes:
    evidence = json.loads(SOURCE.read_text(encoding="utf-8"))
    with pymupdf.open() as graphic, pymupdf.open() as handout:
        panel = graphic.new_page(width=560, height=280)
        panel.draw_rect(panel.rect, fill=(0.94, 0.97, 1))
        panel.insert_text((48, 63), "Synthetic interaction model", fontsize=25)
        panel.insert_text((48, 123), "Compound X inhibits the enzyme", fontsize=22)
        panel.insert_text((48, 166), "The enzyme clears substrate Y", fontsize=22)
        panel.insert_text(
            (48, 209), "With other factors held constant, Y exposure increases", fontsize=16
        )
        image = panel.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False).tobytes("png")
        handout.set_metadata(
            {"title": evidence["document"], "subject": "Synthetic staging acceptance"}
        )
        for source in evidence["sources"]:
            page = handout.new_page()
            page.insert_text(
                (50, 70), f"Synthetic pharmacy handout | Page {source['page']}", fontsize=20
            )
            if (
                page.insert_textbox(pymupdf.Rect(50, 110, 540, 260), source["text"], fontsize=14)
                < 0
            ):
                raise ValueError(f"Evidence overflows page {source['page']}")
            if source["page"] == 5:
                page.insert_image(pymupdf.Rect(55, 270, 535, 510), stream=image)
        return handout.tobytes(garbage=4, deflate=True, no_new_id=True)


def main() -> None:
    data = build_handout()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(data)
    print(f"{OUTPUT.relative_to(ROOT)}  SHA-256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
