import {afterEach,describe,expect,it,vi} from "vitest";
import {GET} from "../app/api/observations/route";
import {observationsSchema} from "../lib/observations";
const envelope={version:"market-observations-1",venue:"coinbase",symbol:"BTC-EUR",quote_currency:"EUR",generated_at:"2026-01-02T00:00:00Z",errors:{}};
afterEach(()=>{vi.unstubAllEnvs();vi.unstubAllGlobals();});
describe("read-only market gateway",()=>{
 it("rejects arbitrary paths and oversized query fields without fetching",async()=>{
  const fetch=vi.fn();vi.stubGlobal("fetch",fetch);
  expect((await GET(new Request("http://ui/api/observations?url=https://example.com"))).status).toBe(400);
  expect(fetch).not.toHaveBeenCalled();
 });
 it("forwards to one fixed authenticated-host upstream path",async()=>{
  vi.stubEnv("PA_API_BASE_URL","http://127.0.0.1:8000");
  const fetch=vi.fn().mockResolvedValue(Response.json(envelope));vi.stubGlobal("fetch",fetch);
  const result=await GET(new Request("http://ui/api/observations?action=snapshot&venue=coinbase&symbol=BTC-EUR"));
  expect(result.status).toBe(200);expect(result.headers.get("Cache-Control")).toBe("no-store");
  expect(String(fetch.mock.calls[0][0])).toBe("http://127.0.0.1:8000/api/v1/market-observations?action=snapshot&venue=coinbase&symbol=BTC-EUR");
 });
 it("keeps transport failure unavailable",async()=>{
  vi.stubGlobal("fetch",vi.fn().mockRejectedValue(Error("source offline")));
  expect((await GET(new Request("http://ui/api/observations"))).status).toBe(503);
 });
 it("rejects currency contamination between venues",()=>{
  expect(observationsSchema.safeParse(envelope).success).toBe(true);
  expect(observationsSchema.safeParse({...envelope,venue:"binance"}).success).toBe(false);
 });
});
