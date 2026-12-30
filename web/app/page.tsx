"use client";
// The first page: upload a drawing, or open one you've already uploaded.
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { deleteDrawing, listDrawings, pictureUrl, uploadDrawing, type Drawing } from "@/lib/api";

const STATUS = {
  waiting: "Waiting to be read",
  reading: "Reading",
  done: "Ready to check",
  failed: "Couldn't be read",
};

export default function Home() {
  const router = useRouter();
  const input = useRef<HTMLInputElement>(null);
  const [drawings, setDrawings] = useState<Drawing[] | null>(null);
  const [sending, setSending] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    listDrawings().then(setDrawings).catch((problem) => setError(problem.message));
  }, []);

  async function send(file?: File) {
    if (!file || sending) return;
    setSending(true);
    setError("");
    try {
      const drawing = await uploadDrawing(file);
      router.push(`/drawings/${drawing.id}`);
    } catch (problem) {
      setError((problem as Error).message);
      setSending(false);
    }
  }

  async function remove(drawing: Drawing) {
    if (!confirm(`Delete ${drawing.name} and all of its tags? This can't be undone.`)) return;
    try {
      await deleteDrawing(drawing.id);
      setDrawings((all) => all && all.filter((other) => other.id !== drawing.id));
    } catch (problem) {
      setError((problem as Error).message);
    }
  }

  return (
    <main className="home">
      <h1>Check the tags on a P&amp;ID</h1>
      <p className="intro">
        Upload a drawing. Every tag it finds is highlighted, and the ones it isn&apos;t sure about are marked in
        red for you to check.
      </p>

      <button
        className={dragging ? "drop over" : "drop"}
        disabled={sending}
        onClick={() => input.current?.click()}
        onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => { event.preventDefault(); setDragging(false); send(event.dataTransfer.files[0]); }}
      >
        <strong>{sending ? "Uploading the drawing" : "Choose a drawing"}</strong>
        <span>or drop a PNG or JPG here, up to 50 MB</span>
      </button>
      <input
        ref={input} type="file" accept="image/png,image/jpeg" hidden
        onChange={(event) => { send(event.target.files?.[0]); event.target.value = ""; }}
      />
      {error && <p className="error" role="alert">{error}</p>}

      {drawings && drawings.length > 0 && (
        <section>
          <h2>Your drawings</h2>
          <ul className="drawings">
            {drawings.map((drawing) => (
              <li key={drawing.id}>
                <Link href={`/drawings/${drawing.id}`}>
                  <img src={pictureUrl(drawing.id)} alt="" loading="lazy" />
                  <span className="name">{drawing.name}</span>
                  <span className={drawing.status === "failed" ? "state bad" : "state"}>
                    {STATUS[drawing.status]}{drawing.status === "reading" && `, ${drawing.progress}%`}
                  </span>
                </Link>
                <button className="quiet" onClick={() => remove(drawing)} aria-label={`Delete ${drawing.name}`}>
                  Delete
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  );
}
