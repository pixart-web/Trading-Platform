package pt.pocketalpha

import android.content.Context
import kotlinx.serialization.json.*
import java.time.Instant
import org.junit.Assert.*
import pt.pocketalpha.core.Candle
import pt.pocketalpha.local.*
import pt.pocketalpha.workspace.*

/** Synthetic fixture only: shared Python forecast -> native strategy -> risk -> future fill. */
fun verifyEmbeddedPaper(context: Context, text: String) {
    val root = Json.parseToJsonElement(text).jsonObject
    assertEquals("SYNTHETIC_ENGINEERING_FIXTURE",root.getValue("origin").jsonPrimitive.content)
    val bars = Json.decodeFromJsonElement<List<Candle>>(root.getValue("history"))
    val events = root.getValue("events").jsonArray
    val at = events.first().jsonObject.getValue("at").jsonPrimitive.content
    val intelligence = PaperIntelligence(context)
    val forecast = intelligence.forecast(bars,at,"BTC-EUR")
    assertEquals("AVAILABLE",forecast.getValue("status").jsonPrimitive.content)
    assertEquals("UNCALIBRATED",forecast.getValue("calibration").jsonPrimitive.content)
    val expectedForecast = root.getValue("forecast").jsonObject
    for (field in listOf("expected_return","expected_low","expected_high"))
        assertEquals(0,Decimal80.read(expectedForecast.getValue(field).jsonPrimitive.content).compareTo(Decimal80.read(forecast.getValue(field).jsonPrimitive.content)))
    val policy=LocalPolicy("local-public-paper-2","10","10","5","5","0.05","0.01","0.00000001","0.00000001","1","100","0.10","0.10","0.03",7200,"20",10800,false)
    val engine=FinancialKernel(policy)
    var book=engine.genesis("50",at)
    val review=intelligence.review(bars,book,forecast,TrendMemory(intelligence.definition("BTC-EUR").key()),at)
    assertEquals("ENTER_LONG",review.action)
    val q=requireNotNull(PaperSizing.quantity(review,book,policy))
    assertEquals(0,Decimal80.read(root.getValue("quantity").jsonPrimitive.content).compareTo(Decimal80.read(q)))
    events.forEachIndexed { index,item ->
        val row=item.jsonObject;val bar=Json.decodeFromJsonElement<Candle>(row.getValue("bar"))
        val now=row.getValue("at").jsonPrimitive.content
        book=engine.apply(book,PaperCommand("bar-$index",now,"BAR",price=bar.close,quoteClose=bar.close_time,barOpen=bar.open_time,volume=bar.volume))
        if (index==0) book=engine.apply(book,PaperCommand("research-entry",now,"ORDER","BUY",q,bar.close,bar.close_time))
        if (index<2) assertEquals("50",book.cash)
    }
    val expected=root.getValue("expected").jsonObject
    for ((field,value) in mapOf("cash" to book.cash,"quantity" to book.quantity,"basis" to book.basis,"fees" to book.fees,"realized" to book.realized))
        assertEquals("exact $field",0,Decimal80.read(expected.getValue(field).jsonPrimitive.content).compareTo(Decimal80.read(value)))
    assertEquals("FILLED",book.reason)
    val next=Instant.parse(book.at).plusSeconds(86400).toString()
    val rolled=engine.apply(book,PaperCommand("cancel-next-day",next,"CANCEL"))
    val barAt=Instant.parse(next).plusSeconds(1)
    val lastMark=requireNotNull(book.lastMark)
    val daily=engine.apply(rolled,PaperCommand("new-day",barAt.toString(),"BAR",price=lastMark,
        quoteClose=barAt.toString(),barOpen=barAt.minusSeconds(3600).toString(),volume="0"))
    val expectedDaily=Decimal80.add(Decimal80.read(book.cash),Decimal80.mul(Decimal80.read(book.quantity),Decimal80.read(lastMark)))
    assertEquals(0,expectedDaily.compareTo(Decimal80.read(daily.dailyStart)))
    assertEquals(book.highWater,daily.highWater)
}
