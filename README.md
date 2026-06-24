# Teacher Manual to Slides

Convert a messy bilingual Word teacher manual into a clean PowerPoint lesson deck.

**MVP scope:** Lesson 1 only (additional lessons follow the same pipeline).

## Features

- Parse `.docx` manuals starting at `Lesson 1`
- Split content by time blocks (`0–5 minutes`, `⏰ 0–5分钟`, etc.)
- Put **student-facing English text** on slides
- Put **teacher instructions** in speaker notes
- **Download images** from Pexels (or generate keyword placeholders)
- Optional per-slide audio with edge-tts (`--audio`; off by default)

## Project layout

```
teacher-manual-to-slides/
├── data/
│   ├── input/          # place your .docx manual here
│   └── output/         # generated decks, images, audio
├── scripts/
│   └── create_sample_manual.py
├── src/manual_to_slides/
│   ├── cli.py
│   ├── pipeline.py
│   ├── parser/
│   └── generators/
└── tests/
```

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -e ".[dev]"

# Create a sample manual for testing
python scripts/create_sample_manual.py

# Convert Lesson 1 (images only — add your own audio in PowerPoint)
python -m manual_to_slides --input data/input/manual.docx --lesson 1
```

Optional environment variables (copy `.env.example` to `.env`):

| Variable | Purpose |
|---|---|
| `PEXELS_API_KEY` | Real image downloads from Pexels (recommended) |
| `TTS_VOICE` | edge-tts voice if using `--audio` |

Without a Pexels key, the tool generates colored placeholder images from slide keywords.

## Input format

The parser expects content like:

```
Lesson 1: Greetings and Introductions

0–5 minutes | Warm-up
Student: Hello! How are you?
学生: 你好！你好吗？
Teacher: Greet students warmly. Model pronunciation twice.
教师: 热情地向学生打招呼。示范两遍发音。
Keywords: greeting, hello, classroom

5–15 minutes | Vocabulary
...
```

Supported labels:

- **Student:** `Student`, `学生`, `学员`, …
- **Teacher:** `Teacher`, `教师`, `老师`, …
- **Keywords:** `Keywords`, `关键词`, …
- **Time blocks:** `0–5 minutes`, `5-15 min`, optional `| Section title`

Unlabeled lines inside a time block default to student-facing text.

## Output

For Lesson 1, files are written to:

```
data/output/lesson_1/
├── lesson_1.pptx
├── images/
└── audio/
```

## CLI options

```
python -m manual_to_slides --help

  --input, -i       Path to .docx manual (required)
  --output-dir, -o  Output directory (default: data/output)
  --lesson, -l      Lesson number (default: 1)
  --skip-images     Skip image generation
  --audio           Generate per-slide audio (off by default)
```

## Development

```bash
pytest
```

## Gamma API batch generation

If you designed a deck in Gamma (like `Hello-I-Am-Here.pptx`), you can batch-generate lessons with the **Gamma API**.

> **Important:** the API needs the Gamma **template file ID** (`gammaId`) from your Gamma workspace — not the downloaded `.pptx` path.

### Setup

1. Gamma Pro/Ultra/Team/Business plan
2. Create an API key: **Account Settings → API Keys**
3. Copy `.env.example` → `.env` and set:

```
GAMMA_API_KEY=skgamma-...
GAMMA_TEMPLATE_ID=your-gamma-file-id
```

`GAMMA_TEMPLATE_ID` must start with `g_`. Your design link is:

`https://gamma.app/docs/Hello-I-Am-Here-pyujba9do04c82c?mode=doc`

The slug `pyujba9do04c82c` cannot be used directly. To find the real ID:

```bash
gamma-batch --input data/input/manual.docx --template-url "https://gamma.app/docs/Hello-I-Am-Here-pyujba9do04c82c?mode=doc" --lessons 1
```

This prints setup instructions. Or in Gamma: open the doc → F12 → Network → reload → search responses for `g_`.

### Preview content (no API call)

```bash
gamma-batch --input data/input/manual.docx --dry-run --preview-lesson 1
```

### Generate Lesson 1 with your Gamma design

```bash
gamma-batch --input data/input/manual.docx --lessons 1 --mode template
```

### Batch multiple lessons

```bash
gamma-batch --input data/input/manual.docx --lessons 1,2,3 --mode template
gamma-batch --input data/input/manual.docx --lessons all --mode template
```

Exports are saved to `data/output/gamma/`.

### Without a template (generate mode)

```bash
gamma-batch --list-themes
gamma-batch --input data/input/manual.docx --lessons 1 --mode generate --theme-id YOUR_THEME_ID
```
