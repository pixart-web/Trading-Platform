package pt.pocketalpha

import androidx.test.platform.app.InstrumentationRegistry
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import org.junit.Assert.*
import org.junit.Test

/** Entirely synthetic, no network/credentials/order path. Exercises the packaged shared service. */
class MarketObservationAndroidTest {
    @Test fun allVenuesUseSharedExactReadOnlyNormalization() {
        val context=InstrumentationRegistry.getInstrumentation().targetContext
        synchronized(Python::class.java) {if(!Python.isStarted()) Python.start(AndroidPlatform(context))}
        val builtins=Python.getInstance().getModule("builtins")
        val namespace=builtins.callAttr("dict")
        val script="""
import json
from pocket_alpha.portable.market_observations import Observations
received='2026-01-02T00:00:00+00:00'
def get(url):
    if 'depth' in url or 'book' in url:
        value={'bids':[['100','2']],'asks':[['101','3']],'time':1767312000000,'sequence':'1'}
    elif url.endswith('/ticker'):
        value={'price':'110','time':received}
    elif 'binance' in url:
        value={'symbol':'BTCUSDT','lastPrice':'110','openPrice':'100','highPrice':'120','lowPrice':'90','volume':'50','closeTime':1767312000000}
    elif 'kucoin' in url:
        value={'symbol':'BTC-USDT','last':'110','high':'120','low':'90','vol':'23975.55691288163490078462','changeRate':'0.1','changePrice':'10','time':1767312000000}
    else:
        value={'last':'110','open':'100','high':'120','low':'90','volume':'50'}
    return json.dumps({'code':'200000','data':value} if 'kucoin' in url else value).encode(),received
for venue,symbol in [('coinbase','BTC-EUR'),('binance','BTC-USDT'),('kucoin','BTC-USDT')]:
    state=Observations(get).run('snapshot',venue,symbol,'1h')
    assert state['errors']=={},state['errors']
    assert state['stats']['change_pct']=='10.0000'
    assert state['book']['bids_notional']=='200'
    assert state['book']['spread_bps']=='99.5025'
from pocket_alpha.portable.charting import analyze
from datetime import datetime,timezone,timedelta
start=datetime(2026,1,1,tzinfo=timezone.utc)
bars=[]
for i in range(60):
    bars.append(dict(market_id='BTC-EUR',timeframe='1h',source='coinbase-public',open_time=(start+timedelta(hours=i)).isoformat(),close_time=(start+timedelta(hours=i+1)).isoformat(),received_at=(start+timedelta(hours=i+2)).isoformat(),open=str(100+i),high=str(102+i),low=str(99+i),close=str(101+i),volume='10'))
chart=analyze(bars,'BTC-EUR','1h','coinbase-public','2026-02-01T00:00:00Z')
sma=next(row for row in chart['indicators'] if row['kind']=='SMA')
assert sma['points'][19]['features'][0]['value']=='110.5'
assert sma['points'][18]['features'][0]['value'] is None
qualified='SYNTHETIC_3_VENUES_EXACT'
""".trimIndent()
        builtins.callAttr("exec",script,namespace)
        assertEquals("SYNTHETIC_3_VENUES_EXACT",namespace.callAttr("get","qualified").toString())
    }
}
