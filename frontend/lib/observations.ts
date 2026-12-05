import { z } from "zod";
import { chartSchema } from "./charting";
import { candleSchema } from "./market-data";
const at=z.iso.datetime({offset:true});
const money=z.string().max(100).regex(/^-?\d+(\.\d+)?([Ee][+-]?\d+)?$/).refine(v=>Number.isFinite(Number(v)));
const source=z.object({received_at:at,source:z.string().max(60)});
const stats=source.extend({symbol:z.string(),venue:z.enum(["coinbase","binance","kucoin"]),quote_currency:z.enum(["EUR","USDT"]),last:money,open:money,high:money,low:money,volume_base:money,change_pct:money,event_at:at.nullable()});
const level=z.object({price:money,quantity:money,notional:money});
export const observationsSchema=z.object({version:z.literal("market-observations-1"),venue:z.enum(["coinbase","binance","kucoin"]),symbol:z.string(),quote_currency:z.enum(["EUR","USDT"]),generated_at:at,errors:z.record(z.string(),z.string().max(200)),
 chart:chartSchema.nullable().optional(),
 stats:stats.nullable().optional(),ticker:source.extend({last:money,event_at:at.nullable()}).nullable().optional(),
 book:source.extend({bids:z.array(level).max(20),asks:z.array(level).max(20),bid:money,ask:money,spread:money,spread_bps:money,bids_notional:money,asks_notional:money,sequence:z.string().max(64),event_at:at.nullable()}).nullable().optional(),
 history:source.extend({candles:z.array(candleSchema).max(240),missing_intervals:z.number().int().min(0).max(240)}).nullable().optional(),
 reference:source.extend({rates:z.array(z.object({currency:z.string().regex(/^[A-Z]{3}$/),per_eur:money})).max(64),fixing_date:z.iso.date(),source_url:z.literal("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"),cadence:z.literal("DAILY_REFERENCE_NOT_TRADABLE")}).nullable().optional(),
 news:source.extend({items:z.array(z.object({title:z.string().max(2048),url:z.url().refine(u=>new URL(u).origin==="https://www.federalreserve.gov"),published_at:at})).max(20),scope:z.string()}).nullable().optional(),
 BTC:stats.nullable().optional(),ETH:stats.nullable().optional(),SOL:stats.nullable().optional(),XRP:stats.nullable().optional(),ADA:stats.nullable().optional(),AVAX:stats.nullable().optional(),
}).superRefine((value,ctx)=>{
 const currency=value.venue==="coinbase"?"EUR":"USDT";
 if(value.quote_currency!==currency || !value.symbol.endsWith("-"+currency))ctx.addIssue({code:"custom",message:"Currency identity mismatch"});
 for(const row of [value.stats,value.BTC,value.ETH,value.SOL,value.XRP,value.ADA,value.AVAX])if(row && (row.venue!==value.venue || row.quote_currency!==currency))ctx.addIssue({code:"custom",message:"Venue identity mismatch"});
 if(value.stats && value.stats.symbol!==value.symbol)ctx.addIssue({code:"custom",message:"Symbol mismatch"});
 for(const row of [value.stats,value.ticker,value.book])if(row && row.source!==value.venue+"-public")ctx.addIssue({code:"custom",message:"Source mismatch"});
 for(const bar of value.history?.candles??[])if(bar.market_id!==value.symbol || bar.source!==value.venue+"-public")ctx.addIssue({code:"custom",message:"Historical identity mismatch"});
});
export type Observations=z.infer<typeof observationsSchema>;
