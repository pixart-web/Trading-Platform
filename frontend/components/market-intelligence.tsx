"use client";
import dynamic from "next/dynamic";
import Link from "next/link";
import {useEffect,useState} from "react";
import {observationsSchema,type Observations} from "@/lib/observations";
const Chart=dynamic(()=>import("./price-chart").then(m=>m.PriceChart),{ssr:false,loading:()=> <div className="mi-empty">Preparing chart…</div>});
const bases=["BTC","ETH","SOL","XRP","ADA","AVAX"] as const;
function usePanel(action:string,venue:string,symbol:string,frame:string,revision:number,live:boolean){
 const key=new URLSearchParams({action,venue,symbol,timeframe:frame}).toString();
 const [value,setValue]=useState<{key:string;data?:Observations;error?:string}>();
 useEffect(()=>{
  let stopped=false,busy=false;let controller:AbortController|undefined;
  async function load(){
   if(busy||document.hidden||stopped)return;busy=true;controller=new AbortController();
   try{const response=await fetch("/api/observations?"+key,{signal:controller.signal,cache:"no-store"});if(!response.ok)throw Error("Source unavailable");const data=observationsSchema.parse(await response.json());if(data.venue!==venue||data.symbol!==symbol||data.history?.candles.some(bar=>bar.timeframe!==frame))throw Error("Market identity mismatch");if(!stopped)setValue({key,data});}
   catch(error){if(!stopped && !controller.signal.aborted)setValue({key,error:error instanceof Error?error.message:"Source unavailable"});}
   finally{busy=false;}
  }
  void load();const timer=live?setInterval(()=>void load(),action==="snapshot"?10000:action==="overview"?30000:(action==="history"||action==="chart")?60000:300000):undefined;
  function visibility(){if(document.hidden)controller?.abort();else if(live)void load();}
  document.addEventListener("visibilitychange",visibility);
  return()=>{stopped=true;controller?.abort();clearInterval(timer);document.removeEventListener("visibilitychange",visibility);};
 },[key,revision,live,action,venue,symbol,frame]);
 return value?.key===key?value:undefined;
}
function price(value:string|undefined,digits=4){return value===undefined?"—":Number(value).toLocaleString("en-US",{maximumFractionDigits:digits});}
function utc(value:string|undefined){return value?new Date(value).toISOString().replace("T"," ").slice(0,19)+" UTC":"Awaiting source";}
const coverage=[
 ["Crypto spot","PUBLIC FEEDS","Coinbase EUR · Binance / KuCoin USDT"],
 ["Historical data","AVAILABLE","Public closed candles + existing canonical replay"],
 ["Quotes / order books","REST SNAPSHOTS","10s opt-in polling · top20 levels, not continuous L2"],
 ["Forex","DAILY REFERENCE","ECB EUR reference fixings; no tradable bid/ask"],
 ["Official news","FED RELEASES","Official source titles, publication and links"],
 ["Stocks / ETFs / indices","PROVIDER REQUIRED","Domain/history support; qualified market feed missing"],
 ["Fundamentals / earnings","BACKEND / SEC","Existing CompanyFacts import; no complete earnings calendar"],
 ["Macro series","PARTIAL","ECB FX + Fed releases; CPI/GDP numeric feeds missing"],
 ["Commodities / futures / options","PROVIDER REQUIRED","Existing derivatives context; no native market-data feed"],
 ["SEC filings","AVAILABLE","Existing institutional13F and CompanyFacts boundaries"],
 ["XTB","API DISCONTINUED","Official API retired14 March2025; no integration claimed"],
];
export function MarketIntelligence(){
 const [venue,setVenue]=useState("coinbase"),[base,setBase]=useState("BTC"),[frame,setFrame]=useState("1h"),[revision,setRevision]=useState(0),[live,setLive]=useState(false),[tab,setTab]=useState("Market overview"),[now,setNow]=useState(()=>Date.now());
 const symbol=base+"-"+(venue==="coinbase"?"EUR":"USDT");
 const snapshot=usePanel("snapshot",venue,symbol,frame,revision,live),overview=usePanel("overview",venue,symbol,frame,revision,live),history=usePanel("chart",venue,symbol,frame,revision,live),reference=usePanel("reference",venue,symbol,frame,revision,false),news=usePanel("news",venue,symbol,frame,revision,false);
 useEffect(()=>{const timer=setInterval(()=>setNow(Date.now()),1000);return()=>clearInterval(timer);},[]);
 const stats=snapshot?.data?.stats,book=snapshot?.data?.book,ticker=snapshot?.data?.ticker,bars=history?.data?.history;
 const age=book?Math.max(0,Math.floor((now-Date.parse(book.received_at))/1000)):null;
 const errors=[snapshot,overview,history,reference,news].flatMap(p=>p?.error?[p.error]:p?.data?Object.values(p.data.errors):[]);
 const change=stats?Number(stats.change_pct):null;
 return <div className="mi-terminal">
  <header className="mi-heading"><div><span className="eyebrow">POCKETALPHA / MARKET INTELLIGENCE</span><h1>Market overview <span>/ Intelligence</span></h1><p>Price, depth and context. Every observation keeps its source.</p></div><div className="mi-heading-actions"><span className="mi-private">PRIVATE RESEARCH <i/> REAL EXECUTION OFF</span><button className="secondary" onClick={()=>setRevision(n=>n+1)}>↻ Refresh sources</button></div></header>
  <div className="mi-tabs" role="tablist" aria-label="Market intelligence views">{["Market overview","Data coverage"].map(name=><button key={name} role="tab" aria-selected={tab===name} onClick={()=>setTab(name)}>{name}</button>)}<Link href="/">Historical workbench ↗</Link><Link href="/institutions">Institutional investors ↗</Link></div>
  {tab==="Data coverage"?<section className="mi-panel"><div className="mi-panel-title"><h2>Operational coverage</h2><span>MI-1 / qualified scope</span></div><div className="table-scroll"><table><caption>Implemented mechanisms and available feeds are distinct.</caption><thead><tr><th>Capability</th><th>State</th><th>Current scope</th></tr></thead><tbody>{coverage.map(([name,status,detail])=><tr key={name}><td>{name}</td><td><span className={status.includes("REQUIRED")||status.includes("DISCONTINUED")?"mi-caution":"mi-accent"}>{status}</span></td><td>{detail}</td></tr>)}</tbody></table></div><p className="mi-footnote">Real-time global coverage needs provider permissions, instrument mapping and source qualification. These are not supplied by an XTB trading account. No mock prices or invented AI confidence are used.</p></section>:<>
  <div className="mi-controlbar"><div className="mi-venue"><label htmlFor="mi-venue">DATA VENUE</label><select id="mi-venue" value={venue} onChange={e=>setVenue(e.target.value)}><option value="coinbase">Coinbase / EUR</option><option value="binance">Binance / USDT</option><option value="kucoin">KuCoin / USDT</option></select></div><span className="mi-cadence">SPOT OBSERVATIONS <b>REST snapshots</b></span><label className="mi-poll"><input type="checkbox" checked={live} onChange={e=>setLive(e.target.checked)}/> Auto-refresh · 10s quotes</label><span className={age!==null&&age<=30?"mi-accent":"mi-caution"}>{age===null?"BOOK UNAVAILABLE":age>30?`STALE · ${age}s old`:`BOOK RECEIVED ${age}s AGO`}</span></div>
  <div className="mi-market-strip">{bases.map(asset=>{const row=overview?.data?.[asset];const c=row?Number(row.change_pct):null;return <button key={asset} className={base===asset?"selected":""} onClick={()=>setBase(asset)}><span><b>{asset}</b><small>/{venue==="coinbase"?"EUR":"USDT"}</small></span><strong>{price(row?.last,asset==="BTC"?2:4)}</strong><small className={c===null?"":c>=0?"mi-positive":"mi-negative"}>{c===null?(overview?"Unavailable":"Loading…"):`${c>=0?"+":""}${c.toFixed(2)}% /24h`}</small></button>;})}</div>
  <div className="mi-stats-grid">{[["LAST REPORTED TRADE",price(ticker?.last??stats?.last),symbol],["24H CHANGE",change===null?"—":`${change>=0?"+":""}${change.toFixed(2)}%`, "Venue rolling window"],["24H HIGH / LOW",stats?price(stats.high)+" / "+price(stats.low):"—",symbol.split("-")[1]],["24H BASE VOLUME",price(stats?.volume_base,2),base+" · source-reported"],["QUOTED SPREAD",book?price(book.spread_bps)+" bps":"—","From the same book snapshot"]].map(([label,value,note],index)=><div key={label} className="mi-stat"><span>{label}</span><strong className={index===1&&change!==null?(change>=0?"mi-positive":"mi-negative"):undefined}>{value}</strong><small>{note}</small></div>)}</div>
  <div className="mi-main-grid"><section className="mi-panel mi-chart"><div className="mi-panel-title"><h2>{symbol} <span>Price & volume</span></h2><div className="mi-frames" aria-label="Observation timeframe">{["1m","5m","15m","1h","1d"].map(f=><button aria-pressed={frame===f} key={f} onClick={()=>setFrame(f)}>{f}</button>)}</div></div>{bars?.candles.length?<Chart candles={bars.candles} analysis={history?.data?.chart??undefined}/>:<div className="mi-empty"><span>▥</span><h3>{history?.error||history?.data?.errors.history?"History unavailable":"Loading market history…"}</h3><p>No substitute observations will be drawn.</p></div>}<div className="mi-source-line"><span>{bars?.source??venue} · {bars?.candles.length??0} closed bars{bars?.missing_intervals?` · ${bars.missing_intervals} missing intervals; not filled`:""}</span><span>{utc(bars?.received_at)}</span></div></section>
  <section className="mi-panel mi-depth"><div className="mi-panel-title"><h2>Order book</h2><span>L2 / snapshot</span></div><div className="mi-depth-head"><span>Price {symbol.split("-")[1]}</span><span>Size {base}</span><span>Value</span></div>{book?<><div className="mi-levels">{book.asks.slice(0,6).reverse().map(level=><div key={level.price} className="ask"><span>{price(level.price)}</span><span>{price(level.quantity,6)}</span><span>{price(level.notional,0)}</span></div>)}</div><div className="mi-book-mid"><strong>{price(book.bid)} <small>bid</small></strong><span>Spread {price(book.spread)}</span></div><div className="mi-levels">{book.bids.slice(0,6).map(level=><div key={level.price} className="bid"><span>{price(level.price)}</span><span>{price(level.quantity,6)}</span><span>{price(level.notional,0)}</span></div>)}</div><div className="mi-depth-total"><span>Top20 displayed depth</span><b className="mi-positive">Bid {price(book.bids_notional,0)}</b><b className="mi-negative">Ask {price(book.asks_notional,0)}</b></div></>:<div className="mi-empty"><h3>Depth unavailable</h3><p>Waiting for a valid uncrossed source snapshot.</p></div>}<p className="mi-footnote">No continuous reconstruction or total-liquidity claim. Quote receipt {utc(book?.received_at)}. Last trade {utc(ticker?.event_at??undefined)}.</p></section></div>
  <div className="mi-context-grid"><section className="mi-panel"><div className="mi-panel-title"><h2>Market pulse</h2><span>Equal-size tiles / 24h change</span></div><div className="mi-heatmap">{bases.map(asset=>{const row=overview?.data?.[asset],change=row?Number(row.change_pct):null;return <button key={asset} onClick={()=>setBase(asset)} className={change===null?"unavailable":change>=0?"gain":"loss"}><b>{asset}</b><strong>{change===null?"—":`${change>=0?"+":""}${change.toFixed(2)}%`}</strong><small>{venue}</small></button>;})}</div><p className="mi-footnote">Selected venue only · not weighted by market capitalisation. USDT and EUR are kept separate.</p></section>
  <section className="mi-panel"><div className="mi-panel-title"><h2>FX reference</h2><span>ECB / daily</span></div><div className="mi-fx-list">{reference?.data?.reference?.rates.filter(r=>["USD","GBP","JPY","CHF","CAD","AUD"].includes(r.currency)).map(rate=><div key={rate.currency}><span>EUR / {rate.currency}</span><strong>{rate.per_eur}</strong></div>)??<p className="mi-footnote">Reference source unavailable or loading.</p>}</div><p className="mi-footnote">1 EUR = quoted units. Fixing {reference?.data?.reference?.fixing_date??"unavailable"}. Information only; not a tradable FX quote.</p></section>
  <section className="mi-panel"><div className="mi-panel-title"><h2>Official releases</h2><span>Federal Reserve</span></div><div className="mi-news">{news?.data?.news?.items.slice(0,5).map(item=><a key={item.url} href={item.url} target="_blank" rel="noreferrer"><time>{item.published_at.slice(0,10)}</time><strong>{item.title} ↗</strong></a>)??<p className="mi-footnote">Official releases unavailable or loading.</p>}</div><p className="mi-footnote">Fed releases only · no inferred sentiment or earnings calendar.</p></section></div>
  {errors.length>0&&<div className="mi-errors" role="status">{errors.length} source panel(s) unavailable. Valid observations retain their own receipt times; refresh to retry.</div>}
  <p className="mi-footnote">Venue selection affects research observations only. PAPER retains its existing Coinbase EUR feed and independent risk controls.</p>
  <div className="mi-bottom"><span>OBSERVATIONS / {venue.toUpperCase()} / {symbol}</span><span>{live?"POLLING ENABLED · stops when hidden":"AUTO-REFRESH PAUSED"}</span><Link href="/paper">PAPER workspace ↗</Link></div></>}
 </div>;
}
