package pt.pocketalpha

import kotlinx.serialization.json.*
import java.time.Instant
import org.junit.Assert.*
import org.junit.Test
import pt.pocketalpha.local.*

class OperationalKernelTest {
    private val policy=LocalPolicy("local-public-paper-2","10","10","5","5","0.05","0.01","0.00000001","0.00000001","1","100","0.10","0.10","0.03",7200,"20",10800,false)
    @Test fun fiftyEuroFutureFillAndUtcRolloverMatchPythonOracle() {
        val root=Json.parseToJsonElement(requireNotNull(javaClass.getResource("/operational-paper-golden.json")).readText()).jsonObject
        val events=root.getValue("events").jsonArray
        val engine=FinancialKernel(policy)
        var state=engine.genesis("50",events.first().jsonObject.getValue("at").jsonPrimitive.content)
        events.forEachIndexed { index,item ->
            val row=item.jsonObject;val b=row.getValue("bar").jsonObject;val at=row.getValue("at").jsonPrimitive.content
            state=engine.apply(state,PaperCommand("bar-$index",at,"BAR",price=b.getValue("close").jsonPrimitive.content,quoteClose=b.getValue("close_time").jsonPrimitive.content,barOpen=b.getValue("open_time").jsonPrimitive.content,volume=b.getValue("volume").jsonPrimitive.content))
            if (index==0) state=engine.apply(state,PaperCommand("entry",at,"ORDER","BUY",root.getValue("quantity").jsonPrimitive.content,b.getValue("close").jsonPrimitive.content,b.getValue("close_time").jsonPrimitive.content))
            if (index<2) assertEquals("50",state.cash)
        }
        val expected=root.getValue("expected").jsonObject
        for ((key,value) in mapOf("cash" to state.cash,"quantity" to state.quantity,"basis" to state.basis,"fees" to state.fees,"realized" to state.realized))
            assertEquals(0,Decimal80.read(expected.getValue(key).jsonPrimitive.content).compareTo(Decimal80.read(value)))
        val now=Instant.parse(state.at).plusSeconds(86400)
        val last=requireNotNull(state.lastMark)
        val rolled=engine.apply(state,PaperCommand("next-day",now.toString(),"BAR",price=last,quoteClose=now.toString(),barOpen=now.minusSeconds(3600).toString(),volume="0"))
        assertEquals(0,Decimal80.add(Decimal80.read(state.cash),Decimal80.mul(Decimal80.read(state.quantity),Decimal80.read(last))).compareTo(Decimal80.read(rolled.dailyStart)))
        assertEquals(state.highWater,rolled.highWater)
        assertEquals(state.cash,rolled.cash)
    }
    @Test fun invalidLifetimeAndExpiredPendingOrdersCannotPretendToFill() {
        assertThrows(IllegalArgumentException::class.java) { policy.copy(lifetime=3600).validate() }
        val engine=FinancialKernel(policy)
        val start="2026-01-01T10:00:01Z"
        val book=engine.apply(engine.genesis("50",start),PaperCommand("manual",start,"ORDER","BUY","0.01","100",start))
        assertNotNull(book.pending)
        val expired=engine.apply(book,PaperCommand("timer",Instant.parse(start).plusSeconds(10800).toString(),"TIMER"))
        assertNull(expired.pending)
        assertEquals("50",expired.cash)
        assertEquals("ORDER_LIFETIME",expired.reason)
        val legacy=FinancialKernel(policy.copy(version="local-public-conservative-1",lifetime=3600))
        val old=legacy.apply(legacy.genesis("50",start),PaperCommand("manual",start,"ORDER","BUY","0.01","100",start))
        val result=legacy.apply(old,PaperCommand("future","2026-01-01T12:00:01Z","BAR",price="100",quoteClose="2026-01-01T12:00:00Z",barOpen="2026-01-01T11:00:00Z",volume="100"))
        assertEquals("ORDER_LIFETIME",result.reason)
        assertEquals("50",result.cash)
    }
}
