from PIL import Image

from src.detector.detect import find_symbols
from src.ocr.merge import merge, share_covered
from src.ocr.read import read_words
from src.ocr.tiles import TILE, cut_tiles
from src.tags.circles import check_circles
from src.tags.join import join_tags
from src.tags.rules import check_tag

EDGE = 12  # a word this close to the side of a tile was probably cut
SMALL = 4000  # drawings narrower than this get doubled in size first


def read_tile(tile, x, y):
  # Reads one tile and gives positions measured on the whole image
  return [(text, (left + x, top + y, right + x, bottom + y))
          for text, (left, top, right, bottom) in read_words(tile)]


def is_cut(box, x, width):
  # True if the word touches the side of its tile, so part of it may be in the next one
  left, top, right, bottom = box
  return (x > 0 and left - x < EDGE) or (x + TILE < width and x + TILE - right < EDGE)


def read_in_tiles(image, on_tile):
  # Reads every tile, then reads again around any word that was cut in all of its tiles
  words, cut = [], []
  tiles = cut_tiles(image)
  for done, (tile, x, y) in enumerate(tiles, start=1):
    for word in read_tile(tile, x, y):
      long_and_cut = len(word[0]) >= 4 and is_cut(word[1], x, image.width)
      (cut if long_and_cut else words).append(word)
    on_tile(done / len(tiles))

  while cut:
    text, box = cut.pop()
    if any(share_covered(box, other) > 0.8 for _, other in words):
      continue  # a neighbouring tile has the whole word
    # Put the cut word in the middle of a new tile
    x = max(0, min(round((box[0] + box[2] - TILE) / 2), image.width - TILE))
    y = max(0, min(round((box[1] + box[3] - TILE) / 2), image.height - TILE))
    again = read_tile(image.crop((x, y, x + TILE, y + TILE)), x, y)
    whole = [word for word in again if not is_cut(word[1], x, image.width)]
    words += whole
    if not any(share_covered(box, other) > 0.8 for _, other in whole):
      words.append((text, box))  # still nothing better, so keep the piece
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


def read_tags(image, on_progress=lambda share: None):
  # The whole job: returns every tag as (text, box, status), where status is "ok" or "review"
  words = join_tags(read_drawing(image, lambda share: on_progress(share * 0.9)))
  tags = [(text, box, check_tag(text)) for text, box in words]
  # Find the circles, then check that each one has a tag and that it was read properly
  tags = check_circles(image, tags, find_symbols(image))
  on_progress(1)
  return [tag for tag in tags if tag[2] != "not a tag"]
