package pt.pocketalpha

import android.database.sqlite.SQLiteDatabase
import androidx.room.Room
import androidx.test.platform.app.InstrumentationRegistry
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.json.*
import java.security.MessageDigest
import java.util.UUID
import org.junit.Assert.*
import org.junit.Test
import pt.pocketalpha.local.*

class ResearchLedgerAndroidTest {
    @Test fun v1MigrationPreservesEncryptedBalancesAndResearchBackupsAreChained() = runBlocking {
        val instrumentation=InstrumentationRegistry.getInstrumentation()
        val context=instrumentation.targetContext
        val name="migration-research-qualification.db"
        context.deleteDatabase(name)
        val id=UUID.randomUUID().toString()
        val golden=Json.parseToJsonElement(instrumentation.context.assets.open("local-kernel-golden.json").bufferedReader().use { it.readText() }).jsonObject
        val header=buildJsonObject {
            put("version","local-paper-1");put("mode","PAPER");put("currency","EUR")
            put("origin","SYNTHETIC_ENGINEERING_FIXTURE");put("marketId","SYNTHETIC-EUR");put("strategyVersion","synthetic-plan-1")
            put("capital","1000");put("at",golden.getValue("start"));put("policy",golden.getValue("policy"))
        }.toString()
        val cipher=LedgerCipher()
        val encrypted=cipher.encrypt(header,id)
        val hash=MessageDigest.getInstance("SHA-256").digest(header.toByteArray()).joinToString("") { "%02x".format(it) }
        context.getDatabasePath(name).parentFile?.mkdirs()
        SQLiteDatabase.openOrCreateDatabase(context.getDatabasePath(name),null).use { sql ->
            sql.execSQL("CREATE TABLE local_accounts (id TEXT NOT NULL, header BLOB NOT NULL, revision INTEGER NOT NULL, head TEXT NOT NULL, PRIMARY KEY(id))")
            sql.execSQL("CREATE TABLE local_events (accountId TEXT NOT NULL, sequence INTEGER NOT NULL, eventId TEXT NOT NULL, payload BLOB NOT NULL, previous TEXT NOT NULL, hash TEXT NOT NULL, PRIMARY KEY(accountId,sequence), FOREIGN KEY(accountId) REFERENCES local_accounts(id) ON UPDATE NO ACTION ON DELETE NO ACTION)")
            sql.execSQL("CREATE UNIQUE INDEX index_local_events_accountId_eventId ON local_events(accountId,eventId)")
            sql.execSQL("INSERT INTO local_accounts VALUES (?,?,?,?)",arrayOf(id,encrypted,0,hash))
            sql.version=1
        }
        val db=Room.databaseBuilder(context,LocalFinancialDatabase::class.java,name).addMigrations(LocalFinancialDatabase.MIGRATION_1_2).build()
        try {
            val ledger=LocalPaperLedger(db)
            assertEquals("1000",ledger.restore(id).book.cash)
            assertArrayEquals(encrypted,db.ledger().account(id)?.header)
            ledger.researchDecision(id,0,"first","{\"kind\":\"SYNTHETIC_FORECAST_TEST\"}")
            ledger.researchDecision(id,0,"second","{\"kind\":\"SYNTHETIC_OUTCOME_TEST\"}")
            val restored=ledger.importPortable(ledger.portable(id))
            assertEquals(2,ledger.research(restored.id).size)
            assertEquals("1000",restored.book.cash)
            db.openHelper.writableDatabase.execSQL("DELETE FROM local_research WHERE accountId=? AND eventId=?",arrayOf(id,"second"))
            try { ledger.restore(id); fail("Removed research tail was accepted") } catch (_: IllegalStateException) { }
        } finally { db.close();context.deleteDatabase(name) }
    }
}
