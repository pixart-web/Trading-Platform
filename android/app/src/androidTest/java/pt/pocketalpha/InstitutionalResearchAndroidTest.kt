package pt.pocketalpha

import androidx.test.platform.app.InstrumentationRegistry
import kotlinx.serialization.json.*
import org.junit.Assert.*
import org.junit.Test
import pt.pocketalpha.workspace.InstitutionalBridge

/** Synthetic qualification only, in a disposable cache store separate from user research. */
class InstitutionalResearchAndroidTest {
    @Test fun sharedPythonValidatesDisclosuresAndPersistsFollowing() {
        val instrumentation=InstrumentationRegistry.getInstrumentation()
        val context=instrumentation.targetContext
        val path=java.io.File(context.cacheDir,"synthetic-institutional-qualification.sqlite")
        path.delete()
        try {
            val bridge=InstitutionalBridge(context,path)
            bridge.execute(buildJsonObject {put("action","follow");put("cik","123");put("name","SYNTHETIC QUALIFICATION MANAGER")})
            val snapshot=bridge.execute(buildJsonObject {
                put("action","import");put("cik","123");put("accession","0000000123-26-000001");put("filed_date","2026-11-15")
                put("cover_xml",instrumentation.context.assets.open("synthetic-13f-cover.xml").bufferedReader().use {it.readText()})
                put("holdings_xml",instrumentation.context.assets.open("synthetic-13f-holdings.xml").bufferedReader().use {it.readText()})
            })
            assertEquals("3000",snapshot.getValue("latest").jsonObject.getValue("reported_value_usd").jsonPrimitive.content)
            assertEquals("66.6667",snapshot.getValue("latest").jsonObject.getValue("rows").jsonArray[0].jsonObject.getValue("weight_pct").jsonPrimitive.content)
            val restored=InstitutionalBridge(context,path).execute(buildJsonObject {put("cik","123")})
            assertEquals(1,restored.getValue("follows").jsonArray.size)
            assertEquals(1,restored.getValue("reports").jsonArray.size)
        } finally { path.delete() }
    }
}
