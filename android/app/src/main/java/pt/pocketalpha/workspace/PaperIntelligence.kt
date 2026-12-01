package pt.pocketalpha.workspace

import android.content.Context
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.serialization.json.*
import java.math.BigDecimal
import java.math.RoundingMode
import java.time.Instant
import javax.inject.Inject
import javax.inject.Singleton
import pt.pocketalpha.core.Candle
import pt.pocketalpha.local.*

@Singleton class PaperIntelligence @Inject constructor(@ApplicationContext private val context: Context) {
    fun forecast(candles: List<Candle>, at: String, market: String): JsonObject {
        synchronized(Python::class.java) { if (!Python.isStarted()) Python.start(AndroidPlatform(context)) }
        val result = Python.getInstance().getModule("pocket_alpha.portable.intelligence")
            .callAttr("forecast_json",Json.encodeToString(candles),at,market).toString()
        require(result.length <= 60000)
        return Json.parseToJsonElement(result).jsonObject
    }
    fun outcome(prediction: JsonObject, bar: Candle, at: String): JsonObject {
        val result=Python.getInstance().getModule("pocket_alpha.portable.intelligence")
            .callAttr("outcome_json",prediction.toString(),Json.encodeToString(bar),at).toString()
        return Json.parseToJsonElement(result).jsonObject
    }
    fun definition(market: String) = TrendDefinition("paper-drift-trend-1",market,market.substringBeforeLast("-"),
        "coinbase-exchange-public","1h","4H","historical-drift-normal-1","technical-1.0.0",
        20,50,"0.001","0.001","0.10",7200)
    fun review(candles: List<Candle>, state: LocalBook, forecast: JsonObject, memory: TrendMemory, at: String): TrendReview {
        val market = candles.last().market_id
        val d = definition(market)
        val closes = candles.map { CausalClose(it.close,it.close_time,it.received_at) }
        fun sma(period: Int) = LocalIndicators.calculate(closes,period,"SMA",at).last().value
        val projection = if (forecast.getValue("status").jsonPrimitive.content == "AVAILABLE") listOf(TrendForecastProjection(
            forecast.getValue("forecast_id").jsonPrimitive.content,market,d.asset,"1h","4H",d.modelVersion,d.featureVersion,"AVAILABLE",
            forecast.getValue("generated_at").jsonPrimitive.content,forecast.getValue("expires_at").jsonPrimitive.content,
            forecast.getValue("expected_return").jsonPrimitive.content)) else emptyList()
        return LocalTrendReview.evaluate(d,TrendInput(at,candles.map { TrendBar(it.market_id,it.source,it.timeframe,it.close,it.close_time,it.received_at) },
            TrendTechnical(market,d.source,"1h",d.featureVersion,candles.last().close_time,
                candles.maxOf { Instant.parse(it.received_at) }.toString(),listOf(sma(20)),listOf(sma(50))),projection,state.quantity,memory))
    }
}

/** Portfolio sizing, separate from signal selection and independently rechecked by the ledger risk gate. */
object PaperSizing {
    fun quantity(review: TrendReview, book: LocalBook, policy: LocalPolicy): String? {
        if (review.action == "NO_TRADE" || book.pending != null) return null
        val price = review.referencePrice?.let(Decimal80::read) ?: return null
        val q = if (review.action == "EXIT_LONG") Decimal80.read(book.quantity) else {
            if (Decimal80.read(book.quantity).signum() > 0) return null
            val expected = review.expectedReturn?.let(Decimal80::read) ?: return null
            val costs = Decimal80.div(Decimal80.mul(BigDecimal(2),Decimal80.add(Decimal80.add(Decimal80.read(policy.fee),
                Decimal80.div(Decimal80.read(policy.spread),BigDecimal(2))),Decimal80.add(Decimal80.read(policy.slippage),Decimal80.read(policy.impact)))),BigDecimal(10000))
            if (expected <= Decimal80.add(costs,BigDecimal("0.001"))) return null
            val equity = Decimal80.add(Decimal80.read(book.cash),Decimal80.mul(Decimal80.read(book.quantity),price))
            val cash = Decimal80.sub(Decimal80.read(book.cash),Decimal80.mul(equity,BigDecimal("0.20"))).max(BigDecimal.ZERO)
            val budget = cash.min(Decimal80.mul(equity,Decimal80.read(policy.maximumExposure).min(BigDecimal("0.10")))).min(Decimal80.read(policy.maximumOrder))
            val adverse = Decimal80.div(Decimal80.add(Decimal80.div(Decimal80.read(policy.spread),BigDecimal(2)),
                Decimal80.add(Decimal80.read(policy.slippage),Decimal80.read(policy.impact))),BigDecimal(10000))
            val unit = Decimal80.mul(Decimal80.mul(Decimal80.mul(price,Decimal80.add(BigDecimal.ONE,Decimal80.read(policy.collar))),
                Decimal80.add(BigDecimal.ONE,adverse)),Decimal80.add(BigDecimal.ONE,Decimal80.div(Decimal80.read(policy.fee),BigDecimal(10000))))
            Decimal80.div(budget,unit)
        }
        val step = Decimal80.read(policy.step)
        val rounded = Decimal80.mul(Decimal80.div(q,step).setScale(0,RoundingMode.FLOOR),step)
        if (rounded < Decimal80.read(policy.minimumQuantity) || Decimal80.mul(rounded,price) < Decimal80.read(policy.minimumNotional)) return null
        return Decimal80.text(rounded)
    }
}
