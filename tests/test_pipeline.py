from pathlib import Path

import pytest

from manual_to_slides.pipeline import LessonPipeline
from manual_to_slides.samples import write_sample_manual


@pytest.fixture
def sample_manual(tmp_path: Path) -> Path:
    path = tmp_path / "sample_manual.docx"
    write_sample_manual(path)
    return path


def test_pipeline_builds_lesson_1_deck(sample_manual: Path, tmp_path: Path):
    result = LessonPipeline(
        tmp_path / "output",
        fetch_images=True,
        generate_audio=False,
    ).run(sample_manual, lesson_number=1)

    assert result.pptx_path.exists()
    assert result.slide_count >= 3
    assert result.lesson.number == 1
    assert any(result.images_dir.glob("*.jpg"))
