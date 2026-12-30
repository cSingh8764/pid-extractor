from PIL import Image

from src.ocr.merge import merge
from src.ocr.read import read_words
from src.ocr.tiles import cut_tiles

SMALL = 4000  # drawings narrower than this get doubled in size first


def read_in_tiles(image, on_tile):
  # Reads every tile and gives positions measured on the whole image
  words = []
  tiles = cut_tiles(image)
  for done, (tile, x, y) in enumerate(tiles, start=1):
    for text, (left, top, right, bottom) in read_words(tile):
      words.append((text, (left + x, top + y, right + x, bottom + y)))
    on_tile(done / len(tiles))
  return words


def turn_back(box, height):
  # Converts a position on the turned drawing to one on the original
  left, top, right, bottom = box
  return top, height - right, bottom, height - left


def is_tall(box):
  left, top, right, bottom = box
  return bottom - top > right - left


def read_drawing(image, on_progress=lambda share: None):
  # Returns every word on the drawing, normal and sideways, as (text, box).
  # on_progress is called after each tile with how much is done, from 0 to 1.
  if image.width < SMALL:
    # Small text is easier to read when it's bigger, so read a doubled copy
    bigger = image.resize((image.width * 2, image.height * 2), Image.Resampling.LANCZOS)
    return [(text, tuple(side / 2 for side in box)) for text, box in read_drawing(bigger, on_progress)]

  normal = [(text, box) for text, box in read_in_tiles(image, lambda share: on_progress(share / 2))
            if not is_tall(box)]

  # Turn the drawing clockwise so the sideways text reads left to right
  turned = image.transpose(Image.Transpose.ROTATE_270)
  sideways = [(text, turn_back(box, image.height))
              for text, box in read_in_tiles(turned, lambda share: on_progress(0.5 + share / 2))]
  sideways = [(text, box) for text, box in sideways if is_tall(box)]

  return merge(normal) + merge(sideways)
