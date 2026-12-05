export const dynamic = "force-dynamic";
export async function GET(request: Request) {
  const query = new URL(request.url).searchParams;
  if ([...query.keys()].some(key => !["action", "venue", "symbol", "timeframe"].includes(key)) || query.toString().length > 256)
    return Response.json({detail:"Invalid observation selection"},{status:400});
  try {
    const base = new URL(process.env.PA_API_BASE_URL ?? "http://127.0.0.1:8000");
    if (!["http:", "https:"].includes(base.protocol) || base.username || base.password || base.pathname !== "/" || base.search || base.hash) throw new Error("Invalid upstream");
    const url = new URL("/api/v1/market-observations",base); url.search = query.toString();
    const result = await fetch(url,{cache:"no-store",redirect:"error",signal:AbortSignal.timeout(60000)});
    if (!result.ok) return Response.json({detail:"Market source unavailable"},{status:result.status===422?422:503});
    return Response.json(await result.json(),{headers:{"Cache-Control":"no-store"}});
  } catch { return Response.json({detail:"Market source unavailable; no substitute data"},{status:503}); }
}
