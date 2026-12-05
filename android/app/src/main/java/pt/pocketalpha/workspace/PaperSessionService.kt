package pt.pocketalpha.workspace

import android.app.*
import android.content.Intent
import android.os.IBinder
import dagger.hilt.android.AndroidEntryPoint
import javax.inject.Inject
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.serialization.json.*
import java.time.Duration
import java.time.Instant
import java.util.UUID
import pt.pocketalpha.local.*

 data class PaperSessionStatus(val accountId: String? = null, val active: Boolean = false,
    val lastPoll: String? = null, val decision: String = "STOPPED", val detail: String = "No automatic session is running")

@AndroidEntryPoint class PaperSessionService : Service() {
    @Inject lateinit var ledger: LocalPaperLedger
    @Inject lateinit var provider: PublicMarkets
    @Inject lateinit var intelligence: PaperIntelligence
    private val scope = CoroutineScope(SupervisorJob()+Dispatchers.IO)
    private var loop: Job? = null
    private var stopping = false
    private var killRequested = false
    companion object { val status = MutableStateFlow(PaperSessionStatus()) }
    override fun onBind(intent: Intent?): IBinder? = null
    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action in setOf("PAUSE","STOP")) { pause(if (intent?.action == "STOP") "OPERATOR_KILL" else "OPERATOR_PAUSE",intent?.action == "STOP"); return START_NOT_STICKY }
        if (stopping) return START_NOT_STICKY
        if (loop?.isActive == true) return START_NOT_STICKY
        val id = intent?.getStringExtra("account") ?: return START_NOT_STICKY
        val manualMonitor = intent.getStringExtra("mode") == "MANUAL_MONITOR"
        val permittedOrder = intent.getStringExtra("order")
        val pauseIntent = PendingIntent.getService(this,0,Intent(this,javaClass).setAction("PAUSE"),PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        startForeground(29,Notification.Builder(this,"paper").setSmallIcon(pt.pocketalpha.R.drawable.ic_notification)
            .setContentTitle("Pocket Alpha · experimental PAPER")
            .setContentText("Virtual money only · public H1 analysis · tap Pause to suspend")
            .addAction(Notification.Action.Builder(null,"Pause",pauseIntent).build()).setOngoing(true).build())
        status.value = PaperSessionStatus(id,true,decision="STARTING",detail="Reconciling encrypted journal")
        loop = scope.launch {
            try {
                val info = ledger.accounts().first { it.id == id }
                require(info.policy.version == "local-public-paper-2") { "Create a new 0.2 PAPER account; old immutable policies are preserved" }
                val market = provider.discover().first { it.id == info.market }
                require(Decimal80.read(market.step).compareTo(Decimal80.read(info.policy.step)) == 0 && Decimal80.read(market.minimum).compareTo(Decimal80.read(info.policy.minimumNotional)) == 0) { "Market rules changed; create a new experiment" }
                var state = ledger.restore(id)
                if (state.book.pending != null && (!manualMonitor || state.book.pending?.id != permittedOrder)) state = ledger.submit(id,state.revision,PaperCommand(UUID.randomUUID().toString(),Instant.now().toString(),"CANCEL"))
                var memory = ledger.research(id).mapNotNull { (_,text) ->
                    runCatching { Json.parseToJsonElement(text).jsonObject["memory"]?.let { Json.decodeFromJsonElement<TrendMemory>(it) } }.getOrNull()
                }.lastOrNull() ?: TrendMemory(intelligence.definition(info.market).key())
                if (Decimal80.read(state.book.quantity).signum() > 0 && Decimal80.read(memory.observedQuantity).signum() == 0) {
                    var priorQuantity = java.math.BigDecimal.ZERO
                    var observedEntry: String? = null
                    ledger.history(id).forEach { (command,book) ->
                        val next = Decimal80.read(book.quantity)
                        if (next.signum() > 0 && priorQuantity.signum() == 0) observedEntry = command.at
                        if (next.signum() == 0) observedEntry = null
                        priorQuantity = next
                    }
                    val entry = requireNotNull(observedEntry) { "Inventory entry could not be reconciled" }
                    val unit = Decimal80.div(Decimal80.read(state.book.basis),Decimal80.read(state.book.quantity))
                    memory = TrendMemory(intelligence.definition(info.market).key(),state.book.quantity,
                        Decimal80.text(Decimal80.mul(unit,java.math.BigDecimal("0.90"))),ForecastHorizonClock.expiry(entry,"4H"))
                }
                var observedQuantity = state.book.quantity
                var previousPoll = Instant.now()
                while (isActive) {
                    val now = Instant.now()
                    require(Duration.between(previousPoll,now).seconds <= 120) { "SESSION_INTERRUPTED: observation gap; explicit resume required" }
                    val bars = provider.refresh(info.market)
                    val at = Instant.now().toString()
                    val last = bars.last()
                    require(Instant.parse(last.close_time) >= Instant.now().minusSeconds(7200)) { "STALE_FEED: session suspended" }
                    previousPoll = Instant.now()
                    state = ledger.restore(id)
                    state.book.pending?.let { pending ->
                        if (Instant.now() >= Instant.parse(pending.approvedAt).plusSeconds(info.policy.lifetime))
                            state = ledger.submit(id,state.revision,PaperCommand(UUID.randomUUID().toString(),at,"TIMER"))
                    }
                    status.value = PaperSessionStatus(id,true,at,"WAITING_NEXT_BAR","No new H1 bar; next check in 60 seconds")
                    if (state.book.lastBarOpen != last.open_time) {
                        if (Instant.parse(last.close_time) < Instant.now().minusSeconds(90)) {
                            if (state.book.pending != null) state = ledger.submit(id,state.revision,PaperCommand(UUID.randomUUID().toString(),at,"CANCEL"))
                        }
                        state = ledger.submit(id,state.revision,PaperCommand("bar:${last.open_time}",at,"BAR",price=last.close,quoteClose=last.close_time,barOpen=last.open_time,volume=if (Instant.parse(last.close_time) >= Instant.now().minusSeconds(90)) last.volume else "0"))
                        if (state.book.halted) error(state.book.reason ?: "Risk halted the experiment")
                        if (Decimal80.read(state.book.quantity).signum() == 0) memory = TrendMemory(intelligence.definition(info.market).key())
                        else if (Decimal80.read(observedQuantity).signum() == 0) {
                            val basis = Decimal80.div(Decimal80.read(state.book.basis),Decimal80.read(state.book.quantity))
                            memory = TrendMemory(intelligence.definition(info.market).key(),state.book.quantity,
                                Decimal80.text(Decimal80.mul(basis,java.math.BigDecimal("0.90"))),ForecastHorizonClock.expiry(at,"4H"))
                        } else memory = memory.copy(observedQuantity=state.book.quantity)
                        observedQuantity = state.book.quantity
                        val forecast = intelligence.forecast(bars,at,info.market)
                        val review = intelligence.review(bars,state.book,forecast,memory,at)
                        if (!manualMonitor && review.action == "EXIT_LONG" && state.book.pending != null) state = ledger.submit(id,state.revision,PaperCommand(UUID.randomUUID().toString(),at,"CANCEL"))
                        val quantity = if (manualMonitor) null else PaperSizing.quantity(review,state.book,info.policy)
                        val command = quantity?.let { PaperCommand("auto:${last.close_time}",at,"ORDER",
                            if(review.action == "ENTER_LONG") "BUY" else "SELL",it,last.close,last.close_time) }
                        val record = buildJsonObject {
                            put("kind","DECISION");put("at",at);put("bar_close",last.close_time)
                            put("forecast",forecast);put("review",Json.encodeToJsonElement(review));put("memory",Json.encodeToJsonElement(memory))
                            put("execution",if(command != null) "PRESENTED_TO_INDEPENDENT_RISK" else if (review.action == "NO_TRADE") review.reason else "COSTS_RESERVATION_OR_MINIMUM_SIZE")
                        }
                        state = ledger.researchDecision(id,state.revision,"decision:${last.close_time}",record.toString(),command)
                        val research = ledger.research(id)
                        val completed = research.map { it.first }.toSet()
                        research.takeLast(500).forEach { (_,text) ->
                            val old = Json.parseToJsonElement(text).jsonObject
                            val prior = old["forecast"]?.jsonObject
                            if (prior != null && prior["status"]?.jsonPrimitive?.content == "AVAILABLE") {
                                val fid = prior.getValue("forecast_id").jsonPrimitive.content
                                if ("outcome:$fid" !in completed && Instant.parse(last.close_time) >= Instant.parse(prior.getValue("expires_at").jsonPrimitive.content)) {
                                    ledger.researchDecision(id,state.revision,"outcome:$fid",intelligence.outcome(prior,last,at).toString())
                                }
                            }
                        }
                        status.value = PaperSessionStatus(id,true,at,if(manualMonitor) "MANUAL_MONITOR" else review.action,"${review.reason} · risk/account: ${state.book.reason ?: "No order"}")
                    }
                    if (manualMonitor && state.book.pending == null) {
                        pause("MANUAL_MONITORING_COMPLETE: ${state.book.reason}")
                        return@launch
                    }
                    delay(60000)
                }
            } catch (cancelled: CancellationException) { throw cancelled }
            catch (failure: Exception) { pause(failure.message ?: "Dependency unavailable") }
        }
        return START_NOT_STICKY
    }
    private fun pause(reason: String, kill: Boolean = false) {
        killRequested = killRequested || kill
        if (stopping) return
        stopping = true
        loop?.cancel()
        val id = status.value.accountId
        // Keep controls locked until cancellation is durably committed and the service ends.
        status.value = status.value.copy(active=true,decision="STOPPING",detail=reason)
        scope.launch {
            try {
                if (id != null) {
                    val state = ledger.restore(id)
                    val at = Instant.now().toString()
                    ledger.researchDecision(id,state.revision,UUID.randomUUID().toString(),buildJsonObject {
                        put("kind","SUSPENSION");put("at",at);put("reason",reason)
                    }.toString(),if (killRequested || state.book.pending != null) PaperCommand(UUID.randomUUID().toString(),at,if(killRequested) "KILL" else "CANCEL") else null)
                }
            } catch (failure: Exception) { status.value=status.value.copy(detail=reason+"; journal failure: "+failure.message) }
            finally { stopForeground(STOP_FOREGROUND_REMOVE);stopSelf() }
        }
    }
    override fun onTaskRemoved(rootIntent: Intent?) { pause("TASK_REMOVED: explicit resume required") }
    override fun onDestroy() { loop?.cancel();scope.cancel();status.value=status.value.copy(active=false,decision="STOPPED") ;super.onDestroy() }
}
