"""Create a sample bilingual teacher manual for local testing."""

from pathlib import Path

from manual_to_slides.samples import write_sample_manual


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    output = root / "data" / "input" / "sample_manual.docx"
    write_sample_manual(output)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
