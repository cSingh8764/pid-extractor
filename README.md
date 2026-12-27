# pid-extractor

Reads the tags off a P&ID, lets you fix any mistakes, and answers questions about the drawing.

A P&ID (piping and instrumentation diagram) is an engineering drawing of the pipes, valves and instruments in a plant. Getting the tags out of one usually means someone typing them up by hand. This project automates that and measures how accurate it is.

**Status:** early. The scoring script works, and the first reading has a score. Next is reading the drawing in tiles.

## Results so far

One synthetic drawing with 65 tags, run on a laptop without a GPU.

| Version | Recall | Precision | Time |
|---|---|---|---|
| Whole page OCR (baseline) | 0.215 | 0.636 | 28.6 s |

Recall is the share of real tags that were found. Precision is the share of reported tags that were right. A tag only counts if the text matches exactly.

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
| `src/ocr/read.py` | Reads the words in a picture |

## Setup

Windows PowerShell:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
py eval\baseline.py
```

The dataset isn't in this repo. Download Dataset-P&ID using the link in the [Digitize-PID paper](https://arxiv.org/abs/2109.03794), then put the labels in `data/raw/DigitizePID_Dataset/` and the images in `data/raw/image_2/`.

## Progress

Work is tracked as user stories in [Issues](https://github.com/cSingh8764/pid-extractor/issues).
