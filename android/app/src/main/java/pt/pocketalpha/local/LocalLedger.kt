package pt.pocketalpha.local

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import androidx.room.*
import androidx.room.withTransaction
import java.security.KeyStore
import java.security.MessageDigest
import java.util.UUID
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.*

@Entity(tableName = "local_accounts")
data class LocalAccountRow(@PrimaryKey val id: String, val header: ByteArray,
    val revision: Long, val head: String,
    @ColumnInfo(defaultValue = "0") val researchRevision: Long = 0,
    @ColumnInfo(defaultValue = "''") val researchHead: String = "")
@Entity(tableName = "local_events", primaryKeys = ["accountId", "sequence"],
    indices = [Index(value = ["accountId", "eventId"], unique = true)],
    foreignKeys = [ForeignKey(entity = LocalAccountRow::class, parentColumns = ["id"], childColumns = ["accountId"])])
data class LocalEventRow(val accountId: String, val sequence: Long, val eventId: String,
    val payload: ByteArray, val previous: String, val hash: String)
@Entity(tableName = "local_research", primaryKeys = ["accountId", "eventId"],
    foreignKeys = [ForeignKey(entity = LocalAccountRow::class, parentColumns = ["id"], childColumns = ["accountId"])])
data class LocalResearchRow(val accountId: String, val eventId: String, val payload: ByteArray)
@Dao interface LocalLedgerDao {
    @Query("UPDATE local_accounts SET researchRevision = :revision, researchHead = :head WHERE id = :id AND researchRevision = :expected")
    suspend fun advanceResearch(id: String, expected: Long, revision: Long, head: String): Int
    @Insert suspend fun research(row: LocalResearchRow)
    @Query("SELECT * FROM local_research WHERE accountId = :id ORDER BY rowid LIMIT 10001") suspend fun researchRows(id: String): List<LocalResearchRow>

    @Query("SELECT * FROM local_accounts WHERE id = :id") suspend fun account(id: String): LocalAccountRow?
    @Query("SELECT * FROM local_accounts ORDER BY id LIMIT 100") suspend fun accounts(): List<LocalAccountRow>
    @Insert suspend fun create(row: LocalAccountRow)
    @Query("SELECT * FROM local_events WHERE accountId = :id ORDER BY sequence LIMIT 10001") suspend fun events(id: String): List<LocalEventRow>
    @Insert suspend fun append(row: LocalEventRow)
    @Query("UPDATE local_accounts SET revision = :revision, head = :head WHERE id = :id AND revision = :expected")
    suspend fun advance(id: String, expected: Long, revision: Long, head: String): Int
}
@Database(entities = [LocalAccountRow::class, LocalEventRow::class, LocalResearchRow::class], version = 2, exportSchema = false)
abstract class LocalFinancialDatabase : RoomDatabase() {
    abstract fun ledger(): LocalLedgerDao
    companion object {
        val MIGRATION_1_2 = object : androidx.room.migration.Migration(1,2) {
            override fun migrate(db: androidx.sqlite.db.SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE local_accounts ADD COLUMN researchRevision INTEGER NOT NULL DEFAULT 0")
                db.execSQL("ALTER TABLE local_accounts ADD COLUMN researchHead TEXT NOT NULL DEFAULT ''")
                db.execSQL("CREATE TABLE IF NOT EXISTS local_research (accountId TEXT NOT NULL, eventId TEXT NOT NULL, payload BLOB NOT NULL, PRIMARY KEY(accountId,eventId), FOREIGN KEY(accountId) REFERENCES local_accounts(id) ON UPDATE NO ACTION ON DELETE NO ACTION)")
            }
        }
        fun open(context: Context): LocalFinancialDatabase = Room.databaseBuilder(context,
            LocalFinancialDatabase::class.java, "local-financial-authority-v1.db").addMigrations(MIGRATION_1_2).build()
    }
}
/** Device-bound encrypted payloads; intentionally not a portable backup format. */
class LedgerCipher {
    private fun key(): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        return (store.getKey("pocket-local-financial-v1", null) as? SecretKey)
            ?: KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore").apply {
                init(KeyGenParameterSpec.Builder("pocket-local-financial-v1", KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build())
            }.generateKey()
    }
    fun encrypt(value: String, identity: String): ByteArray {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding").apply { init(Cipher.ENCRYPT_MODE, key()); updateAAD(identity.toByteArray(Charsets.UTF_8)) }
        return cipher.iv + cipher.doFinal(value.toByteArray(Charsets.UTF_8))
    }
    fun decrypt(value: ByteArray, identity: String): String {
        require(value.size in 29..65536)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding").apply {
            init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, value.copyOfRange(0, 12)))
            updateAAD(identity.toByteArray(Charsets.UTF_8))
        }
        return cipher.doFinal(value.copyOfRange(12, value.size)).toString(Charsets.UTF_8)
    }
}
@Serializable private data class Genesis(val version: String = "local-paper-1", val mode: String = "PAPER",
    val currency: String, val origin: String, val marketId: String = "SYNTHETIC-EUR",
    val strategyVersion: String = "synthetic-plan-1", val capital: String, val at: String, val policy: LocalPolicy)
@Serializable private data class RecordedEvent(val command: PaperCommand, val after: LocalBook)
@Serializable data class AccountInfo(val id: String, val market: String, val origin: String, val policy: LocalPolicy)
@Serializable private data class PortableJournal(val version: Int = 1, val header: String, val events: List<String>, val head: String, val research: List<Pair<String,String>> = emptyList(), val researchHead: String = "")
data class ReconciledAccount(val id: String, val revision: Long, val book: LocalBook)

/** Local financial authority independent of Activity, HTTP, provider clients and navigation. */
interface LocalFinancialAuthority {
    suspend fun restore(id: String): ReconciledAccount
    suspend fun submit(id: String, expectedRevision: Long, command: PaperCommand): ReconciledAccount
}
class LocalPaperLedger(private val db: LocalFinancialDatabase, private val cipher: LedgerCipher = LedgerCipher()) : LocalFinancialAuthority {
    var unavailableAccounts: List<String> = emptyList()
        private set
    private val json = Json { encodeDefaults = true; ignoreUnknownKeys = false }
    private fun digest(text: String) = MessageDigest.getInstance("SHA-256").digest(text.toByteArray(Charsets.UTF_8)).joinToString("") { "%02x".format(it) }
    suspend fun create(id: String, capital: String, at: String, policy: LocalPolicy): ReconciledAccount = db.withTransaction {
        UUID.fromString(id)
        val header = json.encodeToString(Genesis(currency = "EUR", origin = "SYNTHETIC_ENGINEERING_FIXTURE", capital = capital, at = at, policy = policy))
        val initial = FinancialKernel(policy).genesis(capital, at)
        val old = db.ledger().account(id)
        if (old != null) {
            require(cipher.decrypt(old.header, id) == header) { "Conflicting account identity" }
            return@withTransaction restoreLocked(id)
        }
        db.ledger().create(LocalAccountRow(id, cipher.encrypt(header, id), 0, digest(header)))
        ReconciledAccount(id, 0, initial)
    }
    suspend fun accounts(): List<AccountInfo> = db.withTransaction {
        val unavailable = mutableListOf<String>()
        val available = db.ledger().accounts().mapNotNull { row ->
            try {
                val header = json.decodeFromString<Genesis>(cipher.decrypt(row.header, row.id))
                AccountInfo(row.id, header.marketId, header.origin, header.policy)
            } catch (failure: java.security.GeneralSecurityException) { unavailable.add(row.id); null }
        }
        unavailableAccounts = unavailable
        available
    }
    suspend fun createPublic(id: String, capital: String, at: String, policy: LocalPolicy, market: String): ReconciledAccount = db.withTransaction {
        UUID.fromString(id); require(market.matches(Regex("[A-Z0-9]{2,16}-EUR")))
        require(db.ledger().accounts().size < 100) { "Experiment limit reached; existing history is preserved" }
        val initial = FinancialKernel(policy).genesis(capital, at)
        val header = json.encodeToString(Genesis(version = if (policy.version == "local-public-paper-2") "local-paper-3" else "local-paper-2", currency = "EUR", origin = "PUBLIC_COINBASE",
            marketId = market, strategyVersion = if (policy.version == "local-public-paper-2") "PAPER_DRIFT_TREND_EXPERIMENT_1" else "MONITOR_ONLY_NO_QUALIFIED_ENTRY", capital = capital, at = at, policy = policy))
        db.ledger().create(LocalAccountRow(id, cipher.encrypt(header, id), 0, digest(header)))
        ReconciledAccount(id, 0, initial)
    }
    suspend fun history(id: String): List<Pair<PaperCommand, LocalBook>> = db.withTransaction {
        restoreLocked(id)
        db.ledger().events(id).map { row -> json.decodeFromString<RecordedEvent>(cipher.decrypt(row.payload, "$id:${row.sequence}")).let { it.command to it.after } }
    }
    suspend fun portable(id: String): String = db.withTransaction {
        restoreLocked(id)
        val row = requireNotNull(db.ledger().account(id))
        json.encodeToString(PortableJournal(header = cipher.decrypt(row.header, id), events = db.ledger().events(id).map { cipher.decrypt(it.payload, "$id:${it.sequence}") }, head = row.head, research = db.ledger().researchRows(id).map { it.eventId to cipher.decrypt(it.payload,"research:$id:${it.eventId}") }, researchHead = row.researchHead))
    }
    suspend fun importPortable(value: String, allowSynthetic: Boolean = true): ReconciledAccount = db.withTransaction {
        require(value.toByteArray().size <= 64 * 1024 * 1024)
        require(db.ledger().accounts().size < 100) { "Experiment limit reached" }
        val backup = json.decodeFromString<PortableJournal>(value)
        if (!allowSynthetic) require(json.decodeFromString<Genesis>(backup.header).origin == "PUBLIC_COINBASE") { "Synthetic journals cannot enter operational mode" }
        require(backup.version == 1 && backup.events.size <= 10000)
        val id = UUID.randomUUID().toString()
        var head = digest(backup.header)
        db.ledger().create(LocalAccountRow(id, cipher.encrypt(backup.header, id), 0, head))
        backup.events.forEachIndexed { index, payload ->
            require(payload.toByteArray().size <= 4096)
            val event = json.decodeFromString<RecordedEvent>(payload)
            val hash = digest(head + "\n" + payload)
            db.ledger().append(LocalEventRow(id, index + 1L, event.command.id, cipher.encrypt(payload, "$id:${index+1}"), head, hash))
            check(db.ledger().advance(id, index.toLong(), index+1L, hash) == 1)
            head = hash
        }
        require(head == backup.head && backup.research.size <= 10000)
        backup.research.forEachIndexed { index, (eventId,payload) ->
            require(eventId.length in 1..128 && payload.toByteArray().size <= 60000)
            val entry = Json.parseToJsonElement(payload).jsonObject
            val head = entry.getValue("hash").jsonPrimitive.content
            db.ledger().research(LocalResearchRow(id,eventId,cipher.encrypt(payload,"research:$id:$eventId")))
            check(db.ledger().advanceResearch(id,index.toLong(),index+1L,head) == 1)
        }
        require(db.ledger().account(id)?.researchHead == backup.researchHead)
        restoreLocked(id)
    }
    private suspend fun restoreLocked(id: String): ReconciledAccount {
        val account = requireNotNull(db.ledger().account(id)) { "Unknown PAPER account" }
        val header = cipher.decrypt(account.header, id)
        val genesis = json.decodeFromString<Genesis>(header)
        require(genesis.mode == "PAPER" && genesis.currency == "EUR")
        require((genesis.version == "local-paper-1" && genesis.origin == "SYNTHETIC_ENGINEERING_FIXTURE" && genesis.marketId == "SYNTHETIC-EUR" && genesis.strategyVersion == "synthetic-plan-1") ||
            (genesis.version in setOf("local-paper-2","local-paper-3") && ((genesis.version == "local-paper-3" && genesis.policy.version == "local-public-paper-2") || (genesis.version == "local-paper-2" && genesis.policy.version != "local-public-paper-2")) && genesis.origin == "PUBLIC_COINBASE" && genesis.marketId.matches(Regex("[A-Z0-9]{2,16}-EUR")) && genesis.strategyVersion == (if (genesis.version == "local-paper-3") "PAPER_DRIFT_TREND_EXPERIMENT_1" else "MONITOR_ONLY_NO_QUALIFIED_ENTRY")))
        val engine = FinancialKernel(genesis.policy)
        var book = engine.genesis(genesis.capital, genesis.at)
        var head = digest(header)
        val events = db.ledger().events(id)
        check(events.size.toLong() == account.revision && events.size <= 10000) { "Journal revision mismatch" }
        val ids = mutableSetOf<String>()
        events.forEachIndexed { index, event ->
            check(event.sequence == index.toLong() + 1 && event.previous == head && ids.add(event.eventId))
            val payload = cipher.decrypt(event.payload, "$id:${event.sequence}")
            check(event.hash == digest(head + "\n" + payload)) { "Journal hash mismatch" }
            val recorded = json.decodeFromString<RecordedEvent>(payload)
            check(recorded.command.id == event.eventId)
            book = engine.apply(book, recorded.command)
            check(book == recorded.after) { "Financial reconstruction mismatch" }
            head = event.hash
        }
        engine.validateState(book)
        check(head == account.head)
        researchLocked(id,account)
        return ReconciledAccount(id, account.revision, book)
    }
    private suspend fun researchLocked(id: String, account: LocalAccountRow): List<Pair<String,String>> {
        val rows = db.ledger().researchRows(id)
        check(rows.size.toLong() == account.researchRevision && rows.size <= 10000)
        var head = digest(cipher.decrypt(account.header,id))
        val output = rows.mapIndexed { index,row ->
            val entry = Json.parseToJsonElement(cipher.decrypt(row.payload,"research:$id:${row.eventId}")).jsonObject
            val content = entry.getValue("content").toString()
            check(entry.getValue("sequence").jsonPrimitive.long == index+1L)
            check(entry.getValue("previous").jsonPrimitive.content == head)
            head = digest(head+"\n"+content)
            check(entry.getValue("hash").jsonPrimitive.content == head)
            row.eventId to content
        }
        check(account.researchHead == if (rows.isEmpty()) "" else head)
        return output
    }
    suspend fun research(id: String): List<Pair<String,String>> = db.withTransaction {
        restoreLocked(id)
        researchLocked(id,requireNotNull(db.ledger().account(id)))
    }
    suspend fun researchDecision(id: String, revision: Long, eventId: String, payload: String, command: PaperCommand? = null): ReconciledAccount = db.withTransaction {
        val current = restoreLocked(id)
        require(current.revision == revision && eventId.length in 1..128 && payload.toByteArray().size <= 59000)
        val rows = db.ledger().researchRows(id)
        require(rows.size < 10000 && rows.none { it.eventId == eventId } && rows.sumOf { it.payload.size.toLong() } < 64L*1024*1024)
        val account = requireNotNull(db.ledger().account(id))
        val previous = if (rows.isEmpty()) digest(cipher.decrypt(account.header,id)) else account.researchHead
        val content = Json.parseToJsonElement(payload)
        val hash = digest(previous+"\n"+content.toString())
        val entry = buildJsonObject { put("sequence",rows.size+1);put("previous",previous);put("content",content);put("hash",hash) }
        db.ledger().research(LocalResearchRow(id,eventId,cipher.encrypt(entry.toString(),"research:$id:$eventId")))
        check(db.ledger().advanceResearch(id,rows.size.toLong(),rows.size+1L,hash) == 1)
        if (command == null) current else submit(id,revision,command)
    }
    override suspend fun restore(id: String): ReconciledAccount = db.withTransaction { restoreLocked(id) }
    override suspend fun submit(id: String, expectedRevision: Long, command: PaperCommand): ReconciledAccount = db.withTransaction {
        val current = restoreLocked(id)
        val rows = db.ledger().events(id)
        val duplicate = rows.find { it.eventId == command.id }
        if (duplicate != null) {
            val old = json.decodeFromString<RecordedEvent>(cipher.decrypt(duplicate.payload, "$id:${duplicate.sequence}"))
            require(old.command == command) { "Conflicting idempotency key" }
            return@withTransaction current
        }
        require(current.revision == expectedRevision && current.revision < 10000) { "Revision conflict or journal budget exceeded" }
        val account = requireNotNull(db.ledger().account(id))
        val genesis = json.decodeFromString<Genesis>(cipher.decrypt(account.header, id))
        val engine = FinancialKernel(genesis.policy)
        val next = engine.apply(current.book, command).also { engine.validateState(it) }
        val payload = json.encodeToString(RecordedEvent(command, next))
        require(payload.toByteArray(Charsets.UTF_8).size <= 4096) { "Financial event byte budget exceeded" }
        val hash = digest(account.head + "\n" + payload)
        val sequence = current.revision + 1
        db.ledger().append(LocalEventRow(id, sequence, command.id, cipher.encrypt(payload, "$id:$sequence"), account.head, hash))
        check(db.ledger().advance(id, current.revision, sequence, hash) == 1)
        ReconciledAccount(id, sequence, next)
    }
}
