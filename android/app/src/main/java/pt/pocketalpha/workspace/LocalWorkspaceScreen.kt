package pt.pocketalpha.workspace

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.horizontalScroll
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalWindowInfo
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import kotlinx.coroutines.launch
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.*
import java.time.Instant
import pt.pocketalpha.local.*
import pt.pocketalpha.feature.*

@Composable fun LocalWorkspaceScreen(onServerClient: () -> Unit, vm: LocalWorkspaceModel = hiltViewModel()) {
    val markets by vm.markets.collectAsStateWithLifecycle()
    val selected by vm.selected.collectAsStateWithLifecycle()
    val candles by vm.candles.collectAsStateWithLifecycle()
    val lockedAccounts by vm.lockedAccounts.collectAsStateWithLifecycle()
    val accounts by vm.accounts.collectAsStateWithLifecycle()
    val account by vm.account.collectAsStateWithLifecycle()
    val history by vm.history.collectAsStateWithLifecycle()
    val research by vm.research.collectAsStateWithLifecycle()
    val session by PaperSessionService.status.collectAsStateWithLifecycle()
    val error by vm.error.collectAsStateWithLifecycle()
    val networkBusy by vm.networkBusy.collectAsStateWithLifecycle()
    val busy by vm.busy.collectAsStateWithLifecycle()
    val connected by vm.connected.collectAsStateWithLifecycle()
    var page by rememberSaveable { mutableStateOf("Overview") }
    BackHandler(enabled = page != "Overview") { page = "Overview" }
    var capital by rememberSaveable { mutableStateOf("1000") }
    var quantity by rememberSaveable { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var backupMessage by remember { mutableStateOf<String?>(null) }
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var requestedManual by remember { mutableStateOf<String?>(null) }
    fun beginAutomatic() {
        account?.id?.let { id -> context.startForegroundService(android.content.Intent(context,PaperSessionService::class.java).putExtra("account",id)) }
    }
    val notificationPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { allowed ->
        if (allowed) { requestedManual?.let { vm.order(it,quantity) } ?: beginAutomatic(); requestedManual=null } else backupMessage = "Notification permission is required for a visible automatic session"
    }

    val lifecycle = LocalLifecycleOwner.current.lifecycle
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_STOP) vm.interrupted() }
        lifecycle.addObserver(observer); onDispose { lifecycle.removeObserver(observer) }
    }
    val export = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/octet-stream")) { uri ->
        if (uri != null) scope.launch {
            try { val bytes = vm.export(password); withContext(Dispatchers.IO) { requireNotNull(context.contentResolver.openOutputStream(uri)).use { it.write(bytes) } }; backupMessage = "Encrypted backup written" }
            catch (failure: Exception) { backupMessage = failure.message }; password = ""
        }
    }
    val restore = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) scope.launch {
            try {
                val bytes = withContext(Dispatchers.IO) { requireNotNull(context.contentResolver.openInputStream(uri)).use { input ->
                    val out = java.io.ByteArrayOutputStream(); val buffer = ByteArray(8192)
                    while (true) { val n = input.read(buffer); if (n < 0) break; require(out.size() + n <= 64 * 1024 * 1024 + 48); out.write(buffer,0,n) }; out.toByteArray()
                } }
                vm.restore(bytes, password)
            } catch (failure: Exception) { backupMessage = failure.message }; password = ""
        }
    }
    val wide = with(LocalDensity.current) { LocalWindowInfo.current.containerSize.width.toDp() >= 840.dp }
    Surface(Modifier.fillMaxSize(), color = Base, contentColor = MaterialTheme.colorScheme.onBackground) {
    Row(Modifier.fillMaxSize()) {
        if (wide) Surface(Modifier.width(212.dp).fillMaxHeight(), color = androidx.compose.ui.graphics.Color(0xFF0E151F), contentColor=androidx.compose.ui.graphics.Color.White) { Column(Modifier.padding(16.dp)) {
            PocketBrand()
            Text("PRIVATE / PAPER ONLY", style=MaterialTheme.typography.labelSmall, color = Muted, modifier = Modifier.padding(vertical = 16.dp))
            listOf("Overview", "Analyze", "Portfolio", "Institutions", "Paper Trading", "History", "Backup & Settings").forEach { item ->
                NavigationDrawerItem(modifier=Modifier.height(42.dp), shape=androidx.compose.foundation.shape.RoundedCornerShape(6.dp), label = { Text(item,style=MaterialTheme.typography.bodyMedium) }, selected = page == item, onClick = { page = item }, colors=NavigationDrawerItemDefaults.colors(selectedContainerColor=androidx.compose.ui.graphics.Color(0xFF18322F),unselectedContainerColor=androidx.compose.ui.graphics.Color.Transparent,selectedTextColor=androidx.compose.ui.graphics.Color.White,unselectedTextColor=androidx.compose.ui.graphics.Color(0xFFC5D1DB)))
            }
        } }
        LazyVerticalGrid(columns = GridCells.Adaptive(440.dp), modifier = Modifier.weight(1f).fillMaxHeight().testTag("local-workspace-grid"), contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            item(key="workspace-header",span = { GridItemSpan(maxLineSpan) }) { Column(verticalArrangement=Arrangement.spacedBy(4.dp)) {
                Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.SpaceBetween) {Text(if(page == "Institutions") "Institutional investors" else if(page == "Portfolio") "Your investment portfolio" else "Market overview", style = MaterialTheme.typography.titleLarge);if(wide) Text(androidx.compose.ui.res.stringResource(pt.pocketalpha.R.string.app_name),style=MaterialTheme.typography.labelSmall,color=Accent)}
                Text("Local workspace",style=MaterialTheme.typography.bodySmall,color=Muted)
                if(!wide) Text(androidx.compose.ui.res.stringResource(pt.pocketalpha.R.string.app_name),style=MaterialTheme.typography.labelSmall,color=Accent)
                Text("Private tablet storage · no Pocket Alpha server · real-money execution disabled",style=MaterialTheme.typography.bodySmall,color=Muted)
            } }
            if (!wide) item(span = { GridItemSpan(maxLineSpan) }) { androidx.compose.foundation.rememberScrollState().let { scroll -> Row(Modifier.fillMaxWidth().then(Modifier.horizontalScroll(scroll))) { listOf("Overview", "Analyze", "Portfolio", "Institutions", "Paper Trading", "History", "Backup & Settings").forEach { title -> TextButton(onClick = { page = title }) { Text(title) } } } } }
            if (busy || networkBusy) item { LinearProgressIndicator(Modifier.fillMaxWidth()) }
            if (lockedAccounts > 0) item { Note("$lockedAccounts experiments cannot be decrypted. They were preserved; restore a portable backup as a new experiment.", true) }
            error?.let { item { Note(it, true) } }
            if (page == "Overview") item(key="market-observations",span = { GridItemSpan(maxLineSpan) }) { MarketObservationWorkspace(research.asReversed().mapNotNull { (_,text) -> runCatching { Json.parseToJsonElement(text).jsonObject["forecast"] as? JsonObject }.getOrNull() }.firstOrNull {it["status"]?.jsonPrimitive?.content=="AVAILABLE"}) }
            if (page == "Institutions") item(span = { GridItemSpan(maxLineSpan) }) { InstitutionalWorkspace() }
            if (page != "Institutions") item(span = { GridItemSpan(maxLineSpan) }) { PocketCard("Public market · $selected / PAPER input") {
                Text(if (connected) "Provider response verified" else "Disconnected / cached observations only", color = if(connected) Accent else Amber)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    markets.filter { it.id in setOf("BTC-EUR", "ETH-EUR", selected) }.forEach { market -> OutlinedButton(onClick = { vm.select(market.id) }, enabled = !busy && !networkBusy && !session.active) { Text(market.id) } }
                    TextButton(onClick = { vm.refresh() }, enabled = !busy && !networkBusy && !session.active) { Text("Refresh public data") }
                }
                Text("${markets.size} discovered EUR spot products · H1 closed candles · Coinbase Exchange", color = Muted)
                candles.lastOrNull()?.let { last ->
                    Text("${last.close} EUR", style = MaterialTheme.typography.headlineSmall)
                    Note("Last close ${last.close_time} · received ${last.received_at}")
                    Note("Age ${java.time.Duration.between(Instant.parse(last.close_time), Instant.now()).seconds.coerceAtLeast(0)} seconds; historical bar proxy, not a live bid/ask")
                }
            } }
            if (page == "Overview" || page == "Analyze") {
                if (candles.isNotEmpty()) item { PocketCard("Price & volume · actual stored observations") { FinancialChart(candles, Modifier.height(380.dp)) } }
                item { PocketCard("Validated local analysis") {
                    val historyValues = candles.takeLast(200).map { CausalClose(it.close,it.close_time,it.received_at) }
                    listOf("SMA", "EMA").forEach { kind ->
                        val result = remember(candles,kind) { runCatching { LocalIndicators.calculate(historyValues,20,kind,Instant.now().toString()).lastOrNull() }.getOrNull() }
                        Text("$kind 20 · ${result?.value?.let { pt.pocketalpha.core.axisPriceLabel(it) } ?: result?.reason ?: "Unavailable"}")
                    }
                    Note("SMA/EMA use recorded H1 closes. Experimental forecasts and explained trend decisions appear in the PAPER journal; model probabilities remain uncalibrated.")
                } }
                item { PocketCard("Latest recorded PAPER forecast") {
                    val latest = remember(research) { research.asReversed().mapNotNull { (_,text) ->
                        runCatching { Json.parseToJsonElement(text) as? JsonObject }.getOrNull()
                    }.firstOrNull { it["kind"]?.jsonPrimitive?.content == "DECISION" && it["forecast"] is JsonObject } }
                    if (latest == null) Note("No forecast recorded for the selected experiment. Create a 0.2 account and explicitly start experimental PAPER.")
                    else {
                        val forecast = latest.getValue("forecast").jsonObject
                        val review = latest["review"] as? JsonObject
                        Text("${review?.get("action")?.jsonPrimitive?.content ?: "Unavailable"} · ${review?.get("reason")?.jsonPrimitive?.content ?: "Missing evidence"}")
                        Note("${forecast["generated_at"]?.jsonPrimitive?.content} · ${forecast["market_id"]?.jsonPrimitive?.content} · ${forecast["horizon"]?.jsonPrimitive?.content}")
                        Text("Expected return: ${forecast["expected_return"]?.jsonPrimitive?.content ?: "Unavailable"}")
                        Note("Trend fraction: ${review?.get("trend")?.jsonPrimitive?.contentOrNull ?: "Unavailable"}; entry thresholds: trend >= 0.001 and expected return >= 0.001, followed by modeled-cost and risk checks.")
                        Note("${forecast["status"]?.jsonPrimitive?.content} · ${forecast["reason"]?.jsonPrimitive?.contentOrNull ?: "UNCALIBRATED research model"}")
                    }
                    Note("Forecasts are generated before their outcomes. Probabilities are Gaussian model assumptions, explicitly uncalibrated. No validated profitability or live authorization is claimed.")
                } }
            }
            if (page == "Portfolio") item(span = { GridItemSpan(maxLineSpan) }) { PocketCard("Portfolio overview · isolated PAPER experiments") {
                Note("Virtual EUR only. Each experiment has its own capital and policy; accounts are not combined or converted.")
                accounts.forEach { info -> TextButton(onClick = { vm.open(info.id) },enabled=!busy && !session.active) { Text("${info.market} · ${info.id.take(8)}") } }
                account?.let { current -> Text("Cash ${current.book.cash} EUR",style=MaterialTheme.typography.headlineSmall);Text("Position ${current.book.quantity} · cost basis ${current.book.basis} EUR");Note("Realized P&L ${current.book.realized} EUR · fees ${current.book.fees} EUR");candles.lastOrNull()?.let { last -> if(accounts.any { it.id==current.id && it.market==selected }) {val info=accounts.first { it.id==current.id };val marked=FinancialKernel(info.policy).valuation(current.book,last.close);Text("Marked equity ${marked.equity} EUR");Note("Unrealized ${marked.unrealized} EUR · observed ${last.close_time}") } } } ?: Note("Create a virtual experiment in Paper Trading to begin.")
            } }
            if (page == "Paper Trading" || page == "Overview") {
                item { PocketCard("Experimental PAPER Autopilot · virtual money only") {
                    Text("${session.decision} · ${session.detail}")
                    Note("Session account: ${session.accountId?.take(8) ?: "none"}. Pause before switching accounts or markets.")
                    Note("Last actual check: ${session.lastPoll ?: "none"}. Running: ${session.active}. H1 observation / 4H forecast. Research baseline, uncalibrated; no guarantee of trades or profit.")
                    val eligible = accounts.any { it.id == account?.id && it.policy.version == "local-public-paper-2" }
                    Button(onClick = {
                        if (android.os.Build.VERSION.SDK_INT >= 33 && androidx.core.content.ContextCompat.checkSelfPermission(context,android.Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED)
                            notificationPermission.launch(android.Manifest.permission.POST_NOTIFICATIONS)
                        else beginAutomatic()
                    },enabled = eligible && !session.active && !busy && account?.book?.halted == false) { Text("Start / Resume experimental PAPER") }
                    OutlinedButton(onClick = { context.startService(android.content.Intent(context,PaperSessionService::class.java).setAction("PAUSE")) },enabled = session.active) { Text("Pause and cancel pending simulation") }
                    if (!eligible) Note("Create a new PAPER 0.2 experiment. Earlier accounts/policies remain preserved and cannot be silently changed.",true)
                    Note("Keep the session notification visible. Android may interrupt execution. Process loss, network gaps and force stop require explicit resume; missed fills are never reconstructed.")
                } }

                item { PocketCard("PAPER experiments · virtual EUR") {
                    OutlinedTextField(capital, { capital = it }, label = { Text("Initial virtual capital EUR") }, singleLine = true)
                    Button(onClick = { vm.create(capital) }, enabled = !busy && !session.active && markets.any { it.id == selected }) { Text("Create new PAPER experiment") }
                    Note("New 0.2 accounts roll daily risk counters on the last observed mark. Old accounts retain their original immutable day-boundary policy.")
                    Note("New experiments preserve all previous journals. One market and one pending order per account; consolidated multi-market accounting is not enabled.")
                    accounts.forEach { info -> TextButton(onClick = { vm.open(info.id) }, enabled = !busy && !session.active) { Text("${info.market} · ${info.id.take(8)}") } }
                } }
                account?.let { current -> item { PocketCard("Authoritative local account · revision ${current.revision}") {
                    Text("Cash ${current.book.cash} EUR · position ${current.book.quantity} · cost basis ${current.book.basis} EUR")
                    Text("Realized P&L ${current.book.realized} EUR · fees ${current.book.fees} EUR")
                    val last = candles.lastOrNull()
                    if (last != null && accounts.any { it.id == current.id && it.market == selected }) {
                        val info = accounts.first { it.id == current.id }
                        val valuation = FinancialKernel(info.policy).valuation(current.book,last.close)
                        Text("Available cash ${valuation.availableCash} EUR · reserved ${valuation.reservedCash} EUR")
                        Text("Marked equity ${valuation.equity} EUR · unrealized P&L ${valuation.unrealized} EUR · mark as of ${last.close_time}")
                    }
                    Text("Pending ${current.book.pending?.let { "${it.side} ${it.remaining}" } ?: "none"} · ${current.book.reason ?: "No decisions"}")
                    accounts.firstOrNull { it.id == current.id }?.policy?.let { p ->
                        Note("Policy ${p.version}: fee ${p.fee} bps, spread ${p.spread} bps, slippage ${p.slippage} bps, impact ${p.impact} bps. Max order ${p.maximumOrder} EUR; exposure fraction ${p.maximumExposure}, daily loss ${p.maximumDailyLoss}, drawdown ${p.maximumDrawdown}. Modeled assumptions, not measured exchange fees.")
                    }
                    OutlinedTextField(quantity, { quantity = it }, label = { Text("Manual PAPER quantity") }, singleLine = true)
                    Row { listOf("BUY", "SELL").forEach { side -> TextButton(onClick = {
                        if (android.os.Build.VERSION.SDK_INT >= 33 && androidx.core.content.ContextCompat.checkSelfPermission(context,android.Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
                            requestedManual=side;notificationPermission.launch(android.Manifest.permission.POST_NOTIFICATIONS)
                        } else vm.order(side,quantity)
                    }, enabled = connected && !busy && !current.book.halted && !session.active) { Text("PAPER $side") } } }
                    OutlinedButton(onClick = { vm.processLatest() }, enabled = connected && !busy && !current.book.halted && !session.active) { Text("Process newly observed closed bar") }
                    Button(onClick = { if(session.active) context.startService(android.content.Intent(context,PaperSessionService::class.java).setAction("STOP")) else vm.stop() }, enabled = !busy && !current.book.halted) { Text("Emergency stop experiment") }
                    Note("New manual orders are monitored in a visible foreground session until filled/expired. No automatic new entries are made in manual monitoring mode.")
                    Note("Automatic PAPER is explicitly experimental and requires Start. Every suggested order is independently risk checked; no live broker exists. Pause before placing manual orders.", true)
                } } }
            }
            if (page == "History" || page == "Paper Trading") items(research.asReversed().take(100)) { (_,record) ->
                val entry = runCatching { Json.parseToJsonElement(record).jsonObject }.getOrNull()
                PocketCard("Prediction / decision ledger") {
                    Text("${entry?.get("kind")?.jsonPrimitive?.content ?: "Record"} · ${entry?.get("at")?.jsonPrimitive?.content ?: ""}")
                    val review = entry?.get("review")?.jsonObject
                    if (review != null) Text("${review["action"]?.jsonPrimitive?.content} · ${review["reason"]?.jsonPrimitive?.content}")
                    entry?.get("execution")?.jsonPrimitive?.content?.let { Note(it) }
                    entry?.get("reason")?.jsonPrimitive?.content?.let { Note(it,true) }
                    entry?.get("actual_return")?.jsonPrimitive?.content?.let { Text("Observed return after expiry: $it") }
                }
            }
            if (page == "History" || page == "Paper Trading") items(history.asReversed().take(100)) { (command, state) ->
                PocketCard("${command.kind} · ${command.at}") { Text("${command.side} ${command.quantity} · ${state.reason ?: "RISK_APPROVED"}"); Text("Cash ${state.cash} EUR · quantity ${state.quantity} · fees ${state.fees}") }
            }
            if (page == "Backup & Settings") item { PocketCard("Portable encrypted backup") {
                OutlinedTextField(password, { password = it }, label = { Text("Backup password (12+ characters)") }, visualTransformation = PasswordVisualTransformation(), keyboardOptions = androidx.compose.foundation.text.KeyboardOptions(keyboardType = androidx.compose.ui.text.input.KeyboardType.Password, autoCorrectEnabled = false))
                Button(onClick = { export.launch("pocket-alpha-paper.pab") }, enabled = account != null && password.length >= 12 && !busy) { Text("Export encrypted experiment") }
                OutlinedButton(onClick = { restore.launch(arrayOf("application/octet-stream", "*/*")) }, enabled = password.length >= 12 && !busy) { Text("Restore as new experiment") }
                backupMessage?.let { Note(it) }
                Note("PBKDF2-SHA256 600,000 iterations + AES-GCM. Wrong passwords or modified journals are rejected atomically. Device keys are never exported. Biometric gating is not implemented.")
                OutlinedButton(onClick = onServerClient) { Text("Open optional legacy server client") }
            } }
        }
    }
    }
}
