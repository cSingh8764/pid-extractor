// Every request to the Python backend goes through this file.
const SERVER = process.env.NEXT_PUBLIC_API ?? "http://localhost:8000";

export type Box = { left: number; top: number; right: number; bottom: number };
export type Tag = Box & { id: number; text: string; status: "ok" | "review" | "fixed" };
export type Drawing = {
  id: string;
  name: string;
  width: number;
  height: number;
  status: "waiting" | "reading" | "done" | "failed";
  progress: number;
  error: string | null;
};

async function ask<T>(path: string, method = "GET", body?: object): Promise<T> {
  let reply: Response;
  try {
    reply = await fetch(SERVER + path, {
      method,
      body: body instanceof FormData ? body : body && JSON.stringify(body),
      headers: body && !(body instanceof FormData) ? { "Content-Type": "application/json" } : {},
    });
  } catch {
    throw new Error("Can't reach the server. Check that the backend is running, then try again.");
  }
  if (!reply.ok) {
    const problem = await reply.json().catch(() => null);
    throw new Error(typeof problem?.detail === "string" ? problem.detail : "The server couldn't do that.");
  }
  return reply.status === 204 ? (undefined as T) : reply.json();
}

export function uploadDrawing(file: File) {
  const form = new FormData();
  form.append("file", file);
  return ask<Drawing>("/drawings", "POST", form);
}

export const listDrawings = () => ask<Drawing[]>("/drawings");
export const getDrawing = (id: string) => ask<Drawing>(`/drawings/${id}`);
export const deleteDrawing = (id: string) => ask<void>(`/drawings/${id}`, "DELETE");
export const listTags = (id: string) => ask<Tag[]>(`/drawings/${id}/tags`);
export const addTag = (id: string, text: string, { left, top, right, bottom }: Box) =>
  ask<Tag>(`/drawings/${id}/tags`, "POST", { text, left, top, right, bottom });
export const changeTag = (tagId: number, text: string) => ask<Tag>(`/tags/${tagId}`, "PATCH", { text });
export const deleteTag = (tagId: number) => ask<void>(`/tags/${tagId}`, "DELETE");
export const pictureUrl = (id: string) => `${SERVER}/drawings/${id}/picture`;
export const exportUrl = (id: string) => `${SERVER}/drawings/${id}/export`;
