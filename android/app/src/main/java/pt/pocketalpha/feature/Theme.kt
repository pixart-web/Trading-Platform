package pt.pocketalpha.feature

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

val Base = Color(0xFFF3F6F8)
val Panel = Color(0xFFFFFFFF)
val Border = Color(0xFFDCE4E9)
val Accent = Color(0xFF087F75)
val Muted = Color(0xFF526779)
val Negative = Color(0xFFB6404F)
val Amber = Color(0xFF9A6415)

@Composable fun PocketTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = lightColorScheme(primary = Accent, onPrimary = Base,
        secondary = Color(0xFF27608A), background = Base, surface = Panel,
        onBackground = Color(0xFF172F43), onSurface = Color(0xFF172F43),
        onSurfaceVariant = Muted, error = Negative, outline = Border,
        secondaryContainer = Color(0xFFE5F0EE), onSecondaryContainer = Color(0xFF172F43),
        primaryContainer = Color(0xFFE5F0EE), surfaceTint = Color.Transparent,
        surfaceContainer = Panel, surfaceContainerHigh = Panel), content = content)
}
@Composable fun PocketCard(title: String, modifier: Modifier = Modifier, content: @Composable ColumnScope.() -> Unit) {
    Surface(modifier.fillMaxWidth(), shape = RoundedCornerShape(12.dp), color = Panel,
        border = BorderStroke(1.dp, Border)) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(title, style = MaterialTheme.typography.titleMedium)
            content()
        }
    }
}
@Composable fun Note(text: String, warning: Boolean = false) {
    Text(text, color = if (warning) Amber else Muted, style = MaterialTheme.typography.bodyMedium)
}

@Composable fun PocketBrand() {
    Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        androidx.compose.foundation.Canvas(Modifier.size(38.dp)) {
            val k=size.width/64f
            drawRoundRect(androidx.compose.ui.graphics.Color(0xFF142B40),cornerRadius=androidx.compose.ui.geometry.CornerRadius(12*k))
            val p=androidx.compose.ui.graphics.Path().apply {
                moveTo(16*k,47*k);lineTo(16*k,17*k);lineTo(34*k,17*k)
                cubicTo(44*k,17*k,50*k,23*k,50*k,32*k);cubicTo(50*k,41*k,44*k,47*k,34*k,47*k)
                lineTo(30*k,47*k);lineTo(30*k,36*k);lineTo(35*k,36*k)
                cubicTo(38*k,36*k,40*k,34*k,40*k,31*k);cubicTo(40*k,28*k,38*k,26*k,35*k,26*k)
                lineTo(26*k,26*k);lineTo(26*k,47*k);close()
            };drawPath(p,androidx.compose.ui.graphics.Color.White)
            drawPath(androidx.compose.ui.graphics.Path().apply {moveTo(28*k,49*k);lineTo(37*k,33*k);lineTo(46*k,49*k);lineTo(39*k,49*k);lineTo(37*k,45*k);lineTo(35*k,49*k);close()},androidx.compose.ui.graphics.Color(0xFF41C5AF))
        }
        Column { Text("PocketAlpha",style=MaterialTheme.typography.titleMedium);Text("INVESTMENT WORKSPACE",style=MaterialTheme.typography.labelSmall,color=androidx.compose.ui.graphics.Color(0xFFA9BDCB)) }
    }
}
