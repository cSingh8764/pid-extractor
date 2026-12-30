# pid-extractor

Reads the tags off a P&ID, lets you fix any mistakes, and answers questions about the drawing.

A P&ID (piping and instrumentation diagram) is an engineering drawing of the pipes, valves and instruments in a plant. Getting the tags out of one usually means someone typing them up by hand. This project automates that and measures how accurate it is.

**Status:** you can upload a drawing, see its tags highlighted, and fix them. A symbol detector checks every circle for a missing or misread tag. The chatbot isn't built yet.

## Results so far

### Real drawings

Three drawings from the OPEN100 reactor project. The rules were built on other drawings, but the mistakes on these three helped decide what to work on next, so a fresh set is needed for a final score.

| Drawing | Tags found | Recall | Precision |
|---|---|---|---|
| 1 | 29 of 39 | 0.744 | 0.879 |
| 2 | 53 of 61 | 0.869 | 0.914 |
| 11 | 47 of 53 | 0.887 | 0.959 |
| Total | 129 of 153 | 0.843 | 0.921 |

A missed tag is worst when nobody notices it, so the app also finds every circle, reads it twice more up close, and goes by majority. If no two readings agree, it flags the circle for review. On the same drawings:

| Version | Right without review | Missed with no warning |
|---|---|---|
| Text reading only | 123 of 153 | 13 |
| Two readings of each circle | 120 of 153 | 5 |
| Three readings, and cut-off labels read again | 129 of 153 | 5 |

"Cut-off labels" are ones longer than the overlap between tiles, so every tile had only part of them.

The correct tags for these were drafted from the reader's own output, then corrected and checked by eye with help from an AI assistant. The pipe number pattern was written for OPEN100's format, so another company's drawings would need their own.

### Symbol detector

YOLO11s, trained on 405 synthetic drawings and checked on 45 others: it finds 99.7% of symbols, and 99.8% of what it reports is right, across 30 symbol types. Those drawings share a style with the training ones, so expect less elsewhere. It did find every circle on three real drawings used while building (0, 3 and 10), checked by eye. A sheet takes about 5 seconds on a 2-core CPU, without a GPU. Scores for each type are in [train/results.md](train/results.md).

### Computer-made drawings

One synthetic drawing with 65 tags, run on a laptop without a GPU.

| Version | Recall | Precision | Time |
|---|---|---|---|
| Whole page OCR (baseline) | 0.215 | 0.636 | 28.6 s |
| Overlapping tiles | 0.400 | 0.867 | 40.1 s |
| Tiles + sideways text | 0.785 | 0.927 | 92.3 s |
| Tiles + sideways text + joined tags | 1.000 | 1.000 | 124.9 s |

Recall is the share of real tags that were found. Precision is the share of reported tags that were right. A tag only counts if the text matches exactly.

The joining rule was written using this drawing and two others, so a perfect score here is expected. The fairer test is three drawings that weren't used to write it:

| Drawing | Tags found | Recall | Precision |
|---|---|---|---|
| 50 | 67 of 70 | 0.957 | 0.944 |
| 300 | 143 of 146 | 0.979 | 1.000 |
| 490 | 81 of 82 | 0.988 | 0.988 |
| Total | 291 of 298 | 0.977 | 0.983 |

Six of these are missed with no warning. Reading the text only, it was seven.

These drawings are synthetic and clean, which is why they score higher than the real ones. Another 50 are set aside for a final test and haven't been run.

## How it will work

1. **Upload** a drawing.
2. **Read** it: the drawing is cut into overlapping tiles and OCR reads the text in each one.
3. **Join** split tags, so `SDL` and `101` inside one circle become `SDL-101`.
4. **Check** with a symbol detector. A circle with no tag, or one whose readings don't agree, gets flagged.
5. **Fix** anything wrong in a review screen beside the drawing.
6. **Ask** a chatbot. It looks answers up in the corrected tag table instead of guessing.

Everything except training the detector is meant to run without a GPU.

## Planned stack

| Part | Tool |
|---|---|
| Text reading | OnnxTR |
| Symbol detection | YOLO, trained on Kaggle |
| Storage | SQLite |
| Chatbot | Gemini, with tool calling |
| Backend | FastAPI |
| Frontend | Next.js |

## What's here now

| File | What it does |
|---|---|
| `eval/inspect_annotations.py` | Prints what each label file contains |
| `eval/draw_boxes.py` | Draws the label boxes on a drawing to check they line up |
| `eval/check_words.py` | Finds empty entries in the labels |
| `eval/list_tags.py` | Builds the list of correct tags for a drawing |
| `eval/score.py` | Works out recall and precision |
| `eval/test_score.py` | Checks the scoring on results where the answer is known |
| `eval/baseline.py` | Reads the whole page at once and scores it |
| `eval/tiled.py` | Reads the drawing in tiles and scores it |
| `eval/run.py` | Runs the full version on any drawing and scores it |
| `eval/run_real.py` | Scores the reader on the real drawings |
| `eval/make_test_set.py` | Picked the 50 drawings set aside for the final test |
| `eval/get_real_drawings.py` | Downloads the real drawings |
| `src/pipeline.py` | Runs every step, from a drawing to its list of tags |
| `src/ocr/read.py` | Reads the words in a picture |
| `src/ocr/tiles.py` | Cuts a drawing into overlapping tiles |
| `src/ocr/merge.py` | Removes words that were read twice |
| `src/tags/join.py` | Joins stacked words into one tag |
| `src/tags/rules.py` | Marks each word as a tag, needs review, or not a tag |
| `src/tags/circles.py` | Reads every circle twice more and flags missing or doubtful tags |
| `src/detector/detect.py` | Finds the symbols on a drawing |
| `models/symbols.onnx` | The trained symbol detector |
| `src/db.py` | Saves drawings and tags in SQLite |
| `app/main.py` | The backend: uploads, reading in the background, editing and export |
| `web/` | The website: upload page and review screen |
| `train/` | Prepares the data and trains the symbol detector |
| `tests/` | Checks the backend |

## Setup

Windows PowerShell:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

To use the app, start the backend:

```powershell
py -m uvicorn app.main:app
```

Then start the website in a second window (needs [Node.js](https://nodejs.org)):

```powershell
cd web
npm install
npm run dev
```

Open [localhost:3000](http://localhost:3000).

To run the tests: `pip install pytest httpx`, then `py -m pytest`. To score the reader on one drawing: `py eval\run.py 0`.

The dataset isn't in this repo. Download Dataset-P&ID using the link in the [Digitize-PID paper](https://arxiv.org/abs/2109.03794), then put the labels in `data/raw/DigitizePID_Dataset/` and the images in `data/raw/image_2/`.

The real drawings come from [PID2Graph](https://zenodo.org/records/14803338), which took them from the [OPEN100](https://www.open-100.com/) project by the Energy Impact Center. To download them:

```powershell
pip install remotezip
py eval\get_real_drawings.py
```

## Progress

Work is tracked as user stories in [Issues](https://github.com/cSingh8764/pid-extractor/issues).
