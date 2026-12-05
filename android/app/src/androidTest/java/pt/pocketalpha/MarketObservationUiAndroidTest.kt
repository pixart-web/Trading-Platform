package pt.pocketalpha

import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Rule
import org.junit.Test

class MarketObservationUiAndroidTest {
    @get:Rule val compose=createAndroidComposeRule<MainActivity>()
    @Test fun venueSelectionKeepsCurrenciesDistinct() {
        compose.waitUntil(15000) {compose.onAllNodesWithText("Market Intelligence").fetchSemanticsNodes().isNotEmpty()}
        compose.onNodeWithText("Binance",substring=false).performScrollTo().performClick()
        compose.waitUntil(15000) {compose.onAllNodesWithText("BTC-USDT",substring=false).fetchSemanticsNodes().isNotEmpty()}
        compose.onNodeWithText("BTC-USDT",substring=false).assertExists()
        compose.onNodeWithText("Auto-refresh observations",substring=false).assertExists()
        if(InstrumentationRegistry.getArguments().getString("realObservations")=="true") {
            compose.waitUntil(90000) {compose.onAllNodesWithText("binance public snapshot",substring=true).fetchSemanticsNodes().isNotEmpty() && compose.onAllNodesWithContentDescription("Candlestick chart",substring=true).fetchSemanticsNodes().isNotEmpty()}
            compose.onNodeWithText("BTC-USDT",substring=false).assertExists()
            compose.onNodeWithText("RSI",substring=false).assertExists()
            compose.activity.runOnUiThread {compose.activity.window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE)}
            compose.waitForIdle()
            val image=compose.onRoot().captureToImage().asAndroidBitmap()
            val file=java.io.File(compose.activity.getExternalFilesDir(null),"screenshots/market-intelligence-real.png")
            file.parentFile?.mkdirs()
            file.outputStream().use {image.compress(android.graphics.Bitmap.CompressFormat.PNG,100,it)}
        }
    }
}
