package pt.pocketalpha

import android.content.Intent
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.test.platform.app.InstrumentationRegistry
import kotlinx.coroutines.runBlocking
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import pt.pocketalpha.local.*
import pt.pocketalpha.workspace.*
import java.time.Instant
import java.util.UUID

/** Explicit network qualification: disposable virtual capital; no guaranteed signal/fill. */
class RealPaperSessionAndroidTest {
    @get:Rule val compose = createAndroidComposeRule<MainActivity>()

    @Test fun realFeedProducesPersistedDecisionAndExplicitPause() = runBlocking {
        require(InstrumentationRegistry.getArguments().getString("realProvider") == "true")
        val context = compose.activity
        val provider = PublicMarkets(context)
        val market = provider.discover().first { it.id == "BTC-EUR" }
        val db = LocalFinancialDatabase.open(context)
        val ledger = LocalPaperLedger(db)
        val policy = LocalPolicy("local-public-paper-2","10","10","5","5","0.05","0.01",
            market.step,market.step,market.minimum,"100","0.10","0.10","0.03",7200,"20",10800,false)
        val account = ledger.createPublic(UUID.randomUUID().toString(),"50",Instant.now().toString(),policy,market.id)
        try {
            compose.runOnIdle {
                context.startForegroundService(Intent(context,PaperSessionService::class.java).putExtra("account",account.id))
            }
            compose.waitUntil(45000) {
                val status = PaperSessionService.status.value
                status.accountId == account.id && (status.lastPoll != null || !status.active)
            }
            // lastPoll precedes the forecast calculation; wait for its actual committed decision.
            compose.waitUntil(30000) {
                val status = PaperSessionService.status.value
                !status.active || status.decision !in setOf("STARTING","WAITING_NEXT_BAR")
            }
            val status = PaperSessionService.status.value
            assertTrue(status.detail,status.active)
            assertNotNull(status.lastPoll)
            val research = ledger.research(account.id)
            assertTrue(research.any { it.first.startsWith("decision:") })
            assertTrue(research.any { it.second.contains("historical-drift-normal-1") })
            android.util.Log.i("RealPaperSessionProof","capital=50 EUR market=${market.id} decision=${status.decision} detail=${status.detail} records=${research.size}")
            compose.runOnIdle { context.startService(Intent(context,PaperSessionService::class.java).setAction("PAUSE")) }
            compose.waitUntil(15000) { !PaperSessionService.status.value.active }
            compose.waitUntil(15000) { PaperSessionService.status.value.decision == "STOPPED" }
            assertNull(ledger.restore(account.id).book.pending)
            assertTrue(ledger.research(account.id).any { it.second.contains("OPERATOR_PAUSE") })
        } finally {
            context.stopService(Intent(context,PaperSessionService::class.java))
            db.close()
        }
    }
}
