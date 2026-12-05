export const dynamic = "force-dynamic";
export async function POST(request: Request) {
  if (request.headers.get("x-pa-ui-request") !== "chart-annotations" || !["same-origin", "same-site"].includes(request.headers.get("sec-fetch-site") ?? "")) return Response.json({ detail: "Invalid workspace request" }, { status: 403 });
  try {
    if (Number(request.headers.get("content-length") ?? 0) > 2_000_000) return Response.json({ detail: "Import exceeds 2 MB" }, { status: 413 });
    const reader = request.body?.getReader();
    let body = "";
    if (reader) {
      const decoder = new TextDecoder(); let size = 0;
      try { for (;;) { const {value, done} = await reader.read(); if (done) break; size += value.byteLength; if (size > 2_000_000) { await reader.cancel(); return Response.json({detail:"Import exceeds 2 MB"},{status:413}); } body += decoder.decode(value,{stream:true}); } body += decoder.decode(); } finally { reader.releaseLock(); }
    }
    const base = new URL(process.env.PA_API_BASE_URL ?? "http://127.0.0.1:8000");
    if (!["http:", "https:"].includes(base.protocol) || base.username || base.password || base.pathname !== "/" || base.search || base.hash) throw new Error("Invalid upstream");
    const result = await fetch(new URL("/api/v1/market-observations/annotations",base), {method:"POST",body,headers:{"Content-Type":"application/json"},cache:"no-store",redirect:"error",signal:AbortSignal.timeout(15000)});
    if (!result.ok) {
      const value = await result.json().catch(() => null);
      return Response.json({detail: typeof value?.detail === "string" && result.status === 422 ? value.detail : "Chart annotations unavailable"},{status:result.status === 422 ? 422 : 503});
    }
    return Response.json(await result.json(),{headers:{"Cache-Control":"no-store"}});
  } catch { return Response.json({detail:"Chart annotations unavailable; no recorded projection was substituted"},{status:503}); }
}
