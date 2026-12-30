import io
import time
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import main
from src import db, pipeline
from src.tags import circles


@pytest.fixture
def client(tmp_path, monkeypatch):
  # Uses a temporary database and a fake reader, so tests are quick and touch nothing real
  monkeypatch.setattr(db, "DATABASE", tmp_path / "test.db")
  monkeypatch.setattr(main, "PICTURES", tmp_path / "pictures")

  def fake_reader(image, on_progress):
    on_progress(0.5)
    return [("SDL", (100, 100, 180, 140)), ("101", (102, 142, 178, 182)),
            ("CD-267O1", (300, 100, 450, 140)), ("NOTES", (600, 100, 700, 140))]

  monkeypatch.setattr(pipeline, "read_drawing", fake_reader)
  monkeypatch.setattr(pipeline, "find_symbols", lambda image: [])
  with TestClient(main.app) as test_client:
    yield test_client


def upload(client, name="plant.png"):
  data = io.BytesIO()
  Image.new("RGB", (800, 400), "white").save(data, "PNG")
  return client.post("/drawings", files={"file": (name, data.getvalue())})


def finished(client):
  drawing_id = upload(client).json()["id"]
  for _ in range(100):
    drawing = client.get(f"/drawings/{drawing_id}").json()
    if drawing["status"] in ("done", "failed"):
      return drawing
    time.sleep(0.05)
  raise AssertionError("It never finished")


def test_reads_joins_and_flags(client):
  drawing = finished(client)
  assert (drawing["status"], drawing["progress"]) == ("done", 100)
  tags = client.get(f"/drawings/{drawing['id']}/tags").json()
  assert {tag["text"]: tag["status"] for tag in tags} == {"SDL-101": "ok", "CD-267O1": "review"}


def test_edit_add_delete_and_export(client):
  url = f"/drawings/{finished(client)['id']}"
  tags = {tag["text"]: tag["id"] for tag in client.get(f"{url}/tags").json()}
  changed = client.patch(f"/tags/{tags['CD-267O1']}", json={"text": " cd-26701 "}).json()
  assert (changed["text"], changed["status"]) == ("CD-26701", "fixed")
  box = {"left": 10, "top": 10, "right": 60, "bottom": 30}
  assert client.post(f"{url}/tags", json={"text": "PT-7", **box}).status_code == 201
  assert client.delete(f"/tags/{tags['SDL-101']}").status_code == 204
  assert [tag["text"] for tag in client.get(f"{url}/tags").json()] == ["CD-26701", "PT-7"]
  assert "CD-26701,fixed" in client.get(f"{url}/export").text


def test_refuses_bad_input(client):
  assert client.post("/drawings", files={"file": ("a.png", b"not a picture")}).status_code == 415
  url = f"/drawings/{finished(client)['id']}"
  assert client.post(f"{url}/tags", json={"text": "PT-7", "left": 10, "top": 10, "right": 9999, "bottom": 30}).status_code == 422
  assert client.patch("/tags/1", json={"text": "   "}).status_code == 422
  assert client.get("/drawings/nope").status_code == 404


def test_file_name_cannot_choose_where_it_is_saved(client):
  drawing = upload(client, "../../evil.png").json()
  assert drawing["name"] == "evil.png"
  assert [p.stem for p in main.PICTURES.iterdir()] == [drawing["id"]]


def test_failed_reading_is_reported(client, monkeypatch):
  monkeypatch.setattr(pipeline, "read_drawing", lambda image, on_progress: 1 / 0)
  drawing = finished(client)
  assert drawing["status"] == "failed" and drawing["error"]


def test_deleting_a_drawing_removes_its_tags(client):
  drawing_id = finished(client)["id"]
  assert client.delete(f"/drawings/{drawing_id}").status_code == 204
  assert db.list_tags(drawing_id) == []


def check_one_circle(monkeypatch, first, wide, tight):
  # Pretends a circle was read as "first", then twice up close as (letters, number)
  monkeypatch.setattr(circles, "read_lines", lambda pictures: [*wide, *tight])
  box = (100, 100, 200, 200)
  tags = [(first, (110, 110, 190, 190), "ok")] if first else []
  tags = circles.check_circles(Image.new("RGB", (300, 300), "white"), tags, [("circle", 0.9, box)])
  return [(text, status) for text, box, status in tags]


def test_circles_go_by_majority(monkeypatch):
  def check(first, wide, tight):
    return check_one_circle(monkeypatch, first, wide, tight)

  assert check("PT-101", ("PT", "101/"), ("PT", "101")) == [("PT-101", "ok")]
  assert check("PT-4086", ("PT", "14086"), ("PT", "14086")) == [("PT-14086", "ok")]
  assert check("MS-4019", ("MS", "14019"), ("MS", "14010")) == [("MS-14019", "review")]
  assert check(None, ("TE", "11051A"), ("TE", "11051A")) == [("TE-11051A", "ok")]
  assert check("UT-165108A", ("UT", "165108A"), ("UT", "65108A")) == [("LIT-165108A", "review")]
  assert check(None, ("LCV", "XXX"), ("LCV", "XXX")) == []


def test_a_word_cut_by_two_tiles_is_read_again(monkeypatch):
  # A long label from x=1200 to 1600 fits in neither tile, as the first ends at 1500 and the next starts at 1250
  def fake_words(tile):
    x = tile.getpixel((0, 0))[0] * 10  # the picture below stores its own position in its colour
    left, right = max(1200 - x, 0), min(1600 - x, 1500)
    whole = left == 1200 - x and right == 1600 - x
    return [("SIZE-MSS-140076-SPEC-HC-X" if whole else "SIZE-MSS-140", (left, 100, right, 130))]

  image = Image.new("RGB", (2500, 1500))
  for x in range(2500):
    image.paste((x // 10, 0, 0), (x, 0, x + 1, 1500))
  monkeypatch.setattr(pipeline, "read_words", fake_words)
  words = pipeline.merge(pipeline.read_in_tiles(image, lambda share: None))
  assert [text for text, box in words] == ["SIZE-MSS-140076-SPEC-HC-X"]
