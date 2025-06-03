# ANPR Data Synchronization

This document describes the ANPR (Automatic Number Plate Recognition) data synchronization feature that transfers data from an external MSSQL database to the local PostgreSQL database.

## Overview

The `update_anpr_data` function runs as a scheduled background task every 20 seconds to fetch new ANPR records from an external MSSQL database and insert them into the local PostgreSQL `anprdata` table.

## Configuration

### Environment Variables

Add the following environment variables to your `.env` file:

```bash
# MSSQL Database Configuration
MSSQL_SERVER=your-mssql-server.com
MSSQL_DB=your_anpr_database
MSSQL_USER=your_username
MSSQL_PASSWORD=your_password
```

### Prerequisites

1. **ODBC Driver**: Ensure "ODBC Driver 17 for SQL Server" is installed on your system
2. **pyodbc**: The Python package is automatically installed via `pyproject.toml`
3. **Network Access**: The application server must have network access to the MSSQL server

## Database Schema

### Source MSSQL Table

The function expects a source table in MSSQL with the following structure:

```sql
-- Example MSSQL source table structure
CREATE TABLE anpr_source_table (
    read_id INT PRIMARY KEY,
    cam_number INT NOT NULL,
    plate_number NVARCHAR(50) NOT NULL,
    created_at DATETIME NOT NULL
);
```

**Note**: Update the table name `anpr_source_table` in the SQL query within `update_anpr_data()` to match your actual MSSQL table name.

### Target PostgreSQL Table

The data is inserted into the `anprdata` table with the following structure:

```sql
-- PostgreSQL target table (already exists via migration)
CREATE TABLE anprdata (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    read_id INTEGER NOT NULL,
    cam_number INTEGER NOT NULL,
    plate_number VARCHAR NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);
```

## How It Works

### Synchronization Process

1. **Connection**: Establishes connection to both MSSQL (source) and PostgreSQL (target) databases
2. **Last Record Check**: Queries PostgreSQL to find the highest `read_id` already processed
3. **Incremental Fetch**: Fetches only new records from MSSQL where `read_id > last_processed_id`
4. **Duplicate Prevention**: Double-checks each record to ensure it doesn't already exist in PostgreSQL
5. **Batch Processing**: Inserts records in batches of 100 for optimal performance
6. **Error Handling**: Gracefully handles connection errors and database issues

### Scheduling

The function is scheduled to run every 20 seconds:

```python
# In backend/app/main.py
scheduler.add_job(update_anpr_data, 'interval', seconds=20, max_instances=3)
```

- **Interval**: 20 seconds
- **Max Instances**: 3 (prevents overlapping executions)

## Monitoring and Logging

### Log Messages

The function provides comprehensive logging:

- **Info**: Successful operations, record counts, connection status
- **Warning**: Skipped records, non-critical issues
- **Error**: Connection failures, database errors, exceptions

### Example Log Output

```
INFO: Starting ANPR data update from MSSQL
INFO: Connecting to MSSQL server: your-server.com
INFO: Last processed read_id: 12345
INFO: Fetching MSSQL records with read_id > 12345
INFO: Inserted batch of 100 records
INFO: ✅ ANPR data update completed successfully. Total new records: 150
```

## Performance Considerations

### Batch Processing

- Records are processed in batches of 100 to balance memory usage and performance
- Large datasets are handled efficiently without memory overflow

### Network Optimization

- Only fetches incremental data (new records since last sync)
- Minimizes network traffic and processing time

### Database Optimization

- Uses indexed `read_id` field for efficient querying
- Commits in batches to reduce transaction overhead

## Error Handling

### Connection Errors

- MSSQL connection failures are logged and don't crash the application
- PostgreSQL session errors trigger rollback and cleanup

### Data Integrity

- Duplicate records are automatically skipped
- Failed batches don't affect successful ones
- Database transactions ensure data consistency

## Customization

### Modifying the Source Query

To adapt to your MSSQL table structure, modify the query in `update_anpr_data()`:

```python
# Update this query to match your MSSQL table structure
mssql_query = """
SELECT read_id, cam_number, plate_number, created_at
FROM your_actual_table_name 
WHERE read_id > ?
ORDER BY read_id ASC
"""
```

### Adjusting Batch Size

Modify the `batch_size` variable to optimize for your environment:

```python
batch_size = 100  # Adjust based on your system's capacity
```

### Changing Schedule Interval

Modify the scheduler configuration in `main.py`:

```python
# Change from 20 seconds to your preferred interval
scheduler.add_job(update_anpr_data, 'interval', seconds=30, max_instances=3)
```

## Testing

### Unit Tests

Run the comprehensive test suite:

```bash
cd backend
make run test app/tests/test_tasks.py::TestUpdateAnprData
```

### Manual Testing

1. **Check Configuration**: Verify MSSQL connection settings
2. **Monitor Logs**: Watch application logs for sync activity
3. **Verify Data**: Check PostgreSQL `anprdata` table for new records

### Test Scenarios

The test suite covers:
- Successful data synchronization
- Handling of duplicate records
- Connection error scenarios
- Batch processing with large datasets
- First-run scenarios (no existing data)

## Troubleshooting

### Common Issues

1. **ODBC Driver Not Found**
   ```
   Error: ODBC Driver 17 for SQL Server not found
   ```
   **Solution**: Install the ODBC driver for your operating system

2. **Connection Timeout**
   ```
   Error: MSSQL connection error: Connection timeout
   ```
   **Solution**: Check network connectivity and firewall settings

3. **Authentication Failed**
   ```
   Error: Login failed for user 'username'
   ```
   **Solution**: Verify MSSQL credentials in environment variables

4. **Table Not Found**
   ```
   Error: Invalid object name 'anpr_source_table'
   ```
   **Solution**: Update the table name in the SQL query

### Debugging Steps

1. **Check Environment Variables**: Ensure all MSSQL settings are configured
2. **Test MSSQL Connection**: Use a database client to verify connectivity
3. **Review Logs**: Check application logs for detailed error messages
4. **Verify Permissions**: Ensure the MSSQL user has read access to the source table

## Security Considerations

### Database Credentials

- Store MSSQL credentials securely in environment variables
- Use dedicated database users with minimal required permissions
- Consider using connection encryption for production environments

### Network Security

- Ensure secure network connections between servers
- Use VPN or private networks when possible
- Implement proper firewall rules

## Maintenance

### Regular Tasks

1. **Monitor Disk Space**: ANPR data can grow quickly
2. **Review Performance**: Monitor sync duration and batch sizes
3. **Update Dependencies**: Keep pyodbc and ODBC drivers updated
4. **Backup Data**: Ensure regular backups of both source and target databases

### Data Retention

Consider implementing data retention policies:

```sql
-- Example: Delete records older than 1 year
DELETE FROM anprdata 
WHERE created_at < NOW() - INTERVAL '1 year';
``` 