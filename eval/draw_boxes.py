from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

# 1. Find the picture of drawing 0
images = [p for p in Path("data/raw").rglob("0.*")
          if p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
if not images:
  raise SystemExit("No image found for drawing 0")

# 2. Open the picture and the answer key
img = Image.open(images[0]).convert("RGB")
draw = ImageDraw.Draw(img)
words = np.load("data/raw/DigitizePID_Dataset/0/0_words.npy", allow_pickle=True)

# 3. Draw one box per word
for word_id, box, text, flag in words:
  x1, y1, x2, y2 = box
  top = min(y1, y2)
  bottom = max(y1, y2)
  color = "red" if flag == 90 else "blue"
  draw.rectangle([x1, top, x2, bottom], outline=color, width=4)

# 4. Save the result
img.save("data/word_boxes_0.png")
print("saved", len(words), "boxes")