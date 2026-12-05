import {describe,it,expect,vi,afterEach} from "vitest";
import {chartSchema,annotationsSchema} from "../lib/charting";
import {POST} from "../app/api/chart-annotations/route";
afterEach(()=>{vi.unstubAllGlobals();vi.unstubAllEnvs();});
describe("chart evidence boundaries",()=>{
 it("rejects ready indicator values which are missing",()=>{
  const chart={version:"advanced-chart-1",market_id:"BTC-EUR",timeframe:"1h",source:"coinbase-public",input_hash:"a".repeat(64),generated_at:"2026-01-02T00:00:00Z",available_at:"2026-01-02T00:00:00Z",input_count:1,state:"NEUTRAL",reason:"INSUFFICIENT_SWINGS",pivots:[],breaks:[],patterns:[],trendlines:[],levels:[],indicators:[{kind:"SMA",parameters:{period:20},points:[{time:"2026-01-01T00:00:00Z",available_at:"2026-01-02T00:00:00Z",features:[{name:"sma",value:null,status:"READY",reason:null}]}]}]};
  expect(chartSchema.safeParse(chart).success).toBe(false);
  chart.indicators[0].points[0].features[0].status="WARMUP";expect(chartSchema.safeParse(chart).success).toBe(true);
 });
 it("keeps manual plans distinct from paper fills and real orders",()=>{
  expect(annotationsSchema.safeParse({levels:[{kind:"ENTRY",price:"100",origin:"MANUAL_PLAN_NOT_ORDER"}],trades:[],forecast:null}).success).toBe(true);
  expect(annotationsSchema.safeParse({levels:[{kind:"ENTRY",price:"100",origin:"REAL_FILL"}],trades:[],forecast:null}).success).toBe(false);
 });
 it("requires same-site custom header for annotation projection",async()=>{
  const fetch=vi.fn();vi.stubGlobal("fetch",fetch);
  expect((await POST(new Request("http://ui/api/chart-annotations",{method:"POST",body:"{}"}))).status).toBe(403);
  expect(fetch).not.toHaveBeenCalled();
 });
 it("forwards only to the pure projection endpoint",async()=>{
  const fetch=vi.fn().mockResolvedValue(Response.json({levels:[],trades:[],forecast:null}));vi.stubGlobal("fetch",fetch);vi.stubEnv("PA_API_BASE_URL","http://127.0.0.1:8000");
  const result=await POST(new Request("http://ui/api/chart-annotations",{method:"POST",headers:{"X-PA-UI-Request":"chart-annotations","Sec-Fetch-Site":"same-origin"},body:"{}"}));
  expect(result.status).toBe(200);expect(String(fetch.mock.calls[0][0])).toBe("http://127.0.0.1:8000/api/v1/market-observations/annotations");
 });
});
