"use client";
// The review page: the drawing on the left, its tags on the right.
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import TagPanel, { Editor } from "@/components/TagPanel";
import Viewer from "@/components/Viewer";
import { addTag, changeTag, deleteTag, exportUrl, getDrawing, listTags, type Box, type Drawing, type Tag } from "@/lib/api";

export default function Review() {
  const { id } = useParams<{ id: string }>();
  const [drawing, setDrawing] = useState<Drawing | null>(null);
  const [tags, setTags] = useState<Tag[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [focus, setFocus] = useState<{ tag: Box } | null>(null);
  const [adding, setAdding] = useState(false);
  const [newBox, setNewBox] = useState<Box | null>(null);
  const [deleted, setDeleted] = useState<Tag | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // Ask how the reading is going once a second until it's finished
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let stopped = false;
    async function check() {
      try {
        const latest = await getDrawing(id);
        const found = latest.status === "done" ? await listTags(id) : [];
        if (stopped) return;
        setDrawing(latest);
        setTags(found);
        setError("");
        if (latest.status === "waiting" || latest.status === "reading") timer = setTimeout(check, 1000);
      } catch (problem) {
        if (stopped) return;
        setError((problem as Error).message);
        timer = setTimeout(check, 4000);
      }
    }
    check();
    return () => { stopped = true; clearTimeout(timer); };
  }, [id]);

  // The undo message goes away by itself
  useEffect(() => {
    if (!deleted) return;
    const timer = setTimeout(() => setDeleted(null), 8000);
    return () => clearTimeout(timer);
  }, [deleted]);

  // Runs a change, shows any error, and stops double clicks from sending it twice
  async function run(change: () => Promise<void>) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      await change();
    } catch (problem) {
      setError((problem as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const stopAdding = () => { setAdding(false); setNewBox(null); };

  function pick(tag: Tag | null) {
    stopAdding();
    setSelected(tag?.id ?? null);
    if (tag) setFocus({ tag });
  }

  const save = (tag: Tag, text: string) => run(async () => {
    const changed = await changeTag(tag.id, text);
    setTags((all) => all.map((other) => (other.id === tag.id ? changed : other)));
    // After checking one, move straight to the next that needs it
    const next = tag.status === "review" ? tags.find((other) => other.status === "review" && other.id !== tag.id) : null;
    pick(next ?? null);
  });

  const remove = (tag: Tag) => run(async () => {
    await deleteTag(tag.id);
    setTags((all) => all.filter((other) => other.id !== tag.id));
    setSelected(null);
    setDeleted(tag);
  });

  const add = (text: string, box: Box) => run(async () => {
    const tag = await addTag(id, text, box);
    setTags((all) => [...all, tag]);
    stopAdding();
    setDeleted(null);
  });

  if (!drawing) {
    return <main className="home">{error ? <p className="error" role="alert">{error}</p> : <p>Opening the drawing</p>}</main>;
  }

  const reading = drawing.status === "waiting" || drawing.status === "reading";
  const toReview = tags.filter((tag) => tag.status === "review").length;
  return (
    <div className="workspace">
      <header>
        <Link href="/">All drawings</Link>
        <h1>{drawing.name}</h1>
        {drawing.status === "done" && (
          <>
            <button onClick={() => { setSelected(null); setNewBox(null); setAdding(!adding); }}>
              {adding ? "Stop adding" : "Add a tag"}
            </button>
            <a className="button" href={exportUrl(id)}>Export for Excel</a>
          </>
        )}
      </header>

      <Viewer
        drawing={drawing} tags={tags} selected={selected} focus={focus} adding={adding && !newBox} newBox={newBox}
        onSelect={(tagId) => { if (!newBox) setSelected(tagId); }} onBox={setNewBox}
      />

      <aside>
        {error && <p className="error" role="alert">{error}</p>}
        {reading && (
          <div className="message">
            <h2>{drawing.status === "waiting" ? "Waiting for another drawing to finish" : `Reading the drawing, ${drawing.progress}%`}</h2>
            <progress max={100} value={drawing.progress} aria-label="Reading progress" />
            <p>Large drawings can take a couple of minutes. You can leave this page and come back.</p>
          </div>
        )}
        {drawing.status === "failed" && (
          <div className="message">
            <h2>This drawing couldn&apos;t be read</h2>
            <p>{drawing.error}</p>
          </div>
        )}
        {drawing.status === "done" && adding && (
          <div className="message">
            {newBox ? (
              <Editor drawing={drawing} box={newBox} busy={busy} onSave={(text) => add(text, newBox)} onCancel={stopAdding} />
            ) : (
              <>
                <h2>Mark the new tag</h2>
                <p>Drag a box around the tag on the drawing. Scroll first if you need to zoom in.</p>
              </>
            )}
          </div>
        )}
        {drawing.status === "done" && !adding && (
          <>
            <p className="count">
              <strong>{tags.length} tags</strong>
              {toReview > 0 ? `, ${toReview} to check` : tags.length > 0 && ", none flagged"}
            </p>
            <TagPanel drawing={drawing} tags={tags} selected={selected} busy={busy} onPick={pick} onSave={save} onDelete={remove} />
          </>
        )}
        {deleted && (
          <p className="undo" role="status">
            Deleted {deleted.text}
            <button onClick={() => add(deleted.text, deleted)}>Undo</button>
          </p>
        )}
      </aside>
    </div>
  );
}
