TILE = 1500  # each tile is 1500 x 1500 pixels
OVERLAP = 250  # neighbours share 250 pixels


def get_starts(length):
  # Where each tile begins along one side of the drawing
  if length <= TILE:
    return [0]
  step = TILE - OVERLAP  
  starts = list(range(0, length - TILE, step))
  starts.append(length - TILE)  # the last tile ends exactly at the edge
  return starts


def cut_tiles(image):
  # Returns every tile with its position: (tile, x, y)
  width, height = image.size
  tiles = []
  for y in get_starts(height):
    for x in get_starts(width):
      tile = image.crop((x, y, x + TILE, y + TILE))
      tiles.append((tile, x, y))
  return tiles


if __name__ == "__main__":
  from PIL import Image
  image = Image.open("data/raw/image_2/0.jpg")
  print("across:", get_starts(image.width))
  print("down:", get_starts(image.height))
  tiles = cut_tiles(image)
  print("tiles:", len(tiles), "size:", tiles[0][0].size)
  tiles[7][0].save("data/tile_7.png")