# pid-extractor

Reads the tags off a P&ID, lets you fix any mistakes, and answers questions about the drawing.

A P&ID (piping and instrumentation diagram) is an engineering drawing of the pipes, valves and instruments in a plant. Getting the tags out of one usually means someone typing them up by hand. This project automates that and measures how accurate it is.

**Status:** you can upload a drawing, see its tags highlighted, and fix them. The symbol detector is being trained, and the chatbot isn't built yet.

## Results so far

### Real drawings

Three drawings from the OPEN100 reactor project that weren't used while building:

| Drawing | Tags found | Recall | Precision |
|---|---|---|---|
| 1 | 29 of 39 | 0.744 | 0.853 |
| 2 | 51 of 61 | 0.836 | 0.911 |
| 11 | 43 of 53 | 0.811 | 0.956 |
| Total | 123 of 153 | 0.804 | 0.911 |

The correct tags for these were drafted from the reader's own output, then corrected and checked by eye with help from an AI assistant. The pipe number pattern was written for OPEN100's format, so another company's drawings would need their own.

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
| 50 | 66 of 70 | 0.943 | 0.930 |
| 300 | 142 of 146 | 0.973 | 0.993 |
| 490 | 81 of 82 | 0.988 | 0.988 |
| Total | 289 of 298 | 0.970 | 0.976 |

These drawings are synthetic and clean, which is why they score higher than the real ones. Another 50 are set aside for a final test and haven't been run.

## How it will work

1. **Upload** a drawing.
2. **Read** it: the drawing is cut into overlapping tiles and OCR reads the text in each one.
3. **Join** split tags, so `SDL` and `101` inside one circle become `SDL-101`.
4. **Check** with a symbol detector. A symbol with no tag gets flagged.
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
| `src/pipeline.py` | Reads a whole drawing, normal and sideways text |
| `src/ocr/read.py` | Reads the words in a picture |
| `src/ocr/tiles.py` | Cuts a drawing into overlapping tiles |
| `src/ocr/merge.py` | Removes words that were read twice |
| `src/tags/join.py` | Joins stacked words into one tag |
| `src/tags/rules.py` | Marks each word as a tag, needs review, or not a tag |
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
