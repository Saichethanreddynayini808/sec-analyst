import time
import re
import httpx
from backend.graph.state import AgentState
from backend.cache.redis_client import cache_get, cache_set, cache_key_filing

EDGAR_HEADERS = {
    "User-Agent": "SEC Analyst Portfolio Project saichethannayini@gmail.com",
    "Accept": "application/json"
}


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
    except Exception as e:
        print(f"[Fetcher] Error getting ticker map: {e}")
    return {}


def fetch_filing_text(cik: str, filing_type: str, year: int) -> dict | None:
    """Fetch actual filing text from SEC EDGAR using primaryDocument."""
    cache_key = cache_key_filing(cik, filing_type, year)
    cached = cache_get(cache_key)
    if cached:
        print(f"[Fetcher] Cache hit for {filing_type} {year}")
        return cached

    try:
        submissions_url = f"https://data.sec.gov/submissions/CIK{cik}.json"
        response = httpx.get(
            submissions_url,
            headers=EDGAR_HEADERS,
            timeout=30
        )
        if response.status_code != 200:
            print(f"[Fetcher] Submissions API returned {response.status_code}")
            return None

        data = response.json()
        filings = data.get("filings", {}).get("recent", {})

        forms = filings.get("form", [])
        dates = filings.get("filingDate", [])
        accession_numbers = filings.get("accessionNumber", [])
        primary_docs = filings.get("primaryDocument", [])

        for i, form in enumerate(forms):
            if form != filing_type:
                continue
            filing_year = int(dates[i][:4])
            if abs(filing_year - year) > 1:
                continue

            accession = accession_numbers[i].replace("-", "")
            primary_doc = primary_docs[i] if i < len(primary_docs) else ""
            cik_int = int(cik)

            if not primary_doc:
                continue

            doc_url = (
                f"https://www.sec.gov/Archives/edgar/data/"
                f"{cik_int}/{accession}/{primary_doc}"
            )

            print(f"[Fetcher] Downloading: {doc_url[:80]}...")

            doc_response = httpx.get(
                doc_url,
                headers={**EDGAR_HEADERS, "Accept": "text/html,application/xhtml+xml"},
                timeout=60,
                follow_redirects=True
            )

            if doc_response.status_code != 200:
                print(f"[Fetcher] Doc returned {doc_response.status_code}")
                continue

            text = doc_response.text
            text = re.sub(r'<[^>]+>', ' ', text)
            text = re.sub(r'&[a-z]+;', ' ', text)
            text = re.sub(r'\s+', ' ', text).strip()
            text = text[:150000]

            if len(text) < 1000:
                print(f"[Fetcher] Text too short ({len(text)} chars) — skipping")
                continue

            result = {
                "ticker": cik,
                "filing_type": filing_type,
                "year": filing_year,
                "date": dates[i],
                "text": text,
                "url": doc_url
            }

            cache_set(cache_key, result)
            print(f"[Fetcher] Got {len(text)} chars for {filing_type} {filing_year}")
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
        else:
            state["errors"].append(
                f"Could not fetch {filing_type} for {year}"
            )

    state["raw_filings"] = raw_filings
    state["filing_metadata"] = filing_metadata

    elapsed = time.time() - t0
    state["agent_timings"]["fetcher"] = elapsed
    print(f"[Fetcher] Done in {elapsed:.2f}s — {len(raw_filings)} filings fetched")

    return state