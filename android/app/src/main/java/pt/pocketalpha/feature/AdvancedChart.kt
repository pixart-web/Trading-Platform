package pt.pocketalpha.feature

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.ui.platform.LocalContext
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.*
import kotlinx.serialization.json.*
import com.chaquo.python.Python
import pt.pocketalpha.core.Candle
import java.time.Instant

@Composable fun AdvancedChart(candles: List<Candle>, analysis: JsonObject?, recordedForecast: JsonObject? = null) {
    val identity=candles.firstOrNull()?.let {it.market_id+it.source} ?: ""
    var layers by remember(identity) {mutableStateOf(setOf("SMA","EMA","RSI","STRUCTURE"))}
    var annotations by remember(identity) {mutableStateOf<JsonObject?>(null)}
    var error by remember(identity) {mutableStateOf<String?>(null)}
    var expanded by remember {mutableStateOf(false)}
    var entry by remember(identity) {mutableStateOf("")};var exit by remember(identity) {mutableStateOf("")}
    var stop by remember(identity) {mutableStateOf("")};var target by remember(identity) {mutableStateOf("")}
    val scope=rememberCoroutineScope()
    val context=LocalContext.current
    var imported by remember(identity) {mutableStateOf<JsonObject?>(null)}
    val pick=rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) {uri->if(uri!=null)scope.launch {
        try { val text=withContext(Dispatchers.IO) {requireNotNull(context.contentResolver.openInputStream(uri)).use {input->val out=java.io.ByteArrayOutputStream();val buffer=ByteArray(8192);while(true){val n=input.read(buffer);if(n<0)break;require(out.size()+n<=2_000_000);out.write(buffer,0,n)};out.toString("UTF-8")}};val value=Json.parseToJsonElement(text).jsonObject;imported=if("forecast" in value||"fills" in value)value else buildJsonObject {put("forecast",value)};error=null }
        catch(cancelled:CancellationException){throw cancelled}
        catch(failure:Exception){error="Invalid or oversized chart record JSON"}
    }}
    val export=rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/json")) {uri->if(uri!=null&&recordedForecast!=null)scope.launch {
        try {withContext(Dispatchers.IO){requireNotNull(context.contentResolver.openOutputStream(uri)).use {it.write(buildJsonObject {put("forecast",recordedForecast)}.toString().toByteArray())}}}catch(cancelled:CancellationException){throw cancelled}catch(failure:Exception){error="Recorded forecast export unavailable"}
    }}
    val matching=analysis?.takeIf {it["market_id"]?.jsonPrimitive?.content==candles.firstOrNull()?.market_id && it["source"]?.jsonPrimitive?.content==candles.firstOrNull()?.source && it["input_count"]?.jsonPrimitive?.int==candles.size && it["timeframe"]?.jsonPrimitive?.content==candles.firstOrNull()?.timeframe}
    Row(Modifier.horizontalScroll(rememberScrollState()),horizontalArrangement=Arrangement.spacedBy(4.dp)) {
        listOf("SMA","EMA","BOLLINGER","RSI","MACD","ATR","STRUCTURE","TRENDS","PATTERNS").forEach {kind->FilterChip(selected=kind in layers,onClick={layers=if(kind in layers) layers-kind else layers+kind},label={Text(kind,style=MaterialTheme.typography.labelSmall)})}
    }
    if(matching==null) Note("Advanced analytics unavailable / missing or gapped history",true)
    FinancialChart(candles,Modifier.height((340+90*layers.count {it in setOf("RSI","MACD","ATR")}).dp),matching,layers,annotations)
    matching?.let {data->
        Text("Structure ${data["state"]?.jsonPrimitive?.content} · ${data["reason"]?.jsonPrimitive?.content}",style=MaterialTheme.typography.bodySmall)
        Note("Historical reconstruction · available ${data["available_at"]?.jsonPrimitive?.content}; pivots shown at confirmation, not original occurrence")
        data["multi_timeframe"]?.jsonObject?.let {mtf->Text("H1 / D1: ${mtf["agreement"]?.jsonPrimitive?.content}");mtf["frames"]?.jsonArray?.forEach {frame->val row=frame.jsonObject;Note("${row["timeframe"]?.jsonPrimitive?.content}: ${row["state"]?.jsonPrimitive?.content} / close ${row["last_close"]?.jsonPrimitive?.contentOrNull ?: "unavailable"}")}}
        data["indicators"]?.jsonArray?.forEach {item->val row=item.jsonObject;val last=row["points"]?.jsonArray?.lastOrNull()?.jsonObject;val summary=last?.get("features")?.jsonArray?.joinToString(" / ") {f->val v=f.jsonObject;"${v["name"]?.jsonPrimitive?.content}: ${v["value"]?.jsonPrimitive?.contentOrNull ?: v["status"]?.jsonPrimitive?.content}"};Text("${row["kind"]?.jsonPrimitive?.content} · $summary",style=MaterialTheme.typography.labelSmall)}
    }
    TextButton(onClick={expanded=!expanded}) {Text("Recorded forecast / manual entry, exit, SL, TP")}
    if(expanded) {
        Note("Manual drawings only; no orders or fills. Recorded forecast needs matching Coinbase market and immutable hash.")
        Row(horizontalArrangement=Arrangement.spacedBy(8.dp)) {OutlinedTextField(entry,{entry=it},label={Text("Plan ENTRY")},modifier=Modifier.weight(1f));OutlinedTextField(exit,{exit=it},label={Text("Plan EXIT")},modifier=Modifier.weight(1f))}
        Row(horizontalArrangement=Arrangement.spacedBy(8.dp)) {OutlinedTextField(stop,{stop=it},label={Text("Plan STOP LOSS")},modifier=Modifier.weight(1f));OutlinedTextField(target,{target=it},label={Text("Plan TAKE PROFIT")},modifier=Modifier.weight(1f))}
        fun project(includeRecord: Boolean) {
            scope.launch {
                try {
                    val request=buildJsonObject {put("market_id",candles.first().market_id);put("source",candles.first().source);put("as_of",Instant.now().toString());put("plan",buildJsonObject {mapOf("ENTRY" to entry,"EXIT" to exit,"STOP_LOSS" to stop,"TAKE_PROFIT" to target).filterValues{it.isNotBlank()}.forEach {(key,value)->put(key,value)}});if(includeRecord){(if(imported!=null) imported?.get("forecast") as? JsonObject else recordedForecast)?.let {put("forecast",it)};imported?.get("fills")?.let {put("fills",it)}}}
                    annotations=withContext(Dispatchers.IO) {Json.parseToJsonElement(Python.getInstance().getModule("pocket_alpha.portable.charting").callAttr("annotation_projection",request.toString()).toString()).jsonObject};error=null
                } catch(cancelled: CancellationException) {throw cancelled}
                catch(failure: Exception) {annotations=null;error="Invalid or mismatched record/plan; no substitute projection"}
            }
        }
        Row {TextButton(onClick={project(false)}) {Text("Apply plan drawings")};TextButton(onClick={project(true)},enabled=recordedForecast!=null||imported!=null) {Text("Project recorded forecast")};TextButton(onClick={annotations=null}) {Text("Clear")}}
        Row {TextButton(onClick={pick.launch(arrayOf("application/json","text/plain"))}){Text("Import chart record JSON")};TextButton(onClick={export.launch("PocketAlpha-recorded-chart.json")},enabled=recordedForecast!=null){Text("Export recorded forecast")}}
        if(recordedForecast==null&&imported==null)Note("No matching recorded forecast. No prediction generated from chart history.")
        error?.let {Note(it,true)}
    }
    annotations?.get("forecast")?.takeIf {it is JsonObject}?.jsonObject?.let {f->Note("Recorded ${f["horizon"]?.jsonPrimitive?.content} forecast · UNCALIBRATED · expires ${f["expires_at"]?.jsonPrimitive?.content}; model bounds, not validated confidence")}
}
