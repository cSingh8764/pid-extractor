import ast
from pathlib import Path
import numpy as np
import onnxruntime
from PIL import Image

from src.ocr.merge import share_covered

MODEL = Path(__file__).parents[2] / "models" / "symbols.onnx"
WIDTH = 3584  # drawings are resized to this width, the size the model was trained on
TILE = 1024
OVERLAP = 128  # wider than the biggest symbol, so each one is whole in some tile
SURE = 0.5  # ignore anything the model is less sure about than this

model = onnxruntime.InferenceSession(MODEL, providers=["CPUExecutionProvider"])
NAMES = ast.literal_eval(model.get_modelmeta().custom_metadata_map["names"])


def get_starts(length):
  # Where each tile begins along one side
  if length <= TILE:
    return [0]
  return list(range(0, length - TILE, TILE - OVERLAP)) + [length - TILE]


def look_at_tile(tile):
  # Returns every symbol on one tile as (name, how sure, box)
  pixels = np.asarray(tile, dtype=np.float32) / 255
  pixels = np.stack([pixels] * 3)[None]  # the model expects a colour picture
  # Each row is one guess: middle x, middle y, width, height, then a score for every type
  guesses = model.run(None, {"images": pixels})[0][0].T
  symbols = []
  for guess in guesses[guesses[:, 4:].max(axis=1) >= SURE]:
    x, y, width, height = guess[:4].tolist()
    kind = int(guess[4:].argmax())
    symbols.append((NAMES[kind], float(guess[4 + kind]),
                    (x - width / 2, y - height / 2, x + width / 2, y + height / 2)))
  return symbols


def find_symbols(image):
  # Returns every symbol on the drawing as (name, how sure, box)
  scale = WIDTH / image.width
  small = image.convert("L").resize((WIDTH, round(image.height * scale)), Image.Resampling.LANCZOS)
  symbols = []
  for y in get_starts(small.height):
    for x in get_starts(small.width):
      # The white page fills the gap when the drawing is smaller than a tile
      tile = Image.new("L", (TILE, TILE), "white")
      tile.paste(small.crop((x, y, min(x + TILE, small.width), min(y + TILE, small.height))))
      for name, sure, (left, top, right, bottom) in look_at_tile(tile):
        symbols.append((name, sure, (left + x, top + y, right + x, bottom + y)))

  # The model gives several boxes per symbol, so keep only the surest one
  kept = []
  for name, sure, box in sorted(symbols, key=lambda symbol: symbol[1], reverse=True):
    if not any(share_covered(box, other) > 0.5 or share_covered(other, box) > 0.5 for _, _, other in kept):
      kept.append((name, sure, box))
  return [(name, sure, tuple(side / scale for side in box)) for name, sure, box in kept]
