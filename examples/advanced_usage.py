#!/usr/bin/env python3
"""
Advanced usage examples of the CBOE Put/Call Ratio Scraper
"""

import sys
from pathlib import Path
import pandas as pd

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scraper import CBOEScraper, CBOEClient, PutCallProcessor, CSVHandler, setup_logging, load_config


def example_4_analyze_results():
    """Example 4: Analyze scraper results from CSV"""
    print("\n" + "=" * 80)
    print("Example 4: Analyze Results from CSV")
    print("=" * 80)

    config = load_config("config.json")
    output_file = config["output_file"]

    # Read CSV
    df = pd.read_csv(output_file)
    print(f"\nTotal records: {len(df)}")
    print(f"\nUnique tickers: {df['Ticker'].unique()}")
    print(f"\nPut/Call Ratio Statistics:")
    print(df["PutCallRatio"].describe())
    print(f"\nRecent data:")
    print(df.tail(10))


def example_5_filter_by_ratio():
    """Example 5: Filter records by put/call ratio threshold"""
    print("\n" + "=" * 80)
    print("Example 5: Filter by Put/Call Ratio Threshold")
    print("=" * 80)

    config = load_config("config.json")
    output_file = config["output_file"]
    threshold = 0.7  # Show bearish signals (high put/call ratio)

    df = pd.read_csv(output_file)
    bearish = df[df["PutCallRatio"] > threshold]
    print(f"\nRecords with Put/Call Ratio > {threshold} (Bearish signals):")
    print(bearish)


def example_6_manual_api_call():
    """Example 6: Manual API call using CBOEClient"""
    print("\n" + "=" * 80)
    print("Example 6: Manual API Call")
    print("=" * 80)

    config = load_config("config.json")
    logger = setup_logging("logs/example.log", "INFO")

    # Create client
    client = CBOEClient(
        max_retries=config["max_retries"],
        retry_delay=config["retry_delay"],
        request_timeout=config["request_timeout"],
        rate_limit_delay=config["rate_limit_delay"],
        logger=logger,
    )

    # Fetch data
    data = client.fetch_options_data("SPY")
    if data:
        print(f"\nSuccessfully fetched data for SPY")
        print(f"Number of options: {len(data.get('data', {}).get('options', []))}")
    else:
        print("Failed to fetch data")


if __name__ == "__main__":
    try:
        # Run examples
        example_4_analyze_results()
        # example_5_filter_by_ratio()
        # example_6_manual_api_call()
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
