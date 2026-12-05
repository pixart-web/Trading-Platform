package pt.pocketalpha.workspace

import android.content.Context
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.unit.dp
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import kotlinx.coroutines.*
import kotlinx.serialization.json.*
import pt.pocketalpha.feature.*

class InstitutionalBridge(private val context: Context, private val databasePath: java.io.File = java.io.File(context.filesDir,"institutional-research-v1.sqlite")) {
    fun execute(request: JsonObject): JsonObject {
        synchronized(Python::class.java) { if (!Python.isStarted()) Python.start(AndroidPlatform(context)) }
        val result = Python.getInstance().getModule("pocket_alpha.portable.institutional_feed").callAttr("dispatch",
            databasePath.absolutePath,request.toString()).toString()
        require(result.length <= 1_000_000) { "Research response budget exceeded" }
        return Json.parseToJsonElement(result).jsonObject
    }
}

@Composable fun InstitutionalWorkspace() {
    val context=LocalContext.current
    val uri=LocalUriHandler.current
    val scope=rememberCoroutineScope()
    val bridge=remember { InstitutionalBridge(context.applicationContext) }
    var cik by remember { mutableStateOf("1067983") }
    var name by remember { mutableStateOf("Berkshire Hathaway") }
    var state by remember { mutableStateOf<JsonObject?>(null) }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    var agent by remember { mutableStateOf("") }
    var accession by remember { mutableStateOf("") }
    var filed by remember { mutableStateOf("") }
    var cover by remember { mutableStateOf("") }
    var table by remember { mutableStateOf("") }
    var importingCover by remember { mutableStateOf(true) }
    fun load(action: String="state", offset: Int=0) {
        if (busy) return
        val request=buildJsonObject { put("action",action);put("cik",cik);put("name",name);put("user_agent",agent);put("accession",accession);put("filed_date",filed);put("cover_xml",cover);put("holdings_xml",table);put("offset",offset) }
        busy=true;error=null
        scope.launch {
            try { state=withContext(Dispatchers.IO) { bridge.execute(request) } }
            catch (cancelled: CancellationException) { throw cancelled }
            catch (failure: Exception) { error=failure.message ?: "Institutional research unavailable" }
            finally { busy=false }
        }
    }
    LaunchedEffect(Unit) { load() }
    val pick=rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { selected ->
        if (selected != null) scope.launch {
            try {
                val limit=if(importingCover) 200000 else 4000000
                val text=withContext(Dispatchers.IO) { requireNotNull(context.contentResolver.openInputStream(selected)).use { input ->
                    val out=java.io.ByteArrayOutputStream(); val buffer=ByteArray(8192)
                    while(true) { val n=input.read(buffer);if(n<0)break;require(out.size()+n<=limit) { "XML import exceeds document budget" };out.write(buffer,0,n) };out.toString("UTF-8")
                } }
                if(importingCover) cover=text else table=text
            } catch(cancelled: CancellationException) { throw cancelled }
            catch(failure: Exception) { error=failure.message }
        }
    }
    Column(verticalArrangement=Arrangement.spacedBy(16.dp)) {
        PocketCard("Institutional investors") {
            Note("Follow publicly disclosed portfolios. SEC 13F is historical, quarterly and can arrive 45 days after quarter-end; it is not a complete current portfolio or total AUM.")
            if(busy) LinearProgressIndicator(Modifier.fillMaxWidth())
            error?.let { Note(it,true) }
            val follows=state?.get("follows")?.jsonArray ?: JsonArray(emptyList())
            if(follows.isNotEmpty()) { Text("Your following",style=MaterialTheme.typography.titleSmall)
                follows.forEach { row -> val v=row.jsonObject;TextButton(enabled=!busy,onClick={cik=v.getValue("cik").jsonPrimitive.content;name=v.getValue("name").jsonPrimitive.content;state=null;load()}) { Text(v.getValue("name").jsonPrimitive.content) } }
            }
            Text("Manager directory",style=MaterialTheme.typography.titleSmall)
            (state?.get("catalog")?.jsonArray ?: Json.parseToJsonElement("""[{"cik":"1067983","name":"Berkshire Hathaway"},{"cik":"1350694","name":"Bridgewater Associates"},{"cik":"102909","name":"The Vanguard Group"},{"cik":"1364742","name":"BlackRock"}]""").jsonArray).forEach { row -> val v=row.jsonObject
                OutlinedButton(enabled=!busy,onClick={cik=v.getValue("cik").jsonPrimitive.content;name=v.getValue("name").jsonPrimitive.content;state=null;load()}) { Text(v.getValue("name").jsonPrimitive.content) }
            }
            OutlinedTextField(cik,{cik=it;state=null},label={Text("Manager CIK")},enabled=!busy,singleLine=true)
            OutlinedTextField(name,{name=it},label={Text("Display name")},enabled=!busy,singleLine=true)
            Button(enabled=!busy,onClick={load()}) { Text("Open manager") }
            val following=follows.any { it.jsonObject["cik"]?.jsonPrimitive?.content == cik.trimStart('0') }
            OutlinedButton(enabled=!busy && state!=null,onClick={load(if(following) "unfollow" else "follow")}) { Text(if(following) "Following · Unfollow" else "Follow manager") }
            TextButton(onClick={ if(cik.matches(Regex("[0-9]{1,10}"))) uri.openUri("https://www.sec.gov/edgar/browse/?CIK=$cik") }) { Text("Open official SEC filings") }
        }
        val latest=state?.get("latest")?.takeIf { it !is JsonNull }?.jsonObject
        PocketCard(latest?.get("manager")?.jsonPrimitive?.content ?: "Disclosed holdings") {
            if(latest==null) Note("No report imported. Follow a manager and retrieve its latest complete 13F, or import the official cover and information-table XML below.")
            else {
                Text("USD ${latest.getValue("reported_value_usd").jsonPrimitive.content}",style=MaterialTheme.typography.headlineSmall)
                Note("Reported securities value · not total AUM. Period ${latest.getValue("period_end").jsonPrimitive.content}; filed ${latest.getValue("filed_date").jsonPrimitive.content}.")
                Note("${latest.getValue("row_count")} disclosed positions · top 10 ${latest.getValue("top10_pct").jsonPrimitive.content}%")
                Note("Origin ${latest.getValue("origin").jsonPrimitive.content} · received ${latest.getValue("received_at").jsonPrimitive.content}. Manual imports are not independently verified.")
                TextButton(onClick={uri.openUri(latest.getValue("source_url").jsonPrimitive.content)}) { Text("Original SEC filing") }
                latest.getValue("rows").jsonArray.forEach { item -> val row=item.jsonObject
                    Column(Modifier.fillMaxWidth()) {
                        Text(row.getValue("issuer").jsonPrimitive.content,style=MaterialTheme.typography.titleSmall)
                        Note("${row.getValue("security_class").jsonPrimitive.content} · CUSIP ${row.getValue("cusip").jsonPrimitive.content} ${row.getValue("put_call").jsonPrimitive.content}")
                        Text("${row.getValue("quantity").jsonPrimitive.content} ${row.getValue("quantity_type").jsonPrimitive.content} · USD ${row.getValue("value_usd").jsonPrimitive.content} · ${row.getValue("weight_pct").jsonPrimitive.content}%")
                    }; HorizontalDivider(color=Border)
                }
                val offset=state?.get("offset")?.jsonPrimitive?.int ?: 0
                Row(horizontalArrangement=Arrangement.spacedBy(12.dp)) {
                    TextButton(enabled=!busy && offset>0,onClick={load(offset=offset-100)}) { Text("Previous") }
                    TextButton(enabled=!busy && offset+100<latest.getValue("row_count").jsonPrimitive.int,onClick={load(offset=offset+100)}) { Text("Next 100") }
                }
                state?.get("reports")?.jsonArray?.forEach { item -> val row=item.jsonObject;Note("History: ${row.getValue("period_end").jsonPrimitive.content} · ${row.getValue("accession").jsonPrimitive.content}") }
            }
            Note("No inferred trades, current prices or returns. Manager disclosures can span multiple funds; short/cash/global exposures may be absent.")
        }
        state?.get("comparison")?.takeIf { it !is JsonNull }?.jsonObject?.let { comparison ->
            PocketCard("Reported quantity changes") {
                Note("${comparison.getValue("period_from").jsonPrimitive.content} → ${comparison.getValue("period_to").jsonPrimitive.content}")
                Note(comparison.getValue("limitation").jsonPrimitive.content)
                comparison.getValue("changes").jsonArray.forEach { item -> val row=item.jsonObject
                    Text(row.getValue("issuer").jsonPrimitive.content,style=MaterialTheme.typography.titleSmall)
                    Note("${row.getValue("status").jsonPrimitive.content} · ${row.getValue("cusip").jsonPrimitive.content}")
                    Text("${row.getValue("before").jsonPrimitive.content} → ${row.getValue("after").jsonPrimitive.content} ${row.getValue("quantity_type").jsonPrimitive.content}")
                }
            }
        }
        PocketCard("Update / import a disclosure") {
            OutlinedTextField(agent,{agent=it},label={Text("SEC operator / contact User-Agent")},enabled=!busy,modifier=Modifier.fillMaxWidth())
            Button(enabled=!busy && agent.contains("@"),onClick={load("refresh")}) { Text("Retrieve latest complete 13F") }
            Note("Contact identification is sent only to SEC for this explicit request. No background polling. Saved reports are preserved on access denial.")
            OutlinedTextField(accession,{accession=it},label={Text("Accession: 0000000000-26-000000")},enabled=!busy,modifier=Modifier.fillMaxWidth())
            OutlinedTextField(filed,{filed=it},label={Text("Filed date: YYYY-MM-DD")},enabled=!busy)
            OutlinedButton(enabled=!busy,onClick={importingCover=true;pick.launch(arrayOf("text/xml","application/xml","application/octet-stream"))}) { Text(if(cover.isEmpty()) "Choose cover XML" else "Cover XML selected") }
            OutlinedButton(enabled=!busy,onClick={importingCover=false;pick.launch(arrayOf("text/xml","application/xml","application/octet-stream"))}) { Text(if(table.isEmpty()) "Choose holdings XML" else "Holdings XML selected") }
            Button(enabled=!busy && cover.isNotEmpty() && table.isNotEmpty(),onClick={load("import")}) { Text("Validate and import disclosure") }
            Note("Institutional research/follows are stored separately and are not included in encrypted PAPER backups or synced to other devices.")
        }
    }
}
