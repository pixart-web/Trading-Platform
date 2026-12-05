package pt.pocketalpha.workspace

import android.content.Context
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import androidx.compose.ui.platform.LocalContext
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.repeatOnLifecycle
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import kotlinx.coroutines.*
import kotlinx.serialization.json.*
import pt.pocketalpha.core.Candle
import pt.pocketalpha.feature.*
import java.time.Instant

class MarketObservationBridge(private val context: Context) {
    fun execute(action: String, venue: String, symbol: String, frame: String): JsonObject {
        synchronized(Python::class.java) { if (!Python.isStarted()) Python.start(AndroidPlatform(context)) }
        val request=buildJsonObject {put("action",action);put("venue",venue);put("symbol",symbol);put("timeframe",frame)}
        val result=Python.getInstance().getModule("pocket_alpha.portable.market_observations").callAttr("dispatch",request.toString()).toString()
        require(result.length <= 1_000_000)
        return Json.parseToJsonElement(result).jsonObject.also {
            require(it["venue"]?.jsonPrimitive?.content==venue && it["symbol"]?.jsonPrimitive?.content==symbol)
        }
    }
}
private fun JsonObject?.objectOrNull(key: String) = this?.get(key) as? JsonObject
private fun JsonObject?.text(key: String) = this?.get(key)?.jsonPrimitive?.contentOrNull ?: "—"

@Composable fun MarketObservationWorkspace(recordedForecast: JsonObject? = null) {
    val context=LocalContext.current
    val uri=androidx.compose.ui.platform.LocalUriHandler.current
    val lifecycle=LocalLifecycleOwner.current.lifecycle
    val bridge=remember {MarketObservationBridge(context.applicationContext)}
    var venue by remember {mutableStateOf("coinbase")}
    var base by remember {mutableStateOf("BTC")}
    var frame by remember {mutableStateOf("1h")}
    var live by remember {mutableStateOf(false)}
    var revision by remember {mutableIntStateOf(0)}
    var busy by remember {mutableStateOf(false)}
    var snapshot by remember {mutableStateOf<JsonObject?>(null)}
    var overview by remember {mutableStateOf<JsonObject?>(null)}
    var history by remember {mutableStateOf<JsonObject?>(null)}
    var references by remember {mutableStateOf<JsonObject?>(null)}
    var news by remember {mutableStateOf<JsonObject?>(null)}
    var error by remember {mutableStateOf<String?>(null)}
    var now by remember {mutableStateOf(Instant.now())}
    val symbol="$base-${if(venue=="coinbase") "EUR" else "USDT"}"
    LaunchedEffect(Unit) {while(isActive) {delay(1000);now=Instant.now()}}
    LaunchedEffect(venue,symbol,frame,revision,live) {
        snapshot=null;overview=null;history=null;error=null
        lifecycle.repeatOnLifecycle(Lifecycle.State.RESUMED) {
            var first=true
            do {
                busy=true
                try {
                    snapshot=withContext(Dispatchers.IO) {bridge.execute("snapshot",venue,symbol,frame)}
                    history=withContext(Dispatchers.IO) {bridge.execute("chart",venue,symbol,frame)}
                    overview=withContext(Dispatchers.IO) {bridge.execute("overview",venue,symbol,frame)}
                    if(first) {
                        references=withContext(Dispatchers.IO) {bridge.execute("reference",venue,symbol,frame)}
                        news=withContext(Dispatchers.IO) {bridge.execute("news",venue,symbol,frame)}
                    }
                } catch(cancelled: CancellationException) {throw cancelled}
                catch(failure: Exception) {error="Market source unavailable; no substitute observations"}
                finally {busy=false}
                first=false
                if(live) delay(10000)
            } while(live && isActive)
        }
    }
    val stats=snapshot.objectOrNull("stats")
    val book=snapshot.objectOrNull("book")
    val candles=remember(history) {runCatching {history.objectOrNull("history")?.get("candles")?.jsonArray?.map {Json {ignoreUnknownKeys=true}.decodeFromJsonElement<Candle>(it)} ?: emptyList()}.getOrDefault(emptyList())}
    Column(verticalArrangement=Arrangement.spacedBy(12.dp)) {
        Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.SpaceBetween) {
            Column {Text("Market Intelligence",style=MaterialTheme.typography.titleLarge);Note("Spot observations · read-only · ${if(live) "10s between checks" else "auto-refresh paused"}")}
            TextButton(onClick={revision++},enabled=!busy) {Text("Refresh observations")}
        }
        Row(Modifier.horizontalScroll(rememberScrollState()),horizontalArrangement=Arrangement.spacedBy(8.dp)) {
            listOf("coinbase","binance","kucoin").forEach {v-> FilterChip(selected=venue==v,onClick={venue=v},label={Text(v.replaceFirstChar{it.uppercase()})})}
            listOf("BTC","ETH","SOL","XRP","ADA","AVAX").forEach {b-> FilterChip(selected=base==b,onClick={base=b},label={Text(b)})}
        }
        Row(verticalAlignment=androidx.compose.ui.Alignment.CenterVertically) {Switch(checked=live,onCheckedChange={live=it});Text("Auto-refresh observations",modifier=Modifier.padding(start=8.dp));Spacer(Modifier.weight(1f));Text(symbol,color=Accent,fontFamily=FontFamily.Monospace)}
        if(busy) LinearProgressIndicator(Modifier.fillMaxWidth())
        error?.let {Note(it,true)}
        val receipt=book.text("received_at")
        val age=runCatching {java.time.Duration.between(Instant.parse(receipt),now).seconds.coerceAtLeast(0)}.getOrNull()
        Note(if(age==null) "Order book unavailable / awaiting source" else "Book received ${age}s ago${if(age>30) " · STALE" else ""} · $venue public snapshot",age==null || age>30)
        Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.spacedBy(10.dp)) {
            PocketCard("$symbol / LAST",Modifier.weight(1f)) {Text(snapshot.objectOrNull("ticker").text("last"),fontFamily=FontFamily.Monospace,style=MaterialTheme.typography.titleLarge);Note("Trade time ${snapshot.objectOrNull("ticker").text("event_at")}")}
            PocketCard("ROLLING 24H",Modifier.weight(1f)) {Text("${stats.text("change_pct")}%",fontFamily=FontFamily.Monospace,style=MaterialTheme.typography.titleLarge);Note("Volume ${stats.text("volume_base")} $base")}
        }
        val chartPanel: @Composable (Modifier) -> Unit = { panelModifier -> PocketCard("Price & volume / $symbol",panelModifier) {
            Row(horizontalArrangement=Arrangement.spacedBy(6.dp)) {listOf("1m","5m","15m","1h","1d").forEach {f->FilterChip(selected=frame==f,onClick={frame=f},label={Text(f)})}}
            if(candles.isEmpty()) Note("History unavailable or loading; no synthetic candles")
            else AdvancedChart(candles,history.objectOrNull("chart"),recordedForecast?.takeIf {it["market_id"]?.jsonPrimitive?.content==symbol && venue=="coinbase"})
            Note("${candles.size} closed bars · ${history.objectOrNull("history").text("missing_intervals")} missing intervals; no filling · received ${history.objectOrNull("history").text("received_at")}")
        } }
        val bookPanel: @Composable (Modifier) -> Unit = { panelModifier -> PocketCard("Order book / top20 snapshot",panelModifier) {
            Text("Bid ${book.text("bid")}     Ask ${book.text("ask")}     Spread ${book.text("spread_bps")} bps",fontFamily=FontFamily.Monospace)
            if(book==null) Note("Depth unavailable. No continuous reconstructed book is claimed.")
            else {
                Row {Text("PRICE",Modifier.weight(1f),color=Muted);Text("SIZE $base",Modifier.weight(1f),color=Muted);Text("SIDE",Modifier.weight(.5f),color=Muted)}
                listOf("asks","bids").forEach {side->book[side]?.jsonArray?.take(5)?.forEach {level->val row=level.jsonObject
                    Row {Text(row.text("price"),Modifier.weight(1f),color=if(side=="asks") Negative else Accent,fontFamily=FontFamily.Monospace);Text(row.text("quantity"),Modifier.weight(1f),fontFamily=FontFamily.Monospace);Text(side.uppercase(),Modifier.weight(.5f),color=Muted)}
                }}
                Note("Displayed20-level bid value ${book.text("bids_notional")} / ask ${book.text("asks_notional")} ${if(venue=="coinbase") "EUR" else "USDT"}; not total market liquidity")
            }
        } }
        BoxWithConstraints(Modifier.fillMaxWidth()) {
            if(maxWidth >= 800.dp) Row(horizontalArrangement=Arrangement.spacedBy(12.dp)) {chartPanel(Modifier.weight(1.7f));bookPanel(Modifier.weight(1f))}
            else Column(verticalArrangement=Arrangement.spacedBy(12.dp)) {chartPanel(Modifier);bookPanel(Modifier)}
        }
        PocketCard("Market pulse / selected venue") {
            listOf("BTC","ETH","SOL","XRP","ADA","AVAX").chunked(3).forEach {group->Row(horizontalArrangement=Arrangement.spacedBy(8.dp)) {group.forEach {asset->val row=overview.objectOrNull(asset);OutlinedButton(onClick={base=asset},modifier=Modifier.weight(1f)) {Column {Text(asset);Text("${row.text("change_pct")}%",fontFamily=FontFamily.Monospace,style=MaterialTheme.typography.labelSmall)}}}}}
            Note("24h source-reported changes; equal-size tiles, not market-cap weights. EUR and USDT are not combined.")
        }
        PocketCard("FX reference / ECB daily") {
            val reference=references.objectOrNull("reference")
            reference?.get("rates")?.jsonArray?.filter {it.jsonObject.text("currency") in setOf("USD","GBP","JPY","CHF") }?.forEach {rate->val row=rate.jsonObject;Text("EUR / ${row.text("currency")}     ${row.text("per_eur")}",fontFamily=FontFamily.Monospace)}
            Note("Fixing ${reference.text("fixing_date")} · units per EUR · information only, not a tradable FX quote")
        }
        PocketCard("Official releases / Federal Reserve") {
            val items=news.objectOrNull("news")?.get("items")?.jsonArray
            if(items.isNullOrEmpty()) Note("Official source unavailable or loading")
            items?.take(4)?.forEach {item->val row=item.jsonObject;TextButton(onClick={uri.openUri(row.text("url"))}) {Text("${row.text("published_at").take(10)} / ${row.text("title")}")}}
            Note("Official Fed releases only; not global news, inferred sentiment or earnings calendar")
        }
        PocketCard("Data coverage / MI-1") {
            Note("Venue selection affects research only. PAPER retains its existing Coinbase EUR feed and independent risk controls.")
            Note("Crypto: Coinbase EUR, Binance and KuCoin USDT public REST snapshots and closed history. Forex: ECB daily reference only. Existing SEC fundamentals/13F and derivative context remain separate from market-feed coverage.")
            Note("Stocks, ETFs, indices, commodities, futures and options: qualified provider feed required. XTB discontinued its API on14 March2025. No global real-time feed or order approval is claimed.",true)
            TextButton(onClick={uri.openUri("https://twelvedata.com/docs")}) {Text("Multi-asset data alternative / Twelve Data")}
        }
    }
}
