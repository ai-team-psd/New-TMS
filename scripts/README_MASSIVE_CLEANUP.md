# Enterprise ANPR Cleanup for 165M+ Records

## 🚀 Production-Ready Script for Massive Datasets

This script is specifically optimized for handling **165,359,950+ records** in production environments with enterprise-grade safety and performance.

## ⚡ Performance Specifications

### Expected Performance for 165M Records:
- **Processing Rate**: 500K - 2M records/second
- **Execution Time**: 10-45 minutes (depending on duplicates and hardware)
- **Memory Usage**: 16GB+ RAM recommended
- **Disk Space**: 2x dataset size temporarily required
- **Downtime**: < 30 seconds (atomic table swap)

### Hardware Requirements:
```bash
Minimum:
- CPU: 8+ cores
- RAM: 16GB+
- Storage: SSD with 2x current DB size free
- PostgreSQL: 12+

Recommended:
- CPU: 16+ cores
- RAM: 32GB+
- Storage: NVMe SSD with 3x current DB size free
- PostgreSQL: 14+
```

## 🔒 Production Safety Features

### Safety Mechanisms:
- ✅ **Automatic backup creation** with timestamped names
- ✅ **Atomic table swaps** (zero downtime)
- ✅ **Foreign key preservation** and validation
- ✅ **Duplicate count safety limits** (50M max)
- ✅ **Disk space validation** before operation
- ✅ **Transaction rollback** on any failure
- ✅ **Progress monitoring** throughout operation

### Pre-execution Validation:
- Database connectivity check
- Disk space verification
- Duplicate count analysis with sampling for massive datasets
- Foreign key constraint validation
- Backup retention configuration

## 📋 Usage Instructions

### 1. Pre-Production Checklist
```bash
# Verify database is accessible
docker compose ps

# Check current database size
docker compose exec db psql -U postgres -d app -c "
    SELECT 
        pg_size_pretty(pg_total_relation_size('anprdata')) as table_size,
        COUNT(*) as total_records 
    FROM anprdata;
"

# Verify available disk space
docker compose exec db df -h /var/lib/postgresql/data
```

### 2. Execute Cleanup
```bash
# Make script executable (if not already)
chmod +x ./scripts/cleanup_anpr_massive.sh

# Run the enterprise cleanup
./scripts/cleanup_anpr_massive.sh
```

### 3. Production Execution Flow
```
Step 1: Database Analysis (2-5 minutes)
├── Count total records (with timeout fallback)
├── Count unique read_ids (with sampling for 100M+)
├── Calculate duplicates
├── Validate disk space
└── Safety checks

Step 2: PostgreSQL Optimization (30 seconds)
├── Configure 16GB work memory
├── Set enterprise cache settings
├── Disable autovacuum temporarily
└── Optimize for bulk operations

Step 3: Index Creation (5-15 minutes)
├── Create composite cleanup indexes
├── Use CONCURRENTLY for zero downtime
└── Optimize for DISTINCT ON operations

Step 4: Data Cleanup (10-45 minutes)
├── Create optimized clean table
├── Insert unique records only
├── Atomic table swap with timestamped backup
├── Recreate foreign key constraints
└── Add unique constraint

Step 5: Production Optimization (2-5 minutes)
├── Drop temporary indexes
├── Create production indexes
├── Re-enable autovacuum
├── Update table statistics
└── Vacuum and analyze

Step 6: Verification & Reporting
├── Validate data integrity
├── Performance metrics
├── Backup table information
└── Production readiness confirmation
```

## 🛡️ Safety Confirmations

### For Massive Duplicate Counts (50M+):
If you have more than 50M duplicates, the script will:
1. Show sample duplicate read_ids
2. Display safety warning
3. Require manual confirmation: `FORCE_CLEANUP`
4. Proceed only with explicit approval

### Backup Retention:
- Backup tables are timestamped: `anprdata_backup_20250803_142530`
- Automatically scheduled for cleanup after 24 hours
- Can be manually dropped or retained as needed

## 📊 Expected Results for 165M Dataset

### Typical Scenario (5% duplicates):
```
Original records:     165,359,950
Duplicates removed:     8,268,000 (5%)
Final records:        157,091,950
Execution time:            22 minutes
Processing rate:      7.5M records/minute
Data reduction:              5.0%
```

### High Duplicate Scenario (20% duplicates):
```
Original records:     165,359,950
Duplicates removed:    33,072,000 (20%)
Final records:        132,287,950
Execution time:            35 minutes
Processing rate:      4.7M records/minute
Data reduction:             20.0%
```

## 🚨 Emergency Procedures

### If Script Fails Mid-Execution:
```bash
# Check if backup table exists
docker compose exec db psql -U postgres -d app -c "
    \dt anprdata_backup_*
"

# If backup exists, restore manually:
docker compose exec db psql -U postgres -d app -c "
    BEGIN;
    DROP TABLE IF EXISTS anprdata;
    ALTER TABLE anprdata_backup_YYYYMMDD_HHMMSS RENAME TO anprdata;
    COMMIT;
"
```

### Manual Cleanup (if needed):
```bash
# Drop failed clean table
docker compose exec db psql -U postgres -d app -c "
    DROP TABLE IF EXISTS anprdata_clean;
"

# Reset PostgreSQL settings
docker compose exec db psql -U postgres -d app -c "
    SET autovacuum = on;
    SET synchronous_commit = on;
"
```

## 🔧 Monitoring During Execution

### Monitor Progress:
```bash
# In another terminal, monitor database activity
watch -n 10 'docker compose exec db psql -U postgres -d app -c "
    SELECT 
        query,
        state,
        query_start,
        now() - query_start as duration
    FROM pg_stat_activity 
    WHERE state = '\''active'\'' AND query NOT LIKE '\''%pg_stat_activity%'\'';
"'
```

### Monitor Disk Usage:
```bash
# Watch disk space during operation
watch -n 30 'docker compose exec db df -h /var/lib/postgresql/data'
```

## 📈 Post-Cleanup Optimization

### Recommended Next Steps:
1. **Monitor Performance**: Track query performance for 24-48 hours
2. **Consider Partitioning**: For datasets over 100M records
3. **Update Statistics**: Run ANALYZE weekly
4. **Index Maintenance**: Monitor index bloat monthly

### Performance Tuning:
```sql
-- Check query performance after cleanup
EXPLAIN ANALYZE SELECT * FROM anprdata WHERE read_id = 'sample_id';

-- Monitor index usage
SELECT * FROM pg_stat_user_indexes WHERE relname = 'anprdata';
```

## 🎯 Production Deployment Notes

- **Best Time**: Run during low-traffic periods (maintenance window)
- **Monitoring**: Keep database monitoring active throughout
- **Rollback**: Backup table available for immediate rollback if needed
- **Validation**: Full data integrity verification included
- **Documentation**: All operations logged with timestamps

Your 165M+ record ANPR system will be enterprise-optimized after this cleanup! 🚀
