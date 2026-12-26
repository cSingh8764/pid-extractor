from collections import Counter
import numpy as np

# Open the answer key for drawing 0
words = np.load("data/raw/DigitizePID_Dataset/0/0_words.npy", allow_pickle=True)

# Count how many words have each flag value
print("flags:", Counter(row[3] for row in words))

# Print every word with a tiny box
count = 0
for word_id, box, text, flag in words:
  x1, y1, x2, y2 = box
  width = abs(x2 - x1)
  height = abs(y2 - y1)
  if width < 10 and height < 10:
    count += 1
    print(word_id, box, repr(text), flag)

print("tiny boxes:", count)
