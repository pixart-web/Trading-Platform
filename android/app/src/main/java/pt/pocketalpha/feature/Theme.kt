package pt.pocketalpha.feature

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

val Base = Color(0xFF0B1017)
val Panel = Color(0xFF121A25)
val Border = Color(0xFF283646)
val Accent = Color(0xFF27C5A1)
val Muted = Color(0xFF9AABBE)
val Negative = Color(0xFFF48795)
val Amber = Color(0xFFE7B45B)

@Composable fun PocketTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = darkColorScheme(primary = Accent, onPrimary = Color(0xFF081C18),
        secondary = Color(0xFF7BA7E7), background = Base, surface = Panel,
        onBackground = Color(0xFFE5EDF6), onSurface = Color(0xFFE5EDF6),
        onSurfaceVariant = Muted, error = Negative, outline = Border,
        secondaryContainer = Color(0xFF18322F), onSecondaryContainer = Color(0xFFE5EDF6),
        primaryContainer = Color(0xFF18322F), surfaceTint = Color.Transparent,
        surfaceContainer = Panel, surfaceContainerHigh = Panel), content = content)
}
@Composable fun PocketCard(title: String, modifier: Modifier = Modifier, content: @Composable ColumnScope.() -> Unit) {
    Surface(modifier.fillMaxWidth(), shape = RoundedCornerShape(7.dp), color = Panel,
        border = BorderStroke(1.dp, Border)) {
        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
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
            drawRoundRect(androidx.compose.ui.graphics.Color(0xFF0E151F),cornerRadius=androidx.compose.ui.geometry.CornerRadius(12*k))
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
