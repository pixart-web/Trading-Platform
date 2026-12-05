"use client";

import { useEffect, useRef, useState } from "react";
import {
  createChart, CandlestickSeries, HistogramSeries, BaselineSeries, ColorType, CrosshairMode,
  type IChartApi, type UTCTimestamp, type SeriesMarker, LineSeries, LineStyle, createSeriesMarkers,
} from "lightweight-charts";
import {ChartAnnotationControls} from "./chart-annotation-controls";
import type {ChartAnalysis,ChartAnnotations} from "@/lib/charting";
import type { Candle } from "@/lib/market-data";
import { zoneTimes, type Zone } from "@/lib/zones";

const NO_ZONES: Zone[] = [];

export function PriceChart({ candles, zones = NO_ZONES, analysis }: { candles: Candle[]; zones?: Zone[]; analysis?:ChartAnalysis }) {
  const [enabled,setEnabled]=useState<string[]>(["SMA","EMA","RSI","STRUCTURE"]);
  const [record,setRecord]=useState<{identity:string;value:ChartAnnotations|null}>();
  const identity=(candles[0]?.market_id??"")+"/"+(candles[0]?.source??"");
  const annotations=record?.identity===identity?record.value:null;
  const valid=analysis && analysis.input_count===candles.length && analysis.market_id===candles[0]?.market_id && analysis.timeframe===candles[0]?.timeframe && analysis.source===candles[0]?.source && analysis.indicators.every(series=>series.points.length===candles.length&&series.points.every((point,i)=>Date.parse(point.time)===Date.parse(candles[i].open_time)))?analysis:undefined;
  const viewport=useRef<{key:string;range:{from:number;to:number}|null}|null>(null);
  const dataKey=identity+(candles[0]?.open_time??"")+(candles.at(-1)?.open_time??"");
  const container = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const [hovered, setHovered] = useState<Candle | null>(null);
  const current = hovered ?? candles[candles.length - 1];

  useEffect(() => {
    if (!container.current) return;
    const chart = createChart(container.current, {
      autoSize: true,
      layout: { background: { type: ColorType.Solid, color: "#121a25" }, textColor: "#9aabbe", fontSize: 12 },
      grid: { vertLines: { color: "#243243" }, horzLines: { color: "#243243" } },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: "#283646" },
      timeScale: { borderColor: "#283646", timeVisible: true, secondsVisible: false },
      localization: { locale: "pt-PT" },
    });
    chartRef.current = chart;
    const prices = chart.addSeries(CandlestickSeries, {
      upColor: "#27c5a1", downColor: "#ed6a7c", borderVisible: false,
      wickUpColor: "#27c5a1", wickDownColor: "#ed6a7c",
      priceFormat: { type: "custom", formatter: (price: number) =>
        price.toLocaleString("pt-PT", { maximumSignificantDigits: 10 }), minMove: 0.00000001 },
    });
    const volume = chart.addSeries(HistogramSeries, {
      priceFormat: { type: "volume" }, priceScaleId: "", lastValueVisible: false, priceLineVisible: false,
    }, 1);
    chart.panes()[0].setStretchFactor(4);
    chart.panes()[1].setStretchFactor(1);
    prices.setData(candles.map(c => ({
      time: Date.parse(c.open_time) / 1000 as UTCTimestamp,
      open: Number(c.open), high: Number(c.high), low: Number(c.low), close: Number(c.close),
    })));
    volume.setData(candles.map(c => ({
      time: Date.parse(c.open_time) / 1000 as UTCTimestamp, value: Number(c.volume),
      color: Number(c.close) >= Number(c.open) ? "#23705c" : "#703748",
    })));
    for (const zone of zones) {
      const times = zoneTimes(zone, candles);
      if (!times) continue;
      const support = zone.role === "SUPPORT";
      const color = support ? "#27c5a1" : "#ed6a7c";
      const band = chart.addSeries(BaselineSeries, {
        baseValue: { type: "price", price: Number(zone.lower) },
        topLineColor: color, topFillColor1: support ? "#27c5a122" : "#ed6a7c22",
        topFillColor2: support ? "#27c5a122" : "#ed6a7c22",
        bottomLineColor: color, bottomFillColor1: "transparent", bottomFillColor2: "transparent",
        baseLineVisible: false, priceLineVisible: false, lastValueVisible: false,
        crosshairMarkerVisible: false, lineWidth: 1, autoscaleInfoProvider: () => null,
      });
      band.setData(times.map(time => ({ time: time as UTCTimestamp, value: Number(zone.upper) })));
    }
    if(valid){
      let pane=2;
      for(const indicator of valid.indicators){
        if(!enabled.includes(indicator.kind))continue;
        const overlay=["SMA","EMA","BOLLINGER"].includes(indicator.kind);
        if(!overlay&&!["RSI","MACD","ATR"].includes(indicator.kind))continue;
        const index=overlay?0:pane++;
        const names=indicator.points.at(-1)?.features.map(f=>f.name)??[];
        for(const [j,name] of names.entries()){
          if(indicator.kind==="BOLLINGER"&&name==="bandwidth")continue;
          const color=indicator.kind==="SMA"?"#e7b45b":indicator.kind==="EMA"?"#7ba7e7":j===0?"#53d2b0":j===1?"#b89ef2":"#ed6a7c";
          const data=indicator.points.flatMap(point=>{const f=point.features.find(v=>v.name===name);return f?.value===null||f?.value===undefined?[]:[{time:Date.parse(point.time)/1000 as UTCTimestamp,value:Number(f.value)}];});
          const options={color,lineWidth:1 as const,title:indicator.kind+" / "+name,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false};
          if(name==="histogram"){const histogram=chart.addSeries(HistogramSeries,{...options},index);histogram.setData(data.map(p=>({...p,color:p.value>=0?"#23705c":"#703748"})));}
          else {const line=chart.addSeries(LineSeries,options,index);line.setData(data);if(indicator.kind==="RSI")for(const level of [30,70])line.createPriceLine({price:level,color:"#566377",lineWidth:1,lineStyle:LineStyle.Dashed,axisLabelVisible:false});}
        }
      }
      if(enabled.includes("STRUCTURE"))for(const level of valid.levels){if(level.start===level.end)continue;const line=chart.addSeries(LineSeries,{color:level.kind==="SUPPORT"?"#53d2b0":"#ed6a7c",lineWidth:1,lineStyle:LineStyle.Dashed,priceLineVisible:false,lastValueVisible:false,title:level.kind});line.setData([{time:Date.parse(level.start)/1000 as UTCTimestamp,value:Number(level.price)},{time:Date.parse(level.end)/1000 as UTCTimestamp,value:Number(level.price)}]);}
      if(enabled.includes("TRENDS"))for(const guide of valid.trendlines){const line=chart.addSeries(LineSeries,{color:"#8da6c2",lineWidth:1,priceLineVisible:false,lastValueVisible:false});line.setData([{time:Date.parse(guide.start)/1000 as UTCTimestamp,value:Number(guide.first)},{time:Date.parse(guide.end)/1000 as UTCTimestamp,value:Number(guide.last)}]);}
      const markers:SeriesMarker<UTCTimestamp>[]=[];
      if(enabled.includes("STRUCTURE")){
        for(const p of valid.pivots.filter(p=>p.relation!=="FIRST").slice(-30))markers.push({time:Date.parse(p.confirmed_on)/1000 as UTCTimestamp,position:p.kind==="HIGH"?"aboveBar":"belowBar",shape:"circle",color:"#9aabbe",text:p.relation});
        for(const event of valid.breaks.slice(-12))markers.push({time:Date.parse(event.bar_open)/1000 as UTCTimestamp,position:event.direction==="UP"?"belowBar":"aboveBar",shape:event.direction==="UP"?"arrowUp":"arrowDown",color:"#e7b45b",text:event.kind});
      }
      if(enabled.includes("PATTERNS"))for(const pattern of valid.patterns.slice(-40))markers.push({time:Date.parse(pattern.time)/1000 as UTCTimestamp,position:"aboveBar",shape:"square",color:"#b89ef2",text:({DOJI:"D",HAMMER_GEOMETRY:"H",INSIDE_BAR:"I",BULLISH_ENGULFING:"E+",BEARISH_ENGULFING:"E-"} as Record<string,string>)[pattern.kind]??pattern.kind});
      for(const trade of annotations?.trades??[]){const bar=candles.find(c=>Date.parse(c.open_time)<=Date.parse(trade.time)&&Date.parse(trade.time)<Date.parse(c.close_time));if(bar)markers.push({time:Date.parse(bar.open_time)/1000 as UTCTimestamp,position:trade.side==="BUY"?"belowBar":"aboveBar",shape:trade.side==="BUY"?"arrowUp":"arrowDown",color:"#7ba7e7",text:"PAPER "+trade.side});}
      createSeriesMarkers(prices,markers.sort((a,b)=>Number(a.time)-Number(b.time)));
    }
    for(const level of annotations?.levels??[]){const anchor=chart.addSeries(LineSeries,{color:"transparent",lineVisible:false,lastValueVisible:false,priceLineVisible:false,crosshairMarkerVisible:false});if(candles.length>1)anchor.setData([{time:Date.parse(candles[0].open_time)/1000 as UTCTimestamp,value:Number(level.price)},{time:Date.parse(candles.at(-1)!.open_time)/1000 as UTCTimestamp,value:Number(level.price)}]);prices.createPriceLine({price:Number(level.price),color:level.kind==="STOP_LOSS"?"#ed6a7c":level.kind==="TAKE_PROFIT"?"#53d2b0":"#e7b45b",lineWidth:1,lineStyle:LineStyle.Dashed,axisLabelVisible:true,title:"PLAN "+level.kind});}
    const forecast=annotations?.forecast;
    if(forecast)for(const [key,color] of [["expected","#b89ef2"],["low","#8c7caa"],["high","#8c7caa"]] as const){const line=chart.addSeries(LineSeries,{color,lineWidth:1,lineStyle:LineStyle.Dashed,priceLineVisible:false,title:"Recorded "+forecast.horizon+" / "+key});line.setData([{time:Date.parse(forecast.generated_at)/1000 as UTCTimestamp,value:Number(forecast.reference)},{time:Date.parse(forecast.expires_at)/1000 as UTCTimestamp,value:Number(forecast[key])}]);}
    for(const p of chart.panes())p.setStretchFactor(1);
    chart.panes()[0].setStretchFactor(4);
    const byTime = new Map(candles.map(c => [Date.parse(c.open_time) / 1000, c]));
    chart.subscribeCrosshairMove(param => {
      setHovered(typeof param.time === "number" ? byTime.get(param.time) ?? null : null);
    });
    if(viewport.current?.key===dataKey&&viewport.current.range)chart.timeScale().setVisibleLogicalRange(viewport.current.range);else chart.timeScale().fitContent();
    return () => { viewport.current={key:dataKey,range:chart.timeScale().getVisibleLogicalRange()};chartRef.current = null; chart.remove(); };
  }, [candles, zones, enabled, valid, annotations, dataKey]);

  function zoom(factor: number) {
    const scale = chartRef.current?.timeScale();
    const range = scale?.getVisibleLogicalRange();
    if (range) {
      const center = (range.from + range.to) / 2, half = (range.to - range.from) * factor / 2;
      scale?.setVisibleLogicalRange({ from: center - half, to: center + half });
    }
  }

  return <section aria-label="Price and volume chart">
    {analysis&&<div className="ac-toolbar" role="group" aria-label="Advanced chart layers">{["SMA","EMA","BOLLINGER","RSI","MACD","ATR","STRUCTURE","TRENDS","PATTERNS"].map(kind=><button key={kind} aria-pressed={enabled.includes(kind)} onClick={()=>setEnabled(v=>v.includes(kind)?v.filter(k=>k!==kind):[...v,kind])}>{kind}</button>)}</div>}
    {analysis&&!valid&&<p role="alert">Chart analytics identity mismatch; overlays suppressed.</p>}
    <div className="chart-legend">
      <span>{current ? new Date(current.open_time).toISOString().replace("T", " ").slice(0, 16) : "—"} UTC</span>
      {current && <><span>A <b>{current.open}</b></span><span>High <b>{current.high}</b></span>
        <span>Low <b>{current.low}</b></span><span>F <b>{current.close}</b></span><span>Vol <b>{current.volume}</b></span></>}
    </div>
    <div ref={container} style={valid?{height:enabled.filter(k=>["RSI","MACD","ATR"].includes(k)).length*95+360}:undefined} className="chart-canvas" data-testid="price-chart" />
    <div className="chart-footer"><span>Price · Volume · UTC</span>
      <div className="chart-actions">
        <button onClick={() => zoom(0.75)} aria-label="Zoom in">+</button>
        <button onClick={() => zoom(1.3)} aria-label="Zoom out">−</button>
        <button onClick={() => chartRef.current?.timeScale().fitContent()}>Ajustar</button>
      </div>
    </div>
    {valid&&<div className="ac-evidence"><strong>Structure: {valid.state}</strong><span>Momentum ROC14: {valid.indicators.find(i=>i.kind==="ROC")?.points.at(-1)?.features.find(f=>f.name==="roc_percent")?.value?Number(valid.indicators.find(i=>i.kind==="ROC")!.points.at(-1)!.features.find(f=>f.name==="roc_percent")!.value).toFixed(4):"Unavailable"}%</span><span>MTF H1/D1: {valid.multi_timeframe?.agreement??"Unavailable"}</span>{valid.multi_timeframe?.frames.map(f=><small key={f.timeframe}>{f.timeframe}: {f.state} · close {f.last_close??"—"}</small>)}<p>Historical reconstruction · available {valid.available_at}. Confirmed swings are marked at confirmation. Patterns/guides are descriptive, not predictions. Pattern legend: D doji, H hammer geometry, I inside bar, E+/E− engulfing. Levels show the latest price-relative role, not past role history.</p><details><summary>Exact indicators, patterns and provenance</summary><pre>{JSON.stringify(valid,null,2)}</pre></details></div>}
    {annotations?.forecast&&<p className="mi-footnote">Recorded forecast {annotations.forecast.forecast_id.slice(0,12)} · horizon {annotations.forecast.horizon} · {annotations.forecast.expired?"EXPIRED":"recorded"} · UNCALIBRATED; bounds are model scenarios, not validated confidence.</p>}
    {annotations?.levels.length? <p className="mi-footnote">Manual plan drawings only — {annotations.levels.map(l=>l.kind+" "+l.price).join(" / ")}</p>:null}
    <ChartAnnotationControls key={identity} market={candles[0]?.market_id??""} source={candles[0]?.source??""} onChange={value=>setRecord({identity,value})}/>
  </section>;
}
