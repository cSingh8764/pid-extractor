import re
import sys
import time
from PIL import Image

sys.path.append(".")  # lets Python find the src folder
from src.ocr.merge import merge
from src.ocr.read import read_words
from src.ocr.tiles import cut_tiles
from list_tags import NOTES_START_X, PIPE, VALVE, get_tags
from score import score

image = Image.open("data/raw/image_2/0.jpg")
start = time.time()

words = []
for tile, x, y in cut_tiles(image):
  for text, (left, top, right, bottom) in read_words(tile):
    # Positions are measured from the tile's corner, so shift them to the drawing's
    words.append((text, (left + x, top + y, right + x, bottom + y)))
merged = merge(words)
seconds = time.time() - start

# Keep only the words that look like a tag and aren't in the notes
found = [(text, box) for text, box in merged
         if box[0] < NOTES_START_X and re.fullmatch(f"{VALVE}|{PIPE}", text)]

recall, precision, missed, wrong = score(found, get_tags(0))
print("words read:", len(words), "after merging:", len(merged))
print("tags found:", len(found))
print(f"recall {recall:.3f}, precision {precision:.3f}, {seconds:.1f} seconds")
print("missed:", [text for text, box in missed])
print("wrong:", [text for text, box in wrong])
