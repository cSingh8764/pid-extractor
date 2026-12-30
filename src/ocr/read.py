import numpy as np
from onnxtr.models import ocr_predictor

# Full precision, because 8-bit made the reading worse in our test
model = ocr_predictor(det_arch="fast_base", reco_arch="parseq")


def read_words(image):
  # Takes a picture and returns every word it can read as (text, box)
  pixels = np.array(image.convert("RGB"))
  height, width = pixels.shape[:2]
  page = model([pixels]).pages[0]

  words = []
  for block in page.blocks:
    for line in block.lines:
      for word in line.words:
        # OnnxTR gives positions from 0 to 1, so turn them into pixels
        (left, top), (right, bottom) = word.geometry
        box = (left * width, top * height, right * width, bottom * height)
        words.append((word.value, box))
  return words


def read_lines(pictures):
  # Reads small pictures that each hold one line of text, without searching for the text first
  if not pictures:
    return []
  return [text for text, sure in model.reco_predictor([np.array(p.convert("RGB")) for p in pictures])]
