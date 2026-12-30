import csv
import io
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from PIL import Image
from pydantic import BaseModel, Field, field_validator

from src import db
from src.pipeline import read_drawing
from src.tags.join import join_tags
from src.tags.rules import check_tag

PICTURES = Path("data/app/pictures")
MAX_MB = 50
Image.MAX_IMAGE_PIXELS = 60_000_000  # Pillow refuses pictures more than twice this size

# One worker, so only one drawing is read at a time and memory doesn't run out
worker = ThreadPoolExecutor(max_workers=1)


@asynccontextmanager
async def lifespan(app):
  PICTURES.mkdir(parents=True, exist_ok=True)
  db.set_up()
  yield


app = FastAPI(title="pid-extractor", lifespan=lifespan)
# Lets the website, which runs on another port, talk to this server
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
                   allow_methods=["*"], allow_headers=["*"])


class TagText(BaseModel):
  text: str = Field(min_length=1, max_length=100)

  @field_validator("text")
  @classmethod
  def tidy(cls, text):
    text = text.strip().upper()
    if not text:
      raise ValueError("The tag can't be empty")
    return text


class NewTag(TagText):
  left: int = Field(ge=0)
  top: int = Field(ge=0)
  right: int
  bottom: int


def picture_path(drawing_id):
  return PICTURES / f"{drawing_id}.png"


def find_drawing(drawing_id):
  drawing = db.get_drawing(drawing_id)
  if not drawing:
    raise HTTPException(404, "There's no drawing with that id")
  return drawing


def find_tag(tag_id):
  tag = db.get_tag(tag_id)
  if not tag:
    raise HTTPException(404, "There's no tag with that id")
  return tag


def process(drawing_id):
  # Runs in the background: reads a drawing and saves its tags
  try:
    db.update_drawing(drawing_id, "reading", 0)
    last = 0

    def on_progress(share):
      nonlocal last
      percent = min(99, int(share * 100))  # 100 is only for when the tags are saved
      if percent > last:
        last = percent
        db.update_drawing(drawing_id, "reading", percent)

    with Image.open(picture_path(drawing_id)) as image:
      words = join_tags(read_drawing(image.convert("RGB"), on_progress))
    tags = [(text, box, check_tag(text)) for text, box in words]
    db.add_tags(drawing_id, [tag for tag in tags if tag[2] != "not a tag"])
    db.update_drawing(drawing_id, "done", 100)
  except Exception as error:
    print(f"Reading {drawing_id} failed: {error!r}")
    db.update_drawing(drawing_id, "failed", 0, "Something went wrong while reading this drawing.")


@app.post("/drawings", status_code=201)
def upload_drawing(file: UploadFile):
  data = file.file.read(MAX_MB * 1_000_000 + 1)
  if len(data) > MAX_MB * 1_000_000:
    raise HTTPException(413, f"That file is over {MAX_MB} MB")
  try:
    image = Image.open(io.BytesIO(data), formats=["PNG", "JPEG"])
    image.load()  # reads the whole picture, so a broken file fails here
  except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
    raise HTTPException(415, "That isn't a PNG or JPG picture this app can read")

  # The file is saved under our own id, never under the name it came with
  drawing_id = uuid.uuid4().hex
  image.convert("RGB").save(picture_path(drawing_id))
  db.add_drawing(drawing_id, Path(file.filename or "drawing").name, image.width, image.height)
  worker.submit(process, drawing_id)
  return db.get_drawing(drawing_id)


@app.get("/drawings")
def get_drawings():
  return db.list_drawings()


@app.get("/drawings/{drawing_id}")
def get_drawing(drawing_id: str):
  return find_drawing(drawing_id)


@app.delete("/drawings/{drawing_id}", status_code=204)
def delete_drawing(drawing_id: str):
  if find_drawing(drawing_id)["status"] in ("waiting", "reading"):
    raise HTTPException(409, "This drawing is still being read")
  db.delete_drawing(drawing_id)
  picture_path(drawing_id).unlink(missing_ok=True)


@app.get("/drawings/{drawing_id}/picture")
def get_picture(drawing_id: str):
  find_drawing(drawing_id)
  return FileResponse(picture_path(drawing_id))


@app.get("/drawings/{drawing_id}/tags")
def get_tags(drawing_id: str):
  find_drawing(drawing_id)
  return db.list_tags(drawing_id)


@app.post("/drawings/{drawing_id}/tags", status_code=201)
def add_tag(drawing_id: str, tag: NewTag):
  drawing = find_drawing(drawing_id)
  if not (tag.left < tag.right <= drawing["width"] and tag.top < tag.bottom <= drawing["height"]):
    raise HTTPException(422, "The box has to be inside the drawing")
  return db.add_tag(drawing_id, tag.text, (tag.left, tag.top, tag.right, tag.bottom), "fixed")


@app.patch("/tags/{tag_id}")
def change_tag(tag_id: int, tag: TagText):
  find_tag(tag_id)
  return db.change_tag(tag_id, tag.text)


@app.delete("/tags/{tag_id}", status_code=204)
def delete_tag(tag_id: int):
  find_tag(tag_id)
  db.delete_tag(tag_id)


@app.get("/drawings/{drawing_id}/export")
def export_tags(drawing_id: str):
  # A CSV file, which opens in Excel
  find_drawing(drawing_id)
  output = io.StringIO()
  writer = csv.writer(output)
  writer.writerow(["tag", "status", "left", "top", "right", "bottom"])
  for tag in db.list_tags(drawing_id):
    writer.writerow([tag["text"], tag["status"], tag["left"], tag["top"], tag["right"], tag["bottom"]])
  return Response(output.getvalue().encode("utf-8-sig"), media_type="text/csv",
                  headers={"Content-Disposition": 'attachment; filename="tags.csv"'})
