/*
 * The browser's only door to Nova's backend. A route handler rather than a rewrite because it reads the
 * backend's address when it runs (one image works anywhere), streams replies as they are written, and
 * is where another site's page is turned away: Nova has no login, so whoever reaches the backend is you.
 */
import type { NextRequest } from "next/server";
import { mayPass, passedHeaders } from "@/lib/api/door";

export const dynamic = "force-dynamic";

async function forward(
  request: NextRequest,
  { params }: { params: Promise<{ path: string[] }> },
): Promise<Response> {
  if (!mayPass(request.method, request.headers, process.env.NOVA_ALLOWED_HOSTS))
    return Response.json(
      { detail: "this request came from another site" },
      { status: 403 },
    );

  const backend = process.env.NOVA_API_URL ?? "http://127.0.0.1:8000";
  const { path } = await params;
  const target = `${backend}/${path.map(encodeURIComponent).join("/")}${request.nextUrl.search}`;
  const hasBody = request.method !== "GET" && request.method !== "HEAD";
  try {
    const answer = await fetch(target, {
      method: request.method,
      headers: passedHeaders(request.headers),
      body: hasBody ? request.body : undefined,
      signal: request.signal,
      cache: "no-store",
      // Node needs this to send a body it is still receiving (a file import).
      ...(hasBody ? { duplex: "half" } : {}),
    } as RequestInit);
    const headers = new Headers(answer.headers);
    for (const name of ["content-encoding", "content-length", "transfer-encoding", "connection"])
      headers.delete(name);
    return new Response(answer.body, { status: answer.status, headers });
  } catch {
    if (request.signal.aborted) return new Response(null, { status: 499 });
    return Response.json({ detail: "Nova is not running" }, { status: 502 });
  }
}

export { forward as DELETE, forward as GET, forward as PATCH, forward as POST, forward as PUT };
