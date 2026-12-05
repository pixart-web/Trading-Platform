import { test, expect } from "./authenticated";

// Synthetic UI protocol fixture only; no fixture enters user research storage.
test("follow import provenance reload and responsive institutional research", async ({page}) => {
  let followed=false, imported=false;
  const report={cik:"123",snapshot_id:"synthetic-ui-report",manager:"SYNTHETIC QUALIFICATION MANAGER",accession:"0000000123-26-000001",period_end:"2026-09-30",filed_date:"2026-11-15",received_at:"2026-12-04T10:00:00Z",origin:"MANUAL_SEC_IMPORT",source_url:"https://www.sec.gov/Archives/edgar/data/123/000000012326000001/",reported_value_usd:"3000",top10_pct:"100.0000",row_count:2};
  await page.route("**/api/institutions",async route=>{
    const body=route.request().postDataJSON();
    if(body.action==="follow")followed=true;
    if(body.action==="unfollow")followed=false;
    if(body.action==="import")imported=true;
    await route.fulfill({json:{catalog:[{cik:"123",name:report.manager}],follows:followed?[{cik:"123",name:report.manager}]:[],reports:imported && body.cik==="123"?[report]:[],latest:imported && body.cik==="123"?{...report,rows:[{row:0,issuer:"SYNTHETIC COMPANY A",security_class:"COM",cusip:"000000001",quantity:"20",quantity_type:"SH",put_call:"",value_usd:"2000",weight_pct:"66.6667"},{row:1,issuer:"SYNTHETIC COMPANY B",security_class:"COM",cusip:"000000002",quantity:"10",quantity_type:"SH",put_call:"",value_usd:"1000",weight_pct:"33.3333"}]}:null,limitations:"Synthetic quarterly fixture, not current holdings or total AUM.",offset:0}});
  });
  await page.goto("/institutions");
  await expect(page.getByRole("heading",{name:"Follow the disclosed capital."})).toBeVisible();
  await expect(page.getByText("No disclosure imported for this manager")).toBeVisible();
  await page.getByLabel("Manager CIK").fill("123");await page.getByLabel("Display name").fill(report.manager);
  await page.getByRole("button",{name:"Open manager",exact:true}).click();
  await page.getByRole("button",{name:"Follow manager",exact:true}).click();
  await expect(page.getByRole("button",{name:"Following · Unfollow",exact:true})).toBeVisible();
  await page.getByText("Update / import a disclosure",{exact:true}).click();
  await page.getByLabel("Accession",{exact:true}).fill(report.accession);
  await page.getByLabel("Filed date",{exact:true}).fill(report.filed_date);
  await page.getByLabel("Cover / primary XML").setInputFiles({name:"synthetic-cover.xml",mimeType:"text/xml",buffer:Buffer.from("<synthetic-cover/>")});
  await page.getByLabel("Information-table XML").setInputFiles({name:"synthetic-table.xml",mimeType:"text/xml",buffer:Buffer.from("<synthetic-table/>")});
  await page.getByRole("button",{name:"Validate and import disclosure"}).click();
  await expect(page.getByRole("cell",{name:"66.6667%"})).toBeVisible();
  await expect(page.getByText("Manually imported · source not independently verified")).toBeVisible();
  await expect(page.getByRole("link",{name:"Open original SEC filing"})).toHaveAttribute("href",report.source_url);
  await page.reload();await page.getByRole("button",{name:"SYNTHETIC QUALIFICATION MANAGER CIK 123",exact:true}).click();await expect(page.getByRole("cell",{name:"SYNTHETIC COMPANY A COM"})).toBeVisible();
  await page.evaluate(()=>window.scrollTo({top:0,behavior:"instant"}));
  await page.screenshot({path:"output/institutional-desktop-synthetic.png",fullPage:true});
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.evaluate(()=>window.scrollTo({top:0,behavior:"instant"}));
  await page.screenshot({path:"output/institutional-mobile-synthetic.png",fullPage:true});
});

test("institutional failure stays unavailable without fake holdings",async({page})=>{
  await page.route("**/api/institutions",route=>route.fulfill({status:503,json:{detail:"Institutional research unavailable"}}));
  await page.goto("/institutions");await expect(page.getByRole("alert",{name:"Institutional research error"})).toContainText("Institutional research unavailable");
  await expect(page.getByRole("button",{name:"Follow manager",exact:true})).toBeDisabled();
  await expect(page.getByText("REPORTED SECURITIES VALUE",{exact:true})).toHaveCount(0);
});
