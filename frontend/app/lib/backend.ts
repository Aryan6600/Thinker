export const FASTAPI_URL =
  process.env.NEXT_PUBLIC_FASTAPI_URL?.replace(/\/$/, "") ??
  "http://127.0.0.1:8000";

export function backendUrl(path: string) {
  return `${FASTAPI_URL}${path.startsWith("/") ? path : `/${path}`}`;
}
