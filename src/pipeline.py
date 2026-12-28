from PIL import Image

from src.ocr.merge import merge
from src.ocr.read import read_words
from src.ocr.tiles import cut_tiles

SMALL = 4000  # drawings narrower than this get doubled in size first


def read_in_tiles(image):
  # Reads every tile and gives positions measured on the whole image
  words = []
  for tile, x, y in cut_tiles(image):
    for text, (left, top, right, bottom) in read_words(tile):
      words.append((text, (left + x, top + y, right + x, bottom + y)))
  return words


def turn_back(box, height):
  # Converts a position on the turned drawing to one on the original
  left, top, right, bottom = box
  return top, height - right, bottom, height - left


def is_tall(box):
  left, top, right, bottom = box
  return bottom - top > right - left


def read_drawing(image):
  # Returns every word on the drawing, normal and sideways, as (text, box)
  if image.width < SMALL:
    # Small text is easier to read when it's bigger, so read a doubled copy
    bigger = image.resize((image.width * 2, image.height * 2), Image.Resampling.LANCZOS)
    return [(text, tuple(side / 2 for side in box)) for text, box in read_drawing(bigger)]

  normal = [(text, box) for text, box in read_in_tiles(image) if not is_tall(box)]

  # Turn the drawing clockwise so the sideways text reads left to right
  turned = image.transpose(Image.Transpose.ROTATE_270)
  sideways = [(text, turn_back(box, image.height)) for text, box in read_in_tiles(turned)]
  sideways = [(text, box) for text, box in sideways if is_tall(box)]

  return merge(normal) + merge(sideways)
