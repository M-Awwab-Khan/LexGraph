import { NextRequest, NextResponse } from "next/server";
export const dynamic = "force-dynamic";
type Context = { params: Promise<{ path: string[] }> };
async function proxy(request: NextRequest, context: Context) {
  const { path } = await context.params;
  if (
    path.length !== 1 ||
    !["health", "catalog", "article", "history", "answer"].includes(path[0])
  )
    return NextResponse.json({ message: "Not found" }, { status: 404 });
  if ((path[0] === "answer") !== (request.method === "POST"))
    return NextResponse.json(
      { message: "Method not allowed" },
      { status: 405 },
    );
  try {
    const body =
      request.method === "POST" ? await request.arrayBuffer() : undefined;
    if (body && body.byteLength > 16384)
      return NextResponse.json(
        { message: "Question is too long" },
        { status: 413 },
      );
    const response = await fetch(
      `${process.env.LEXGRAPH_API_URL || "http://127.0.0.1:8000"}/${path[0]}${request.nextUrl.search}`,
      {
        method: request.method,
        body,
        cache: "no-store",
        signal: AbortSignal.timeout(240000),
        headers: {
          "Content-Type":
            request.headers.get("Content-Type") || "application/json",
          ...(request.headers.get("Origin")
            ? { Origin: request.headers.get("Origin")! }
            : {}),
        },
      },
    );
    return NextResponse.json(await response.json(), {
      status: response.status,
      headers: { "Cache-Control": "no-store" },
    });
  } catch {
    return NextResponse.json(
      {
        message:
          "The local research API is unavailable. Start the Python service and try again.",
      },
      { status: 503 },
    );
  }
}
export const GET = proxy;
export const POST = proxy;
