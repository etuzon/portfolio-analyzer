"""Curated discovery labels, not a promise of market-data subscription coverage.

Symbols were checked against the quote provider's exact chart metadata on
20/11/2026. TA-125's former TA-100 identity is documented by TASE index 137:
https://market.tase.co.il/en/market_data/index/137/about
Selecting an alias never rewrites an already saved instrument.
"""
from copy import deepcopy


def _row(key, kind, symbol, label, hebrew, aliases=(), **extra):
    return {"id": key, "type": kind, "symbol": symbol, "label": label,
            "label_he": hebrew, "aliases": list(aliases), **extra}


CATALOG = (
    _row("usd-ils", "fx", "USD/ILS", "US dollar / Israeli shekel", "דולר אמריקאי / שקל ישראלי", ["USDILS", "דולר", "שקל"]),
    _row("eur-ils", "fx", "EUR/ILS", "Euro / Israeli shekel", "אירו / שקל ישראלי", ["EURILS", "יורו", "אירו", "שקל"]),
    _row("gbp-ils", "fx", "GBP/ILS", "British pound / Israeli shekel", "לירה שטרלינג / שקל ישראלי", ["GBPILS", "פאונד", "שטרלינג"]),
    _row("eur-usd", "fx", "EUR/USD", "Euro / US dollar", "אירו / דולר אמריקאי", ["EURUSD", "יורו", "דולר"]),
    _row("gbp-usd", "fx", "GBP/USD", "British pound / US dollar", "לירה שטרלינג / דולר אמריקאי", ["GBPUSD", "פאונד", "שטרלינג"]),
    _row("usd-jpy", "fx", "USD/JPY", "US dollar / Japanese yen", "דולר אמריקאי / ין יפני", ["USDJPY", "ין", "יפן"]),
    _row("sp500", "index", "^GSPC", "S&P 500", "S&P 500", ["SP500", "SPX", "S&P500", "אס אנד פי", "סנופי"]),
    _row("nasdaq-composite", "index", "^IXIC", "Nasdaq Composite", "נאסד״ק קומפוזיט", ["Nasdaq", "IXIC", "נאסדק", "נאסדאק"]),
    _row("nasdaq100", "index", "^NDX", "Nasdaq 100", "נאסד״ק 100", ["NDX", "NASDAQ100", "נאסדק100", "נאסדאק100"]),
    _row("dow-jones", "index", "^DJI", "Dow Jones Industrial Average", "דאו ג׳ונס", ["Dow", "DJIA", "DJI", "דאו", "דאו גונס"]),
    _row("russell2000", "index", "^RUT", "Russell 2000", "ראסל 2000", ["RUT", "Russell2000", "ראסל"]),
    _row("ftse100", "index", "^FTSE", "FTSE 100", "פוטסי 100", ["FTSE100", "London", "UK", "בריטניה", "לונדון"]),
    _row("dax", "index", "^GDAXI", "DAX", "דאקס", ["Germany", "GDAXI", "גרמניה", "דקס"]),
    _row("cac40", "index", "^FCHI", "CAC 40", "קאק 40", ["CAC40", "France", "FCHI", "צרפת", "פריז"]),
    _row("euro-stoxx50", "index", "^STOXX50E", "Euro Stoxx 50", "יורו סטוקס 50", ["STOXX50", "Europe", "אירופה", "סטוקס"]),
    _row("nikkei225", "index", "^N225", "Nikkei 225", "ניקיי 225", ["Nikkei", "N225", "Japan", "יפן", "ניקיי"]),
    _row("hang-seng", "index", "^HSI", "Hang Seng", "האנג סנג", ["HSI", "Hong Kong", "הונג קונג", "האנגסנג"]),
    _row("shanghai-composite", "index", "000001.SS", "Shanghai Composite", "שנגחאי קומפוזיט", ["SSE", "China", "Shanghai", "סין", "שנגחאי"]),
    _row("sensex", "index", "^BSESN", "BSE Sensex", "סנסקס", ["BSESN", "India", "Sensex", "הודו"]),
    _row("nifty50", "index", "^NSEI", "Nifty 50", "ניפטי 50", ["NSEI", "Nifty50", "India", "הודו", "ניפטי"]),
    _row("asx200", "index", "^AXJO", "S&P/ASX 200", "S&P/ASX 200", ["ASX200", "AXJO", "Australia", "אוסטרליה"]),
    _row("tsx-composite", "index", "^GSPTSE", "S&P/TSX Composite", "S&P/TSX קומפוזיט", ["TSX", "Canada", "GSPTSE", "קנדה", "טורונטו"]),
    _row("ta35", "index", "TA35.TA", "TA-35", "ת״א-35", ["TA35", "TLV35", "TA 35", "תא35", "תא 35", "ת״א35", "תל אביב35"]),
    _row("ta90", "index", "TA90.TA", "TA-90", "ת״א-90", ["TA90", "TLV90", "TA 90", "תא90", "תא 90", "ת״א90"]),
    _row("ta125", "index", "^TA125.TA", "TA-125 (formerly TA-100)", "ת״א-125 (לשעבר ת״א-100)",
         ["TA125", "TLV125", "TA100", "TLV100", "TA 100", "תא125", "תא100", "תא 100", "ת״א100", "ת״א-100"],
         description="TA-100 expanded to TA-125 in 2017. This selects the current TA-125 index, not a separate TA-100 quote.",
         description_he="ת״א-100 הורחב לת״א-125 בשנת 2017. הבחירה היא במדד ת״א-125 הנוכחי, ולא בשער נפרד לת״א-100."),
    _row("gold-futures", "commodity", "GC=F", "Gold futures", "חוזים עתידיים על זהב", ["Gold", "זהב", "GC"], unit="per troy ounce", unit_he="לאונקיית טרוי"),
    _row("silver-futures", "commodity", "SI=F", "Silver futures", "חוזים עתידיים על כסף", ["Silver", "כסף", "SI"], unit="per troy ounce", unit_he="לאונקיית טרוי"),
    _row("wti-futures", "commodity", "CL=F", "WTI crude oil futures", "חוזים עתידיים על נפט WTI", ["Oil", "WTI", "Crude", "נפט", "CL"], unit="per barrel", unit_he="לחבית"),
    _row("brent-futures", "commodity", "BZ=F", "Brent crude oil futures", "חוזים עתידיים על נפט ברנט", ["Oil", "Brent", "נפט", "ברנט", "BZ"],
         description="NYMEX financial futures quote; not a spot oil price.", description_he="ציטוט לחוזה פיננסי עתידי ב־NYMEX; זה אינו מחיר נפט מיידי.", unit="per barrel", unit_he="לחבית"),
    _row("natural-gas-futures", "commodity", "NG=F", "Natural gas futures", "חוזים עתידיים על גז טבעי", ["Gas", "Natural gas", "גז", "גז טבעי", "NG"], unit="per MMBtu", unit_he="למיליון יחידות חום בריטיות"),
    _row("copper-futures", "commodity", "HG=F", "Copper futures", "חוזים עתידיים על נחושת", ["Copper", "נחושת", "HG"], unit="per pound", unit_he="לליברה"),
    _row("platinum-futures", "commodity", "PL=F", "Platinum futures", "חוזים עתידיים על פלטינה", ["Platinum", "פלטינה", "PL"], unit="per troy ounce", unit_he="לאונקיית טרוי"),
    _row("palladium-futures", "commodity", "PA=F", "Palladium futures", "חוזים עתידיים על פלדיום", ["Palladium", "פלדיום", "PA"], unit="per troy ounce", unit_he="לאונקיית טרוי"),
)


def banner_catalog():
    return {"as_of": "2026-11-20", "items": deepcopy(list(CATALOG))}


def catalog_item(symbol, kind):
    """Only an exact selected identity matches; aliases are UI search aids."""
    return next((deepcopy(row) for row in CATALOG if row["symbol"] == symbol and row["type"] == kind), None)
