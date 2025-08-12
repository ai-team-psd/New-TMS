# Historical ANPR Data Backfill Guide

This guide explains how to run the **one-time historical aggregation** for your 195+ million existing ANPR records.

## Overview

The system has:
- **Historical data**: 195,899,282 records from 2025-02-13 to 2025-08-12
- **Live aggregation**: Working for new data since 2025-08-11
- **Gap to fill**: Historical data from 2025-02-13 to 2025-08-10 needs aggregation

## Quick Start

### Option 1: Command Line (Recommended)

```bash
# Navigate to backend directory
cd backend

# Activate virtual environment
source .venv/bin/activate

# Run full historical backfill
python scripts/backfill_anpr_historical.py

# Or run with specific date range
python scripts/backfill_anpr_historical.py --start-date 2025-06-01 --end-date 2025-06-30

# Dry run to see what would be processed
python scripts/backfill_anpr_historical.py --dry-run
```

### Option 2: API Endpoint

```bash
# Dry run via API
curl -X POST "http://localhost:8000/api/v1/anpr-aggregation/historical-backfill?dry_run=true" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"

# Start actual backfill
curl -X POST "http://localhost:8000/api/v1/anpr-aggregation/historical-backfill" \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

## What It Does

### Processing Strategy
1. **Day-by-day processing**: From 2025-02-13 to 2025-08-10
2. **Three-level aggregation** for each day:
   - **Minutely**: 1,440 aggregations per day (every minute)
   - **Hourly**: 24 aggregations per day (every hour)  
   - **Daily**: 1 aggregation per day
3. **Smart skipping**: Days already processed are automatically skipped
4. **Progress tracking**: Detailed logging of progress and errors

### Data Volume Per Day
Based on your data analysis:
- 2025-02-13: 225 records
- 2025-05-30: 1,797,094 records  
- 2025-06-01: 3,560,903 records (typical busy day)

### Processing Time Estimates
- **Small days** (< 1K records): ~1-2 minutes
- **Medium days** (1K-100K records): ~5-15 minutes
- **Large days** (1M+ records): ~30-60 minutes
- **Total estimated time**: 8-24 hours for full backfill

## Safety Features

### No Conflicts with Live System
- **Date boundary**: Processes only data before 2025-08-11
- **Live system continues**: Current aggregation tasks keep working
- **Duplicate prevention**: Won't re-process already aggregated days

### Error Handling
- **Graceful failures**: Failed days are logged but don't stop the process
- **Resumable**: Can restart where it left off
- **Progress tracking**: Detailed logging and statistics

### Resource Management  
- **Batching**: Processes data in manageable chunks
- **Memory efficient**: Uses database cursors and batching
- **Parameter limits**: Handles PostgreSQL parameter limits safely

## Monitoring Progress

### Log Messages to Watch For
```
🚀 Starting historical ANPR data backfill from 2025-02-13 to 2025-08-10
📅 Processing historical data for 2025-06-01
✅ Successfully processed 2025-06-01: 3,560,903 records → 1440 minutely, 24 hourly, 1 daily aggregations
📊 Progress: 45.2% (67 processed, 3 skipped, 0 failed)
🏁 Historical backfill completed: 176/179 days processed successfully
```

### Check Progress via API
```bash
# Check aggregation health
curl "http://localhost:8000/api/v1/anpr-aggregation/health" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## After Completion

Once historical backfill completes:

1. **Verify results**: Check that aggregated tables have data from 2025-02-13 onwards
2. **Live system continues**: Existing scheduled tasks keep working for new data  
3. **Performance improvement**: Queries on aggregated data will be much faster
4. **Dashboard updates**: Your ANPR timeline charts will show full historical data

## Troubleshooting

### If Process Gets Interrupted
- **Safe to restart**: The script will resume where it left off
- **Check logs**: Review logs for any specific day failures
- **Rerun specific dates**: Use date range options to retry failed days

### Common Issues
- **Database connectivity**: Ensure PostgreSQL is accessible
- **Memory usage**: Large days may use significant memory temporarily
- **Disk space**: Aggregated tables will grow (estimate ~1GB for full dataset)

### Getting Help
- **Check logs**: Look in `backend/logs/` for detailed error messages
- **System health**: Use the `/health` API endpoint
- **Manual retry**: Use date range options to retry specific periods

## Example Commands

```bash
# Full backfill with confirmation
python scripts/backfill_anpr_historical.py

# Skip confirmation prompt
python scripts/backfill_anpr_historical.py --force

# Process just June 2025
python scripts/backfill_anpr_historical.py --start-date 2025-06-01 --end-date 2025-06-30

# Process just one busy day
python scripts/backfill_anpr_historical.py --start-date 2025-06-01 --end-date 2025-06-01
```

---

**Important**: This is a **one-time operation**. After completion, your live ANPR aggregation tasks will handle all new data automatically.
