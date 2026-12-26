# pid-extractor

Reads the tags off a P&ID, lets you fix any mistakes, and answers questions about the drawing.

A P&ID (piping and instrumentation diagram) is an engineering drawing of the pipes, valves and instruments in a plant. Getting the tags out of one usually means someone typing them up by hand. This project automates that and measures how accurate it is.

**Status:** early. The answer key is checked for one drawing, and the scoring script is next. There are no accuracy results yet.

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

## Setup

Windows PowerShell:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
py eval\list_tags.py
```

The dataset isn't in this repo. Download Dataset-P&ID using the link in the [Digitize-PID paper](https://arxiv.org/abs/2109.03794), then put the labels in `data/raw/DigitizePID_Dataset/` and the images in `data/raw/image_2/`.

## Progress

Work is tracked as user stories in [Issues](https://github.com/cSingh8764/pid-extractor/issues).
