import re
import sys
import time
from PIL import Image

sys.path.append(".")  # lets Python find the src folder
from src.ocr.read import read_words
from list_tags import NOTES_START_X, PIPE, VALVE, get_tags
from score import score

image = Image.open("data/raw/image_2/0.jpg")

start = time.time()
words = read_words(image)
seconds = time.time() - start

# Keep only the words that look like a tag and aren't in the notes
found = [(text, box) for text, box in words
         if box[0] < NOTES_START_X and re.fullmatch(f"{VALVE}|{PIPE}", text)]

recall, precision, missed, wrong = score(found, get_tags(0))
print("words read:", len(words))
print("tags found:", len(found))
print(f"recall {recall:.3f}, precision {precision:.3f}, {seconds:.1f} seconds")
print("missed:", [text for text, box in missed])
print("wrong:", [text for text, box in wrong])
