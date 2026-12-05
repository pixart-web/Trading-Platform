"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { z } from "zod";

const entity = z.object({cik:z.string().regex(/^\d{1,10}$/),name:z.string().max(160)});
const decimal = z.string().regex(/^\d+(\.\d+)?$/);
const report = z.object({cik:z.string().regex(/^[0-9]{1,10}$/),snapshot_id:z.string(),manager:z.string(),accession:z.string(),period_end:z.string(),filed_date:z.string(),received_at:z.string(),origin:z.string(),source_url:z.string().url().refine(v=>v.startsWith("https://www.sec.gov/Archives/edgar/data/")),reported_value_usd:decimal,top10_pct:decimal,row_count:z.number().int().max(10000)});
const row = z.object({row:z.number().int(),issuer:z.string(),security_class:z.string(),cusip:z.string(),quantity:decimal,quantity_type:z.string(),put_call:z.string(),value_usd:decimal,weight_pct:decimal});
const schema = z.object({catalog:z.array(entity),follows:z.array(entity).max(100),reports:z.array(report).max(100),latest:report.extend({rows:z.array(row).max(100)}).nullable(),limitations:z.string(),offset:z.number().int(),comparison:z.object({period_from:z.string(),period_to:z.string(),total_changes:z.number(),limitation:z.string(),changes:z.array(z.object({cusip:z.string(),issuer:z.string(),status:z.string(),before:z.string(),after:z.string(),delta:z.string(),quantity_type:z.string()})).max(100)}).nullable().optional()});
type Workspace = z.infer<typeof schema>;
const money = (s:string) => {const [n,f]=s.split(".");return n.replace(/\B(?=(\d{3})+(?!\d))/g,",")+(f ? "."+f:"");};

async function query(action:string,selected:string,extra:Record<string,unknown>={}) {
  const response = await fetch("/api/institutions",{method:"POST",headers:{"Content-Type":"application/json","X-PA-UI-Request":"institutions"},body:JSON.stringify({action,cik:selected,...extra})});
  const result = await response.json();
  if(!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Disclosure request failed");
  const parsed = schema.parse(result);
  if (parsed.latest && parsed.latest.cik.replace(/^0+/, "") !== selected.replace(/^0+/, "")) throw new Error("Disclosure manager does not match the selected CIK");
  return parsed;
}

export function InstitutionalWorkspace() {
  const [data,setData] = useState<Workspace|null>(null);
  const [cik,setCik] = useState("1067983");
  const [name,setName] = useState("Berkshire Hathaway");
  const [agent,setAgent] = useState("");
  const [busy,setBusy] = useState(true);
  const [error,setError] = useState("");
  const [accession,setAccession] = useState("");
  const [filed,setFiled] = useState("");
  const [cover,setCover] = useState("");
  const [table,setTable] = useState("");
  const current = useRef(0);
  const load = useCallback(async (action:string, selected:string, extra:Record<string,unknown>={}) => {
    const request = ++current.current;setBusy(true);setError("");
    try {
      const parsed = await query(action,selected,extra);
      if(request === current.current) setData(parsed);
    } catch(e) {if(request === current.current) {setData(null);setError(e instanceof Error ? e.message : "Unable to read disclosure");}}
    finally {if(request === current.current) setBusy(false);}
  },[]);
  useEffect(()=>{
    let active=true; const version=current.current;
    query("state","1067983").then(value=>{if(active && version===current.current)setData(value);})
      .catch(e=>{if(active && version===current.current)setError(e instanceof Error?e.message:"Research unavailable");})
      .finally(()=>{if(active && version===current.current)setBusy(false);});
    return ()=>{active=false;};
  },[]);
  const choose = (id:string,label:string) => {setCik(id);setName(label);setData(null);void load("state",id);};
  const following = data?.follows.some(v=>v.cik===cik) ?? false;
  async function file(e:React.ChangeEvent<HTMLInputElement>,save:(text:string)=>void,max:number) {
    try {const f=e.target.files?.[0];if(!f)return;if(f.size>max)throw new Error("Document exceeds import limit");save(await f.text());setError("");}catch(e){save("");setError(e instanceof Error?e.message:"Unable to open XML");}
  }
  return <div className="investment-page">
    <header className="investment-heading"><div><span className="eyebrow">INSTITUTIONAL RESEARCH</span><h1>Follow the disclosed capital.</h1><p>Explore what investment managers report. Keep the source, period and limitations in view.</p></div><span className="quiet-badge">SEC 13F · read-only research</span></header>
    <div className="research-workspace">
      <aside className="entity-rail">
        <h2>Investment managers</h2><p className="muted">A manager disclosure can span many funds.</p>
        <span className="eyebrow">YOUR FOLLOWING</span>
        {data?.follows.length===0 && <p className="empty-hint">Follow a manager to build your research list.</p>}
        {data?.follows.map(v=><button key={v.cik} aria-pressed={cik===v.cik} onClick={()=>choose(v.cik,v.name)} disabled={busy}>{v.name}<small>CIK {v.cik}</small></button>)}
        <span className="eyebrow">DIRECTORY</span>{(data?.catalog ?? [{cik:"1067983",name:"Berkshire Hathaway"},{cik:"1350694",name:"Bridgewater Associates"},{cik:"102909",name:"The Vanguard Group"},{cik:"1364742",name:"BlackRock"}]).map(v=><button key={v.cik} aria-pressed={cik===v.cik} onClick={()=>choose(v.cik,v.name)} disabled={busy}>{v.name}<small>SEC reporting manager</small></button>)}
        <form className="custom-manager" onSubmit={e=>{e.preventDefault();choose(cik,name);}}><label>Manager CIK<input disabled={busy} value={cik} onChange={e=>{setCik(e.target.value);setData(null);}} pattern="[0-9]{1,10}" required maxLength={10}/></label><label>Display name<input disabled={busy} value={name} onChange={e=>setName(e.target.value)} required maxLength={160}/></label><button disabled={busy}>Open manager</button></form>
      </aside>
      <section className="entity-detail" aria-label="Institutional holdings">
        <div className="entity-heading"><div><span className="eyebrow">MANAGER / CIK {cik}</span><h2>{data?.latest?.manager ?? name}</h2><p>Publicly disclosed positions · amounts in USD</p></div><button className="primary-button" disabled={busy || !data} onClick={()=>void load(following?"unfollow":"follow",cik,{name})}>{following?"Following · Unfollow":"Follow manager"}</button></div>
        {error && <div className="error-box" role="alert" aria-label="Institutional research error">{error}<button onClick={()=>void load("state",cik)} disabled={busy}>Reload saved research</button></div>}
        {busy && <p role="status" className="loading-line">Reading verified research records…</p>}
        {data?.latest ? <><div className="investment-metrics"><div><span>REPORTED SECURITIES VALUE</span><strong>${money(data.latest.reported_value_usd)}</strong><small>USD · not total AUM</small></div><div><span>DISCLOSED POSITIONS</span><strong>{data.latest.row_count.toLocaleString()}</strong><small>Information-table entries</small></div><div><span>TOP 10 CONCENTRATION</span><strong>{data.latest.top10_pct}%</strong><small>Of the disclosed value</small></div><div><span>REPORTING PERIOD</span><strong>{data.latest.period_end}</strong><small>Filed {data.latest.filed_date}</small></div></div>
          <div className="report-provenance"><span>{data.latest.origin === "SEC_EDGAR"?"Retrieved from SEC EDGAR":"Manually imported · source not independently verified"}</span><span>Received {data.latest.received_at}</span><a href={data.latest.source_url} target="_blank" rel="noreferrer">Open original SEC filing ↗</a></div>
          <div className="table-scroll holdings-table"><table><caption>Disclosed holdings · {data.latest.period_end} · exact values from filing</caption><thead><tr><th>Issuer / security</th><th>CUSIP</th><th>Reported quantity</th><th>Reported value USD</th><th>Weight</th></tr></thead><tbody>{data.latest.rows.map(r=><tr key={r.row}><td><strong>{r.issuer}</strong><small>{r.security_class}{r.put_call?" · "+r.put_call:""}</small></td><td className="mono">{r.cusip}</td><td className="numeric">{money(r.quantity)} {r.quantity_type}</td><td className="numeric">${money(r.value_usd)}</td><td className="numeric">{r.weight_pct}%</td></tr>)}</tbody></table></div>
          <div className="table-pagination"><span>{data.offset+1}–{Math.min(data.offset+100,data.latest.row_count)} of {data.latest.row_count}</span><button disabled={busy || data.offset===0} onClick={()=>void load("state",cik,{offset:data.offset-100})}>Previous</button><button disabled={busy || data.offset+100>=data.latest.row_count} onClick={()=>void load("state",cik,{offset:data.offset+100})}>Next</button></div>
          {data.comparison && <details className="research-history"><summary>Reported quantity changes · {data.comparison.period_from} → {data.comparison.period_to}</summary><p>{data.comparison.limitation}</p><div className="table-scroll"><table><caption>Up to 100 of {data.comparison.total_changes} disclosed aggregate changes</caption><thead><tr><th>Issuer</th><th>Status</th><th>Prior quantity</th><th>Current quantity</th></tr></thead><tbody>{data.comparison.changes.map((r,i)=><tr key={i}><td>{r.issuer}<small>{r.cusip}</small></td><td>{r.status.replaceAll("_"," ")}</td><td>{r.before} {r.quantity_type}</td><td>{r.after} {r.quantity_type}</td></tr>)}</tbody></table></div></details>}
          <details className="research-history"><summary>Disclosure history · {data.reports.length} immutable snapshots</summary>{data.reports.map(r=><p key={r.snapshot_id}>{r.period_end} · filed {r.filed_date} · {r.accession} · {r.origin}</p>)}</details>
        </> : !busy && <div className="institutional-empty"><span className="empty-initial">13F</span><h3>No disclosure imported for this manager</h3><p>Follow the entity now. Retrieve the latest filing with your SEC contact identification, or import its official XML documents below.</p><a href={`https://www.sec.gov/edgar/browse/?CIK=${encodeURIComponent(cik)}`} target="_blank" rel="noreferrer">Find official SEC filings ↗</a></div>}
        <div className="disclosure-caveat"><strong>Disclosure is a historical observation.</strong><p>{data?.limitations ?? "13F is quarterly and may arrive 45 days after quarter-end. It does not show a complete current portfolio, cash, all shorts, all non-US assets or verified transactions. No copy trading."}</p></div>
        <details className="import-disclosure"><summary>Update / import a disclosure</summary><form onSubmit={e=>{e.preventDefault();void load("refresh",cik,{user_agent:agent});}}><h3>Retrieve from SEC</h3><label>SEC User-Agent / operator contact<input placeholder="Your organisation and your contact email" value={agent} onChange={e=>setAgent(e.target.value)} maxLength={200} required/></label><p className="muted">Used only for this SEC request. No background polling. Access denial keeps saved reports intact.</p><button disabled={busy}>Retrieve latest complete 13F</button></form><form onSubmit={e=>{e.preventDefault();void load("import",cik,{accession,filed_date:filed,cover_xml:cover,holdings_xml:table});}}><h3>Import official XML</h3><div className="import-fields"><label>Accession<input placeholder="0000000000-26-000000" value={accession} onChange={e=>setAccession(e.target.value)} required pattern="[0-9]{10}-[0-9]{2}-[0-9]{6}"/></label><label>Filed date<input type="date" value={filed} onChange={e=>setFiled(e.target.value)} required/></label><label>Cover / primary XML<input type="file" accept=".xml" onChange={e=>void file(e,setCover,200000)}/></label><label>Information-table XML<input type="file" accept=".xml" onChange={e=>void file(e,setTable,4000000)}/></label></div><button disabled={busy || !cover || !table}>Validate and import disclosure</button></form></details>
      </section>
    </div>
  </div>;
}
