"use client";
// The list of tags beside the drawing, where each one can be fixed, confirmed or deleted.
import { useEffect, useRef, useState, type FormEvent } from "react";
import { pictureUrl, type Box, type Drawing, type Tag } from "@/lib/api";

// A close-up of one tag, turned upright if it's sideways, to compare with the text
function CloseUp({ drawing, box }: { drawing: Drawing; box: Box }) {
  const pad = 5;
  const width = box.right - box.left + pad * 2;
  const height = box.bottom - box.top + pad * 2;
  const tall = height > width * 1.3;
  const scale = Math.min(290 / (tall ? height : width), 84 / (tall ? width : height), 4);
  return (
    <div className="closeup" style={{ height: (tall ? width : height) * scale + 16 }}>
      <div
        role="img" aria-label="Close-up of this tag on the drawing"
        style={{
          flex: "none", width: width * scale, height: height * scale,
          backgroundImage: `url(${pictureUrl(drawing.id)})`,
          backgroundSize: `${drawing.width * scale}px ${drawing.height * scale}px`,
          backgroundPosition: `${-(box.left - pad) * scale}px ${-(box.top - pad) * scale}px`,
          transform: tall ? "rotate(90deg)" : undefined,
        }}
      />
    </div>
  );
}

type EditorProps = {
  drawing: Drawing;
  box: Box;
  tag?: Tag; // left out when adding a new tag
  busy: boolean;
  onSave: (text: string) => void;
  onDelete?: () => void;
  onCancel: () => void;
};

export function Editor({ drawing, box, tag, busy, onSave, onDelete, onCancel }: EditorProps) {
  const [text, setText] = useState(tag?.text ?? "");
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => { input.current?.focus({ preventScroll: true }); }, []);

  const cleaned = text.trim().toUpperCase();
  const unchanged = cleaned === tag?.text;
  const label = !tag ? "Add tag" : tag.status === "review" && unchanged ? "Looks right" : "Save";

  function submit(event: FormEvent) {
    event.preventDefault();
    if (cleaned && !(unchanged && tag?.status !== "review")) onSave(cleaned);
  }

  return (
    <form className="editor" onSubmit={submit} onKeyDown={(event) => event.key === "Escape" && onCancel()}>
      <CloseUp drawing={drawing} box={box} />
      <label>
        {tag ? "What the tag says" : "What does the tag say?"}
        <input
          ref={input} value={text} maxLength={100} spellCheck={false} autoComplete="off"
          onChange={(event) => setText(event.target.value)}
        />
      </label>
      <div className="actions">
        <button className="main" disabled={busy || !cleaned || (unchanged && tag?.status !== "review")}>{label}</button>
        <button type="button" onClick={onCancel}>Cancel</button>
        {onDelete && <button type="button" className="delete" disabled={busy} onClick={onDelete}>Delete</button>}
      </div>
    </form>
  );
}

type Props = {
  drawing: Drawing;
  tags: Tag[];
  selected: number | null;
  busy: boolean;
  onPick: (tag: Tag | null) => void;
  onSave: (tag: Tag, text: string) => void;
  onDelete: (tag: Tag) => void;
};

const NOTE = { ok: "", review: "Check this", fixed: "Checked by you" };

export default function TagPanel({ drawing, tags, selected, busy, onPick, onSave, onDelete }: Props) {
  const [search, setSearch] = useState("");
  const [onlyReview, setOnlyReview] = useState(false);
  const selectedRow = useRef<HTMLLIElement>(null);
  const toReview = tags.filter((tag) => tag.status === "review").length;

  // Tags to check come first. The selected one always stays in the list.
  const shown = tags
    .filter((tag) => tag.id === selected || ((!onlyReview || tag.status === "review") && tag.text.includes(search.trim().toUpperCase())))
    .sort((a, b) => Number(b.status === "review") - Number(a.status === "review") || a.text.localeCompare(b.text) || a.id - b.id);

  // The braces matter: newer browsers return a value here, and React would treat it as a cleanup function
  useEffect(() => { selectedRow.current?.scrollIntoView({ block: "nearest" }); }, [selected]);

  return (
    <>
      <div className="filters">
        <input
          type="search" placeholder="Find a tag" aria-label="Find a tag"
          value={search} onChange={(event) => setSearch(event.target.value)}
        />
        <label>
          <input type="checkbox" checked={onlyReview} onChange={(event) => setOnlyReview(event.target.checked)} />
          Only tags to check ({toReview})
        </label>
      </div>
      {shown.length === 0 ? (
        <p className="empty">
          {tags.length === 0 ? "No tags were found. Use Add a tag to mark one yourself."
            : onlyReview && !search ? "Nothing left to check."
            : "No tags match that search."}
        </p>
      ) : (
        <ul className="tags">
          {shown.map((tag) => (
            <li key={tag.id} ref={tag.id === selected ? selectedRow : undefined} className={tag.id === selected ? "open" : ""}>
              <button className="row" aria-expanded={tag.id === selected} onClick={() => onPick(tag.id === selected ? null : tag)}>
                <span className={`swatch ${tag.status}`} />
                <span className="text">{tag.text}</span>
                <span className={`note ${tag.status}`}>{NOTE[tag.status]}</span>
              </button>
              {tag.id === selected && (
                <Editor
                  drawing={drawing} box={tag} tag={tag} busy={busy}
                  onSave={(text) => onSave(tag, text)} onDelete={() => onDelete(tag)} onCancel={() => onPick(null)}
                />
              )}
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
