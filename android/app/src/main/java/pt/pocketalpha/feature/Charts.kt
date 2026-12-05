package pt.pocketalpha.feature

import android.graphics.Paint
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.drawscope.drawIntoCanvas
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import pt.pocketalpha.core.Candle
import pt.pocketalpha.core.priceLabel
import pt.pocketalpha.core.axisPriceLabel
import java.math.BigDecimal
import kotlinx.serialization.json.*
import kotlin.math.*

/** Rendering only: all indicators and analytical overlays must originate on the server. */
@Composable fun FinancialChart(candles: List<Candle>, modifier: Modifier = Modifier, analysis: JsonObject? = null, layers: Set<String> = emptySet(), annotations: JsonObject? = null) {
    if (candles.isEmpty()) { Note("No candles stored for this market and interval."); return }
    var count by remember(candles) { mutableFloatStateOf(minOf(80, candles.size).toFloat()) }
    var offset by remember(candles) { mutableFloatStateOf(0f) }
    var verticalScale by remember(candles) { mutableFloatStateOf(1f) }
    var crosshair by remember(candles) { mutableIntStateOf(candles.lastIndex) }
    val shown = count.toInt().coerceIn(1, candles.size)
    val last = (candles.lastIndex - offset.toInt()).coerceIn(shown - 1, candles.lastIndex)
    val first = (last - shown + 1).coerceAtLeast(0)
    val visible = candles.subList(first, last + 1)
    val active = candles[crosshair.coerceIn(candles.indices)]
    Text("${active.open_time} UTC", style = MaterialTheme.typography.labelMedium, color = Muted)
    Text("O ${priceLabel(active.open)}  H ${priceLabel(active.high)}\nL ${priceLabel(active.low)}  C ${priceLabel(active.close)}  V ${priceLabel(active.volume)}",
        style = MaterialTheme.typography.bodySmall)
    Canvas(modifier.fillMaxWidth().height(280.dp).clipToBounds()
        .semantics { contentDescription = "Candlestick chart, ${candles.size} stored bars. Selected candle close ${active.close}, time ${active.open_time}. Use previous and next buttons for accessible selection." }
        .pointerInput(candles) {
            detectTransformGestures { _, pan, zoom, _ ->
                count = (count / zoom).coerceIn(minOf(12, candles.size).toFloat(), candles.size.toFloat())
                offset = (offset + pan.x / 8).coerceIn(0f, (candles.size - count.toInt()).coerceAtLeast(0).toFloat())
                verticalScale = (verticalScale + pan.y / 500).coerceIn(0.5f, 3f)
            }
        }.pointerInput(first, last) {
            detectTapGestures(onTap = { crosshair = (first + (it.x / size.width * shown).toInt()).coerceIn(first, last) },
                onLongPress = { crosshair = (first + (it.x / size.width * shown).toInt()).coerceIn(first, last) })
        }) {
        val planValues=annotations?.get("levels")?.jsonArray?.map {BigDecimal(it.jsonObject["price"]!!.jsonPrimitive.content)} ?: emptyList()
        val top = (visible.map {BigDecimal(it.high)}+planValues).maxOrNull()!!
        val bottom = (visible.map {BigDecimal(it.low)}+planValues).minOrNull()!!
        val range = (top - bottom).takeIf { it.signum() > 0 } ?: BigDecimal.ONE
        val middle = (top + bottom) / BigDecimal(2)
        val span = range.toDouble() * verticalScale
        val oscillators=layers.filter {it in setOf("RSI","MACD","ATR")}
        val chartBottom = size.height * if(oscillators.isEmpty()) 0.72f else 0.52f
        val right = size.width - 62.dp.toPx()
        val step = right / visible.size
        fun y(value: String): Float = (chartBottom / 2 - ((BigDecimal(value) - middle).toDouble() / span * chartBottom * 0.85)).toFloat()
        val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = android.graphics.Color.rgb(142, 160, 180); textSize = 10.dp.toPx() }
        repeat(5) { index ->
            val line = chartBottom * index / 4
            drawLine(Border, Offset(0f, line), Offset(size.width, line), 1f)
            val price = middle.toDouble() + (chartBottom / 2 - line) / chartBottom / 0.85 * span
            drawIntoCanvas { it.nativeCanvas.drawText(axisPriceLabel(price.toString()), right + 4, line + paint.textSize, paint) }
        }
        val maxVolume = visible.maxOf { BigDecimal(it.volume) }.takeIf { it.signum() > 0 } ?: BigDecimal.ONE
        visible.forEachIndexed { index, candle ->
            val x = (index + 0.5f) * step
            val color = if (BigDecimal(candle.close) >= BigDecimal(candle.open)) Accent else Negative
            drawLine(color, Offset(x, y(candle.high)), Offset(x, y(candle.low)), 1.dp.toPx())
            drawLine(color, Offset(x, y(candle.open)), Offset(x, y(candle.close) + 1), (step * 0.65f).coerceAtLeast(1f))
            val volumeHeight = (BigDecimal(candle.volume).divide(maxVolume, 12, java.math.RoundingMode.HALF_EVEN).toFloat() * size.height * if(oscillators.isEmpty()) 0.18f else 0.08f)
            drawLine(color.copy(alpha = 0.45f), Offset(x, (if(oscillators.isEmpty()) size.height - 20.dp.toPx() else size.height*0.64f)),
                Offset(x, (if(oscillators.isEmpty()) size.height - 20.dp.toPx() else size.height*0.64f) - volumeHeight), (step * 0.65f).coerceAtLeast(1f))
        }
        fun index(time: String): Int = candles.indexOfFirst {it.open_time==time}
        fun px(i: Int): Float = (i-first+0.5f)*step
        val indicators=analysis?.get("indicators")?.jsonArray ?: JsonArray(emptyList())
        for(item in indicators) {
            val row=item.jsonObject;val kind=row["kind"]?.jsonPrimitive?.content ?: continue
            if(kind !in layers)continue
            val points=row["points"]?.jsonArray ?: continue
            val names=points.lastOrNull()?.jsonObject?.get("features")?.jsonArray?.map {it.jsonObject["name"]!!.jsonPrimitive.content} ?: emptyList()
            for((featureIndex,name) in names.withIndex()) {
                if(kind=="BOLLINGER"&&name=="bandwidth")continue
                val values=points.map {point->point.jsonObject["features"]?.jsonArray?.firstOrNull {it.jsonObject["name"]?.jsonPrimitive?.content==name}?.jsonObject?.get("value")?.jsonPrimitive?.contentOrNull?.toDoubleOrNull()}
                val color=if(featureIndex==0) Accent else if(featureIndex==1) androidx.compose.ui.graphics.Color(0xFFB89EF2) else Negative
                if(kind in setOf("SMA","EMA","BOLLINGER")) {
                    for(i in first+1..last) {val a=values.getOrNull(i-1);val b=values.getOrNull(i);if(a!=null&&b!=null)drawLine(if(kind=="SMA") Amber else color,Offset(px(i-1),y(a.toString())),Offset(px(i),y(b.toString())),1.5f)}
                } else if(kind in oscillators) {
                    val strip=(size.height*0.28f)/oscillators.size;val topY=size.height*.68f+oscillators.indexOf(kind)*strip
                    val selected=points.drop(first).take(shown).flatMap {p->p.jsonObject["features"]?.jsonArray?.mapNotNull {it.jsonObject["value"]?.jsonPrimitive?.contentOrNull?.toDoubleOrNull()} ?: emptyList()};val low=if(kind=="RSI")0.0 else selected.minOrNull() ?:0.0;val high=if(kind=="RSI")100.0 else selected.maxOrNull() ?:1.0;val spanY=(high-low).takeIf{it>0}?:1.0
                    fun oy(v:Double)=(topY+(high-v)/spanY*(strip-22.dp.toPx())).toFloat()
                    for(i in first+1..last) {val a=values.getOrNull(i-1);val b=values.getOrNull(i);if(a!=null&&b!=null)drawLine(color,Offset(px(i-1),oy(a)),Offset(px(i),oy(b)),1.5f)}
                    drawIntoCanvas {it.nativeCanvas.drawText("$kind / $name",0f,topY+paint.textSize,paint)}
                }
            }
        }
        fun line(time1:String,price1:String,time2:String,price2:String,color:androidx.compose.ui.graphics.Color) {
            val a=index(time1);val b=index(time2);if(a>=first&&b<=last&&a>=0&&b>=a)drawLine(color,Offset(px(a),y(price1)),Offset(px(b),y(price2)),1.5f)
        }
        if("STRUCTURE" in layers) {
            analysis?.get("levels")?.jsonArray?.forEach {item->val row=item.jsonObject;val start=row["start"]!!.jsonPrimitive.content;val price=row["price"]!!.jsonPrimitive.content;val from=index(start).coerceAtLeast(first);if(from<=last)drawLine(if(row["kind"]!!.jsonPrimitive.content=="SUPPORT")Accent else Negative,Offset(px(from),y(price)),Offset(right,y(price)),1f)}
            analysis?.get("pivots")?.jsonArray?.forEach {item->val row=item.jsonObject;val i=index(row["confirmed_on"]!!.jsonPrimitive.content);if(i in first..last)drawIntoCanvas {it.nativeCanvas.drawText(row["relation"]!!.jsonPrimitive.content,px(i),y(row["price"]!!.jsonPrimitive.content)-8,paint)}}
            analysis?.get("breaks")?.jsonArray?.forEach {item->val row=item.jsonObject;val i=index(row["bar_open"]!!.jsonPrimitive.content);if(i in first..last)drawIntoCanvas {it.nativeCanvas.drawText(row["kind"]!!.jsonPrimitive.content,px(i),y(candles[i].close)-16,paint)}}
        }
        if("TRENDS" in layers)analysis?.get("trendlines")?.jsonArray?.forEach {item->val r=item.jsonObject;line(r["start"]!!.jsonPrimitive.content,r["first"]!!.jsonPrimitive.content,r["end"]!!.jsonPrimitive.content,r["last"]!!.jsonPrimitive.content,Muted)}
        if("PATTERNS" in layers)analysis?.get("patterns")?.jsonArray?.takeLast(40)?.forEach {item->val row=item.jsonObject;val i=index(row["time"]!!.jsonPrimitive.content);if(i in first..last)drawIntoCanvas {it.nativeCanvas.drawText(row["kind"]!!.jsonPrimitive.content,px(i),y(row["price"]!!.jsonPrimitive.content)+paint.textSize,paint)}}
        annotations?.get("levels")?.jsonArray?.forEach {item->val r=item.jsonObject;val atY=y(r["price"]!!.jsonPrimitive.content);if(atY in 0f..chartBottom){drawLine(Amber,Offset(0f,atY),Offset(right,atY),1f);drawIntoCanvas{it.nativeCanvas.drawText("PLAN "+r["kind"]!!.jsonPrimitive.content,4f,atY-4,paint)}}}
        annotations?.get("trades")?.jsonArray?.forEach {item->val row=item.jsonObject;val at=java.time.Instant.parse(row["time"]!!.jsonPrimitive.content);val i=candles.indexOfFirst {java.time.Instant.parse(it.open_time)<=at&&at<java.time.Instant.parse(it.close_time)};if(i in first..last)drawIntoCanvas {it.nativeCanvas.drawText("PAPER "+row["side"]!!.jsonPrimitive.content,px(i),y(row["price"]!!.jsonPrimitive.content),paint)}}
        annotations?.get("forecast")?.takeIf {it is JsonObject}?.jsonObject?.let {f->
            val reference=f["reference"]!!.jsonPrimitive.content
            // Separate projection inset; future horizon is never relabelled as a historical candle.
            val left=right*.58f;val top=16.dp.toPx();val boxWidth=right*.40f;val boxHeight=70.dp.toPx()
            drawRect(Panel,Offset(left,top),androidx.compose.ui.geometry.Size(boxWidth,boxHeight))
            drawIntoCanvas{it.nativeCanvas.drawText("RECORDED "+f["horizon"]!!.jsonPrimitive.content+" / UNCALIBRATED",left+4,top+paint.textSize,paint)}
            val low=minOf(f["low"]!!.jsonPrimitive.content.toDouble(),reference.toDouble());val high=maxOf(f["high"]!!.jsonPrimitive.content.toDouble(),reference.toDouble());val scale=(high-low).takeIf{it>0}?:1.0
            fun fy(v:String)=(top+boxHeight-6-(v.toDouble()-low)/scale*(boxHeight-26.dp.toPx())).toFloat()
            listOf("low","expected","high").forEach {key->drawLine(Amber,Offset(left+6,fy(reference)),Offset(left+boxWidth-6,fy(f[key]!!.jsonPrimitive.content)),1.5f)}
        }
        if (crosshair in first..last) {
            val x = (crosshair - first + 0.5f) * step
            drawLine(Muted, Offset(x, 0f), Offset(x, chartBottom), 1f)
            drawLine(Muted, Offset(0f, y(active.close)), Offset(right, y(active.close)), 1f)
        }
        drawIntoCanvas {
            it.nativeCanvas.drawText(visible.first().open_time.take(16), 0f, size.height, paint)
        }
    }
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        OutlinedButton(onClick = { crosshair = (crosshair - 1).coerceAtLeast(0) }, enabled = crosshair > 0) { Text("Previous bar") }
        OutlinedButton(onClick = { crosshair = (crosshair + 1).coerceAtMost(candles.lastIndex) }, enabled = crosshair < candles.lastIndex) { Text("Next bar") }
    }
    Note("Pinch to zoom · drag to pan/scale · tap for crosshair. Green: close ≥ open; red: close < open.")
    Note("Source: ${active.source} · received ${active.received_at}. ${if (active.source.contains("synthetic", true) || active.source.contains("fixture", true)) "SYNTHETIC RESEARCH DATA" else "Stored provider observation"}")
}
