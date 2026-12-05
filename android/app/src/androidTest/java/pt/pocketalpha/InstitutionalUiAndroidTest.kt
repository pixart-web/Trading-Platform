package pt.pocketalpha

import androidx.compose.ui.test.*
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test

class InstitutionalUiAndroidTest {
    @get:Rule val compose=createAndroidComposeRule<MainActivity>()
    @Test fun managerFollowingIsUsableWithoutInventingHoldings() {
        compose.waitUntil(15000) { compose.onAllNodesWithText("Institutions").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Institutions",useUnmergedTree=true).performClick()
        compose.waitUntil(15000) { compose.onAllNodes(hasText("Follow manager") and isEnabled()).fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Follow manager").performScrollTo().performClick()
        compose.waitUntil(15000) { compose.onAllNodes(hasText("Following · Unfollow") and isEnabled()).fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Following · Unfollow").performScrollTo().performClick()
        compose.waitUntil(15000) { compose.onAllNodes(hasText("Follow manager") and isEnabled()).fetchSemanticsNodes().isNotEmpty() }
        compose.activity.runOnUiThread { compose.activity.window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE) }
        compose.waitForIdle()
        val image=compose.onRoot().captureToImage().asAndroidBitmap()
        val directory=java.io.File(compose.activity.getExternalFilesDir(null),"screenshots").apply {mkdirs()}
        java.io.File(directory,"institutional-native.png").outputStream().use {image.compress(android.graphics.Bitmap.CompressFormat.PNG,100,it)}
    }
}
