/** Who may use the door in app/api/[...path]/route.ts. Pure, so it can be tested. */

const HOME = ["localhost", "127.0.0.1", "[::1]"];

function hostname(host: string): string {
  return host.replace(/:\d+$/, "").toLowerCase();
}

/**
 * Our own pages, on a name this machine answers to. The host check stops a site that points its own
 * domain at 127.0.0.1; the origin check stops a page elsewhere from posting here.
 */
export function mayPass(method: string, headers: Headers, extraHosts = ""): boolean {
  const host = headers.get("host") ?? "";
  const known = [...HOME, ...extraHosts.split(",").map((h) => h.trim().toLowerCase())];
  if (!known.includes(hostname(host))) return false;
  if (method === "GET" || method === "HEAD") return true;
  const origin = headers.get("origin");
  if (origin) {
    try {
      return new URL(origin).host === host;
    } catch {
      return false; // "null": a sandboxed frame or a local file
    }
  }
  return headers.get("sec-fetch-site") !== "cross-site";
}

const PASSED = ["content-type", "accept", "last-event-id"];

export function passedHeaders(headers: Headers): Headers {
  const out = new Headers();
  for (const name of PASSED) {
    const value = headers.get(name);
    if (value) out.set(name, value);
  }
  return out;
}
