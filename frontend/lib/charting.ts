import {z} from "zod";
const at=z.iso.datetime({offset:true});
const number=z.string().max(128).refine(v=>v.trim().length>0&&Number.isFinite(Number(v)),"Invalid chart decimal");
const feature=z.object({name:z.string().max(60),value:number.nullable(),status:z.enum(["READY","WARMUP","UNDEFINED"]),reason:z.string().nullable()}).refine(v=>(v.status==="READY")===(v.value!==null));
const swing=z.object({kind:z.enum(["HIGH","LOW"]),relation:z.string(),price:number,pivot_open:at,confirmed_on:at,available_at:at});
export const chartSchema=z.object({version:z.literal("advanced-chart-1"),market_id:z.string(),timeframe:z.string(),source:z.string(),input_hash:z.string().regex(/^[a-f0-9]{64}$/),generated_at:at,available_at:at,input_count:z.number().int().min(1).max(1000),state:z.string(),reason:z.string(),
 indicators:z.array(z.object({kind:z.string(),parameters:z.object({period:z.number().int().min(2).max(500)}),points:z.array(z.object({time:at,available_at:at,features:z.array(feature).max(10)})).max(1000)})).max(15),
 pivots:z.array(swing).max(1000),breaks:z.array(z.object({kind:z.string(),direction:z.string(),bar_open:at,available_at:at,level:swing})).max(1000),
 patterns:z.array(z.object({kind:z.string(),time:at,price:number,available_at:at})).max(5000),
 trendlines:z.array(z.object({kind:z.string(),start:at,end:at,first:number,last:number,available_at:at})).max(40),levels:z.array(z.object({kind:z.string(),price:number,start:at,end:at,available_at:at})).max(2),
 multi_timeframe:z.object({as_of:at,agreement:z.string(),frames:z.array(z.object({timeframe:z.string(),state:z.string(),last_close:at.nullable(),available_at:at.nullable(),input_hash:z.string().nullable()})).max(8)}).optional(),
}).refine(v=>Date.parse(v.available_at)<=Date.parse(v.generated_at));
export type ChartAnalysis=z.infer<typeof chartSchema>;
export const annotationsSchema=z.object({trades:z.array(z.object({id:z.string(),time:at,price:number,side:z.enum(["BUY","SELL"]),origin:z.literal("PAPER_RECORD_NOT_REAL_ORDER")})).max(200),levels:z.array(z.object({kind:z.string(),price:number,origin:z.literal("MANUAL_PLAN_NOT_ORDER")})).max(4),forecast:z.object({forecast_id:z.string(),generated_at:at,expires_at:at,reference:number,low:number,expected:number,high:number,horizon:z.string(),calibration:z.literal("UNCALIBRATED"),expired:z.boolean(),origin:z.string()}).nullable()});
export type ChartAnnotations=z.infer<typeof annotationsSchema>;
