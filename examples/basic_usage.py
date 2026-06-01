#!/usr/bin/env python3
"""
Basic usage example of the CBOE Put/Call Ratio Scraper
"""

import sys
import logging
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scraper import CBOEScraper, setup_logging, load_config


def example_1_basic_scrape():
    """Example 1: Basic scrape with default config"""
    print("\n" + "=" * 80)
    print("Example 1: Basic Scrape with Default Config")
    print("=" * 80)

    config = load_config("config.json")
    logger = setup_logging("logs/example.log", "INFO")
    scraper = CBOEScraper(config, logger)
    scraper.run()


def example_2_custom_tickers():
    """Example 2: Scrape custom tickers"""
    print("\n" + "=" * 80)
    print("Example 2: Scrape Custom Tickers")
    print("=" * 80)

    config = load_config("config.json")
    logger = setup_logging("logs/example.log", "INFO")
    scraper = CBOEScraper(config, logger)
    scraper.run(tickers=["TSLA", "MSFT", "GOOGL"])


def example_3_single_ticker():
    """Example 3: Scrape a single ticker"""
    print("\n" + "=" * 80)
    print("Example 3: Scrape Single Ticker")
    print("=" * 80)

    config = load_config("config.json")
    logger = setup_logging("logs/example.log", "INFO")
    scraper = CBOEScraper(config, logger)
    scraper.run(tickers=["SPY"])


if __name__ == "__main__":
    try:
        # Uncomment the example you want to run
        example_1_basic_scrape()
        # example_2_custom_tickers()
        # example_3_single_ticker()
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
