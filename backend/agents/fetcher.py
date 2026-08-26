import time
import httpx
from backend.graph.state import AgentState
from backend.cache.redis_client import cache_get, cache_set, cache_key_filing

EDGAR_HEADERS = {
    "User-Agent": "SEC Analyst Portfolio Project saichethannayini@gmail.com",
    "Accept": "application/json"
}

def get_company_cik(ticker: str) -> str | None:
    """Convert ticker symbol to SEC CIK number."""
    url = f"https://efts.sec.gov/LATEST/search-index?q=%22{ticker}%22&dateRange=custom&startdt=2020-01-01&forms=10-K"
    try:
        response = httpx.get(
            f"https://data.sec.gov/submissions/CIK{ticker}.json",
            headers=EDGAR_HEADERS,
            timeout=15
        )
        if response.status_code == 200:
            data = response.json()
            return data.get("cik_str", "").zfill(10)
    except Exception:
        pass

    # Fallback — search by ticker
    try:
        response = httpx.get(
            "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany"
            f"&company={ticker}&type=10-K&dateb=&owner=include&count=1&search_text=&output=atom",
            headers=EDGAR_HEADERS,
            timeout=15
        )
    except Exception:
        pass
    return None

def get_cik_from_tickers() -> dict:
    """Get CIK mapping from SEC's official ticker->CIK file."""
    try:
        response = httpx.get(
            "https://www.sec.gov/files/company_tickers.json",
            headers=EDGAR_HEADERS,
            timeout=15
        )
        if response.status_code == 200:
            data = response.json()
            return {
                v["ticker"].upper(): str(v["cik_str"]).zfill(10)
                for v in data.values()
            }
    except Exception:
        pass
    return {}

def fetch_filing_text(cik: str, filing_type: str, year: int) -> dict | None:
    """Fetch actual filing text from SEC EDGAR."""
    cache_key = cache_key_filing(cik, filing_type, year)
    cached = cache_get(cache_key)
    if cached:
        print(f"[Fetcher] Cache hit for {filing_type} {year}")
        return cached

    try:
        submissions_url = f"https://data.sec.gov/submissions/CIK{cik}.json"
        response = httpx.get(submissions_url, headers=EDGAR_HEADERS, timeout=20)
        if response.status_code != 200:
            return None

        data = response.json()
        filings = data.get("filings", {}).get("recent", {})

        forms = filings.get("form", [])
        dates = filings.get("filingDate", [])
        accession_numbers = filings.get("accessionNumber", [])

        target_filings = []
        for i, form in enumerate(forms):
            if form == filing_type:
                filing_year = int(dates[i][:4])
                if filing_year == year or filing_year == year - 1:
                    target_filings.append({
                        "accession": accession_numbers[i].replace("-", ""),
                        "date": dates[i],
                        "year": filing_year
                    })

        if not target_filings:
            return None

        filing = target_filings[0]
        accession = filing["accession"]
        filing_index_url = (
            f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"
            f"{accession}/{accession}-index.json"
        )

        index_response = httpx.get(
            filing_index_url, headers=EDGAR_HEADERS, timeout=20
        )
        if index_response.status_code != 200:
            return None

        index_data = index_response.json()
        files = index_data.get("directory", {}).get("item", [])

        text_file = None
        for f in files:
            name = f.get("name", "").lower()
            if name.endswith(".htm") and "r" not in name[:3]:
                text_file = f.get("name")
                break
            if name.endswith(".txt") and text_file is None:
                text_file = f.get("name")

        if not text_file:
            return None

        doc_url = (
            f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"
            f"{accession}/{text_file}"
        )
        doc_response = httpx.get(doc_url, headers=EDGAR_HEADERS, timeout=30)

        if doc_response.status_code != 200:
            return None

        import re
        text = doc_response.text
        text = re.sub(r'<[^>]+>', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()
        text = text[:150000]

        result = {
            "ticker": cik,
            "filing_type": filing_type,
            "year": filing["year"],
            "date": filing["date"],
            "text": text,
            "url": doc_url
        }

        cache_set(cache_key, result)
        return result

    except Exception as e:
        print(f"[Fetcher] Error fetching {filing_type} {year}: {e}")
        return None


def fetcher_agent(state: AgentState) -> AgentState:
    t0 = time.time()
    print(f"[Fetcher] Fetching filings for {state['ticker']}")

    ticker_map = get_cik_from_tickers()
    cik = ticker_map.get(state["ticker"].upper())

    if not cik:
        state["errors"].append(f"Could not find CIK for ticker {state['ticker']}")
        state["raw_filings"] = []
        state["filing_metadata"] = []
        return state

    print(f"[Fetcher] CIK for {state['ticker']}: {cik}")

    raw_filings = []
    filing_metadata = []

    for filing_type, year in zip(
        state["filing_types_needed"],
        state["years_needed"]
    ):
        print(f"[Fetcher] Fetching {filing_type} for year {year}...")
        filing = fetch_filing_text(cik, filing_type, year)

        if filing:
            raw_filings.append(filing["text"])
            filing_metadata.append({
                "filing_type": filing_type,
                "year": filing["year"],
                "date": filing["date"],
                "url": filing["url"]
            })
            print(f"[Fetcher] Got {len(filing['text'])} chars for {filing_type} {year}")
        else:
            state["errors"].append(f"Could not fetch {filing_type} for {year}")

    state["raw_filings"] = raw_filings
    state["filing_metadata"] = filing_metadata

    elapsed = time.time() - t0
    state["agent_timings"]["fetcher"] = elapsed
    print(f"[Fetcher] Done in {elapsed:.2f}s — {len(raw_filings)} filings fetched")

    return state