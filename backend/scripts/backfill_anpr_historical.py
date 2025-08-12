#!/usr/bin/env python3
"""
Historical ANPR Data Backfill Script

This script performs a one-time backfill of historical ANPR data aggregations.
It processes all existing data from the earliest record up to the point where
live aggregation began (2025-08-11).

Usage:
    python backend/scripts/backfill_anpr_historical.py [--start-date YYYY-MM-DD] [--end-date YYYY-MM-DD] [--dry-run]

Examples:
    # Full historical backfill (recommended)
    python backend/scripts/backfill_anpr_historical.py
    
    # Backfill specific date range
    python backend/scripts/backfill_anpr_historical.py --start-date 2025-06-01 --end-date 2025-06-30
    
    # Dry run to see what would be processed
    python backend/scripts/backfill_anpr_historical.py --dry-run
"""

import asyncio
import argparse
import sys
import os
from datetime import datetime, timedelta
from typing import Optional

# Add the backend directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.anpr_aggregation_service import anpr_aggregation_service
from app.core.logger import app_logger

def parse_date(date_string: str) -> datetime:
    """Parse date string in YYYY-MM-DD format."""
    try:
        return datetime.strptime(date_string, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"Invalid date format: {date_string}. Expected YYYY-MM-DD")

async def check_system_readiness() -> bool:
    """Check if the system is ready for historical backfill."""
    try:
        # Check database connectivity
        health = await anpr_aggregation_service.get_aggregation_health()
        app_logger.info(f"✅ System health check passed: {health['status']}")
        
        # Warn about live system
        app_logger.warning("⚠️  IMPORTANT: Ensure live ANPR aggregation tasks are not conflicting")
        app_logger.info("💡 This script processes historical data up to 2025-08-10")
        app_logger.info("💡 Live aggregation continues from 2025-08-11 onwards")
        
        return True
        
    except Exception as e:
        app_logger.error(f"❌ System readiness check failed: {str(e)}")
        return False

async def perform_dry_run(start_date: Optional[datetime], end_date: Optional[datetime]) -> None:
    """Perform a dry run to show what would be processed."""
    app_logger.info("🔍 DRY RUN - No actual processing will occur")
    
    # Set defaults like the actual backfill
    if start_date is None:
        start_date = datetime(2025, 2, 13, 0, 0, 0)
    if end_date is None:
        end_date = datetime(2025, 8, 10, 23, 59, 59)
    
    total_days = (end_date.date() - start_date.date()).days + 1
    
    app_logger.info(f"📅 Date range: {start_date.date()} to {end_date.date()}")
    app_logger.info(f"📊 Total days to process: {total_days}")
    
    # Check how many days already have aggregated data
    current_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
    processed_count = 0
    sample_days = []
    
    day_count = 0
    while current_date.date() <= end_date.date() and day_count < 10:  # Sample first 10 days
        day_already_processed = await anpr_aggregation_service._day_already_processed(current_date)
        day_end = current_date + timedelta(days=1)
        record_count = await anpr_aggregation_service._get_daily_record_count(current_date, day_end)
        
        sample_days.append({
            "date": current_date.date(),
            "already_processed": day_already_processed,
            "record_count": record_count
        })
        
        if day_already_processed:
            processed_count += 1
            
        current_date = day_end
        day_count += 1
    
    app_logger.info("📋 Sample of days to be processed:")
    for day_info in sample_days:
        status = "✅ SKIP (already processed)" if day_info["already_processed"] else f"🔄 PROCESS ({day_info['record_count']:,} records)"
        app_logger.info(f"  {day_info['date']}: {status}")
    
    if day_count < total_days:
        app_logger.info(f"  ... and {total_days - day_count} more days")
    
    app_logger.info(f"💡 Estimated days to skip (already processed): {processed_count} of sampled days")
    app_logger.info("🚀 Run without --dry-run to begin actual processing")

async def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description="Historical ANPR Data Backfill - One-time processing of existing data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument(
        "--start-date",
        type=str,
        help="Start date for backfill in YYYY-MM-DD format (default: 2025-02-13)"
    )
    
    parser.add_argument(
        "--end-date", 
        type=str,
        help="End date for backfill in YYYY-MM-DD format (default: 2025-08-10)"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be processed without actually doing it"
    )
    
    parser.add_argument(
        "--force",
        action="store_true",
        help="Skip confirmation prompt"
    )
    
    args = parser.parse_args()
    
    # Parse dates
    start_date = None
    end_date = None
    
    if args.start_date:
        start_date = parse_date(args.start_date)
    
    if args.end_date:
        end_date = parse_date(args.end_date)
    
    # Display banner
    app_logger.info("=" * 80)
    app_logger.info("🚀 HISTORICAL ANPR DATA BACKFILL")
    app_logger.info("=" * 80)
    app_logger.info("This script performs ONE-TIME historical aggregation of existing ANPR data")
    app_logger.info("After completion, live aggregation tasks continue with new data")
    app_logger.info("=" * 80)
    
    # System readiness check
    if not await check_system_readiness():
        app_logger.error("❌ System not ready for historical backfill")
        sys.exit(1)
    
    # Dry run mode
    if args.dry_run:
        await perform_dry_run(start_date, end_date)
        return
    
    # Confirmation prompt (unless forced)
    if not args.force:
        print("\n⚠️  This will process historical ANPR data and create aggregations.")
        print("   The operation may take several hours depending on data volume.")
        print("   Live aggregation tasks should continue running for new data.")
        
        response = input("\n🤔 Continue with historical backfill? (yes/no): ").strip().lower()
        if response not in ['yes', 'y']:
            print("❌ Backfill cancelled by user")
            sys.exit(0)
    
    # Start the backfill process
    app_logger.info("🚀 Starting historical ANPR data backfill...")
    start_time = datetime.now()
    
    try:
        result = await anpr_aggregation_service.backfill_historical_data(
            start_date=start_date,
            end_date=end_date
        )
        
        # Report results
        duration = datetime.now() - start_time
        
        app_logger.info("=" * 80)
        app_logger.info("📊 HISTORICAL BACKFILL COMPLETED")
        app_logger.info("=" * 80)
        app_logger.info(f"Status: {result['status']}")
        app_logger.info(f"Duration: {duration}")
        app_logger.info(f"Total days processed: {result['processed_days']}")
        app_logger.info(f"Days skipped (already done): {result['skipped_days']}")
        app_logger.info(f"Failed days: {result['failed_days']}")
        app_logger.info(f"Total records processed: {result['total_records_processed']:,}")
        
        if result['failed_days'] > 0:
            app_logger.warning("⚠️  Some days failed to process:")
            for failed_day in result['failed_days_list']:
                app_logger.warning(f"  - {failed_day['date']}: {failed_day['error']}")
        
        # Success status
        if result['status'] == 'completed_successfully':
            app_logger.info("✅ All historical data processed successfully!")
            app_logger.info("💡 Live aggregation tasks will continue with new data")
            sys.exit(0)
        elif result['status'] == 'completed_with_errors':
            app_logger.warning("⚠️  Backfill completed with some errors (see above)")
            app_logger.info("💡 You may want to re-run for failed days")
            sys.exit(1)
        else:
            app_logger.error(f"❌ Backfill failed: {result.get('error', 'Unknown error')}")
            sys.exit(1)
            
    except KeyboardInterrupt:
        app_logger.warning("⚠️  Backfill interrupted by user")
        app_logger.info("💡 Progress has been saved, you can resume later")
        sys.exit(1)
    except Exception as e:
        app_logger.error(f"❌ Unexpected error during backfill: {str(e)}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
