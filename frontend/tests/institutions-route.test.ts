import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import { POST } from "../app/api/institutions/route";
const headers={"Content-Type":"application/json","X-PA-UI-Request":"institutions","Sec-Fetch-Site":"same-origin"};
beforeEach(()=>vi.stubEnv("PA_API_BASE_URL","http://127.0.0.1:8000"));
afterEach(()=>{vi.unstubAllEnvs();vi.unstubAllGlobals();});
describe("institutional fixed-upstream gateway",()=>{
 it("rejects cross-origin mutations without fetching",async()=>{const fetch=vi.fn();vi.stubGlobal("fetch",fetch);const response=await POST(new Request("http://localhost/api/institutions",{method:"POST",body:"{}"}));expect(response.status).toBe(403);expect(fetch).not.toHaveBeenCalled();});
 it("rejects oversized uploads before dispatch",async()=>{const fetch=vi.fn();vi.stubGlobal("fetch",fetch);const response=await POST(new Request("http://localhost/api/institutions",{method:"POST",headers:{...headers,"Content-Length":"6000001"},body:"{}"}));expect(response.status).toBe(413);expect(fetch).not.toHaveBeenCalled();});
 it("preserves validation failures, never creates fake holdings",async()=>{const fetch=vi.fn().mockResolvedValue(Response.json({detail:"Information table is incomplete relative to cover"},{status:422}));vi.stubGlobal("fetch",fetch);const response=await POST(new Request("http://localhost/api/institutions",{method:"POST",headers,body:JSON.stringify({action:"import",cik:"123"})}));expect(response.status).toBe(422);expect(await response.json()).toEqual({detail:"Information table is incomplete relative to cover"});expect(fetch.mock.calls[0][0].toString()).toBe("http://127.0.0.1:8000/api/v1/institutions/workspace");});
});
