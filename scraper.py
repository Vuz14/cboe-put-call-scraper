#!/usr/bin/env python3
"""
CBOE Put/Call Ratio Scraper

Fetches put/call volume data for specific tickers from CBOE's public API
and outputs results to CSV with columns: Date, Ticker, PutVolume, CallVolume, PutCallRatio

Usage:
    python scraper.py                              # Fetch today's data
    python scraper.py --start-date 2024-01-01    # Fetch historical data
    python scraper.py --tickers SPY QQQ AAPL     # Fetch specific tickers
"""

import json
import logging
import os
import sys
import time
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, List, Tuple

import requests
import pandas as pd
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry


# ============================================================================
# CONFIGURATION
# ============================================================================

DEFAULT_CONFIG_FILE = "config.json"
LOG_DIR = "logs"
DATA_DIR = "data"

# Ensure directories exist
Path(LOG_DIR).mkdir(exist_ok=True)
Path(DATA_DIR).mkdir(exist_ok=True)


# ============================================================================
# LOGGING SETUP
# ============================================================================

def setup_logging(log_file: str, log_level: str) -> logging.Logger:
    """Initialize logging configuration."""
    logger = logging.getLogger("CBOEScraper")
    logger.setLevel(getattr(logging, log_level))

    # File handler
    fh = logging.FileHandler(log_file)
    fh.setLevel(getattr(logging, log_level))

    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(getattr(logging, log_level))

    # Formatter
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)

    logger.addHandler(fh)
    logger.addHandler(ch)

    return logger


# ============================================================================
# API CLIENT
# ============================================================================

class CBOEClient:
    """CBOE API client with retry logic and rate limiting."""

    BASE_URL = "https://cdn.cboe.com/api/global/delayed_quotes/options"

    def __init__(
        self,
        max_retries: int = 3,
        retry_delay: float = 2.0,
        request_timeout: float = 15.0,
        rate_limit_delay: float = 1.0,
        logger: Optional[logging.Logger] = None,
    ):
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.request_timeout = request_timeout
        self.rate_limit_delay = rate_limit_delay
        self.logger = logger or logging.getLogger("CBOEScraper")
        self.session = self._create_session()
        self.last_request_time = 0

    def _create_session(self) -> requests.Session:
        """Create a requests session with retry strategy."""
        session = requests.Session()
        retry_strategy = Retry(
            total=self.max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

    def _apply_rate_limit(self):
        """Apply rate limiting between requests."""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - elapsed)
        self.last_request_time = time.time()

    def fetch_options_data(self, ticker: str) -> Optional[Dict]:
        """Fetch options data for a specific ticker.

        Args:
            ticker: Stock ticker symbol (e.g., 'SPY')

        Returns:
            Dictionary with options data or None if request fails
        """
        self._apply_rate_limit()
        url = f"{self.BASE_URL}/{ticker.upper()}.json"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        try:
            self.logger.debug(f"Fetching data from {url}")
            response = self.session.get(
                url, headers=headers, timeout=self.request_timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to fetch data for {ticker}: {e}")
            return None


# ============================================================================
# DATA PROCESSOR
# ============================================================================

class PutCallProcessor:
    """Process CBOE options data and calculate put/call ratios."""

    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger("CBOEScraper")

    def process_ticker_data(
        self, ticker: str, options_data: Dict
    ) -> Optional[Dict]:
        """Extract put/call volumes and calculate ratio.

        Args:
            ticker: Stock ticker symbol
            options_data: Raw data from CBOE API

        Returns:
            Dictionary with Date, Ticker, PutVolume, CallVolume, PutCallRatio
            or None if data is invalid
        """
        try:
            if not options_data or "data" not in options_data:
                self.logger.warning(f"Invalid data structure for {ticker}")
                return None

            data = options_data["data"]
            if not data or "options" not in data:
                self.logger.warning(f"No options data for {ticker}")
                return None

            options = data["options"]
            put_volume = 0
            call_volume = 0

            # Sum volumes by option type
            for option in options:
                volume = float(option.get("volume", 0))
                option_type = option.get("option", "").upper()

                # Determine if call or put based on option code (ends with C or P)
                if option_type.endswith("P"):
                    put_volume += volume
                elif option_type.endswith("C"):
                    call_volume += volume

            # Calculate ratio
            if call_volume == 0:
                put_call_ratio = 0.0
                self.logger.warning(f"Zero call volume for {ticker}")
            else:
                put_call_ratio = round(put_volume / call_volume, 4)

            # Get current date
            current_date = datetime.now().strftime("%Y-%m-%d")

            return {
                "Date": current_date,
                "Ticker": ticker,
                "PutVolume": int(put_volume),
                "CallVolume": int(call_volume),
                "PutCallRatio": put_call_ratio,
            }

        except Exception as e:
            self.logger.error(f"Error processing data for {ticker}: {e}")
            return None


# ============================================================================
# CSV HANDLER
# ============================================================================

class CSVHandler:
    """Handle CSV file operations."""

    def __init__(self, output_file: str, logger: Optional[logging.Logger] = None):
        self.output_file = output_file
        self.logger = logger or logging.getLogger("CBOEScraper")
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        """Create CSV file with headers if it doesn't exist."""
        if not os.path.exists(self.output_file):
            Path(self.output_file).parent.mkdir(parents=True, exist_ok=True)
            df = pd.DataFrame(
                columns=[
                    "Date",
                    "Ticker",
                    "PutVolume",
                    "CallVolume",
                    "PutCallRatio",
                ]
            )
            df.to_csv(self.output_file, index=False)
            self.logger.info(f"Created new CSV file: {self.output_file}")

    def append_data(self, records: List[Dict]):
        """Append records to CSV file, avoiding duplicates.

        Args:
            records: List of dictionaries with data to append
        """
        if not records:
            self.logger.warning("No records to append")
            return

        try:
            # Read existing data
            if os.path.exists(self.output_file):
                existing_df = pd.read_csv(self.output_file)
            else:
                existing_df = pd.DataFrame()

            # Create new dataframe
            new_df = pd.DataFrame(records)

            # Avoid duplicates: remove rows with same Date and Ticker
            if not existing_df.empty:
                combined_df = pd.concat([existing_df, new_df], ignore_index=True)
                combined_df = combined_df.drop_duplicates(
                    subset=["Date", "Ticker"], keep="last"
                )
            else:
                combined_df = new_df

            # Write back to CSV
            combined_df.to_csv(self.output_file, index=False)
            self.logger.info(f"Appended {len(records)} records to {self.output_file}")

        except Exception as e:
            self.logger.error(f"Error appending to CSV: {e}")
            raise


# ============================================================================
# MAIN SCRAPER
# ============================================================================

class CBOEScraper:
    """Main scraper orchestrator."""

    def __init__(self, config: Dict, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.client = CBOEClient(
            max_retries=config["max_retries"],
            retry_delay=config["retry_delay"],
            request_timeout=config["request_timeout"],
            rate_limit_delay=config["rate_limit_delay"],
            logger=logger,
        )
        self.processor = PutCallProcessor(logger=logger)
        self.csv_handler = CSVHandler(config["output_file"], logger=logger)

    def scrape_tickers(self, tickers: List[str]) -> List[Dict]:
        """Scrape data for multiple tickers.

        Args:
            tickers: List of ticker symbols

        Returns:
            List of dictionaries with processed data
        """
        results = []
        self.logger.info(f"Starting scrape for tickers: {', '.join(tickers)}")

        for ticker in tickers:
            self.logger.info(f"Fetching data for {ticker}")

            # Fetch raw data
            raw_data = self.client.fetch_options_data(ticker)
            if raw_data is None:
                self.logger.warning(f"Skipping {ticker} due to fetch error")
                continue

            # Process data
            processed_data = self.processor.process_ticker_data(ticker, raw_data)
            if processed_data is None:
                self.logger.warning(f"Skipping {ticker} due to processing error")
                continue

            results.append(processed_data)
            self.logger.info(
                f"Successfully processed {ticker}: "
                f"Put={processed_data['PutVolume']}, "
                f"Call={processed_data['CallVolume']}, "
                f"Ratio={processed_data['PutCallRatio']}"
            )

        return results

    def run(self, tickers: Optional[List[str]] = None):
        """Run the scraper.

        Args:
            tickers: Optional list of tickers to override config
        """
        if tickers is None:
            tickers = self.config["tickers"]

        try:
            # Scrape data
            results = self.scrape_tickers(tickers)

            # Save to CSV
            if results:
                self.csv_handler.append_data(results)
                self.logger.info(
                    f"Scraping completed successfully. Processed {len(results)} tickers."
                )
            else:
                self.logger.warning("No data was scraped")

        except Exception as e:
            self.logger.error(f"Scraper failed: {e}", exc_info=True)
            sys.exit(1)


# ============================================================================
# CLI
# ============================================================================

def load_config(config_file: str) -> Dict:
    """Load configuration from JSON file."""
    if not os.path.exists(config_file):
        raise FileNotFoundError(f"Config file not found: {config_file}")

    with open(config_file, "r") as f:
        return json.load(f)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="CBOE Put/Call Ratio Scraper")
    parser.add_argument(
        "--config",
        default=DEFAULT_CONFIG_FILE,
        help=f"Path to config file (default: {DEFAULT_CONFIG_FILE})",
    )
    parser.add_argument(
        "--tickers",
        nargs="+",
        help="Override tickers from config (e.g., --tickers SPY QQQ AAPL)",
    )
    parser.add_argument(
        "--output",
        help="Override output file from config",
    )

    args = parser.parse_args()

    # Load config
    config = load_config(args.config)

    # Override with CLI arguments
    if args.tickers:
        config["tickers"] = args.tickers
    if args.output:
        config["output_file"] = args.output

    # Setup logging
    logger = setup_logging(
        log_file=config.get("log_file", os.path.join(LOG_DIR, "scraper.log")),
        log_level=config.get("log_level", "INFO"),
    )

    logger.info("="* 80)
    logger.info("CBOE Put/Call Ratio Scraper Started")
    logger.info(f"Config: {config}")    logger.info(f"Tickers: {config['tickers']}")
    logger.info("=" * 80)

    # Run scraper
    scraper = CBOEScraper(config, logger)
    scraper.run()


if __name__ == "__main__":
    main()
