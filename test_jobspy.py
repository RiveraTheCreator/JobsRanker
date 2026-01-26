#!/usr/bin/env python3
import logging
from jobspy import scrape_jobs

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

try:
    logger.info("Testing Jobspy with simple parameters...")
    
    jobs = scrape_jobs(
        site_name=["indeed"],
        search_term="software engineer",
        location="San Francisco, CA",
        country_indeed="USA",
        results_wanted=5,
        hours_old=72,
    )
    
    logger.info(f"Success! Found {len(jobs)} jobs")
    print(jobs.head())
    
except Exception as e:
    logger.error(f"Error: {e}", exc_info=True)
    raise
