# CBOE Put/Call Ratio Scraper

A Python-based scraper that fetches put/call volume data for specific tickers from CBOE's public API and outputs results to CSV.

## Features

✅ Fetches put/call volume for specific tickers  
✅ Outputs CSV with schema: Date, Ticker, PutVolume, CallVolume, PutCallRatio  
✅ Uses CBOE's public API endpoints  
✅ Includes error handling and retry logic  
✅ Rate limiting to respect API limits  
✅ Configurable via `config.json`  
✅ Logging for debugging and monitoring  

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Edit `config.json` to customize:

```json
{
  "tickers": ["SPY", "QQQ", "AAPL"],
  "output_file": "data/cboe_data.csv",
  "start_date": "2024-01-01",
  "max_retries": 3,
  "retry_delay": 2,
  "request_timeout": 15,
  "rate_limit_delay": 1
}
```

## Usage

### Fetch data for today:
```bash
python scraper.py
```

### Fetch historical data:
```bash
python scraper.py --start-date 2024-01-01 --end-date 2024-12-31
```

### Fetch specific tickers:
```bash
python scraper.py --tickers SPY QQQ AAPL
```

## Output

The scraper generates a CSV file with the following columns:

| Column | Description |
|--------|-------------|
| Date | Trading date (YYYY-MM-DD) |
| Ticker | Stock ticker symbol |
| PutVolume | Total put volume |
| CallVolume | Total call volume |
| PutCallRatio | Put/Call ratio (PutVolume / CallVolume) |

### Example Output

```csv
Date,Ticker,PutVolume,CallVolume,PutCallRatio
2024-01-01,SPY,1234567,2345678,0.526
2024-01-01,QQQ,987654,1876543,0.525
2024-01-01,AAPL,543210,876543,0.620
```

## API Endpoints

This scraper uses CBOE's public API:

- **Delayed Quotes**: `https://cdn.cboe.com/api/global/delayed_quotes/options/{TICKER}.json`

## Error Handling

- Automatic retry logic with exponential backoff
- Graceful handling of API errors
- Logging of all errors and warnings
- Validation of data before writing to CSV

## Logging

Logs are written to `logs/scraper.log` with timestamps and log levels (DEBUG, INFO, WARNING, ERROR).

## Rate Limiting

The scraper includes rate limiting to respect CBOE's API. Default delay between requests: 1 second.

## License

MIT
