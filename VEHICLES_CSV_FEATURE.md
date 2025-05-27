# Vehicles CSV Import/Export Feature

## Overview

This feature allows users to import and export vehicle data using CSV files. It provides a convenient way to bulk manage vehicle records in the Traffic Management System.

## Features

### 1. CSV Export
- Export all vehicle data to a CSV file
- Supports pagination with `skip` and `limit` parameters
- Automatic filename generation with timestamp
- UTF-8 encoding for Arabic text support

### 2. CSV Import
- Import new vehicles from CSV file
- Update existing vehicles (optional)
- Comprehensive error handling and validation
- Detailed import results with success/error counts

### 3. CSV Update
- Dedicated endpoint for updating existing vehicles only
- Uses `plat_num_extid` as the unique identifier for matching

## API Endpoints

### Export Vehicles
```
GET /api/v1/vehicles/export/csv
```

**Parameters:**
- `skip` (optional): Number of records to skip (default: 0)
- `limit` (optional): Maximum number of records to export (default: 10000)

**Response:**
- Content-Type: `text/csv`
- Content-Disposition: `attachment; filename=vehicles_export_YYYYMMDD_HHMMSS.csv`

### Import Vehicles
```
POST /api/v1/vehicles/import/csv
```

**Parameters:**
- `file`: CSV file (multipart/form-data)
- `update_existing` (optional): Boolean flag to update existing vehicles (default: false)

**Response:**
```json
{
  "message": "Created 5 vehicles; Updated 2 vehicles; Failed to process 1 rows. Errors: Row 3: Invalid data type"
}
```

### Update Vehicles
```
POST /api/v1/vehicles/update/csv
```

**Parameters:**
- `file`: CSV file (multipart/form-data)

**Response:**
```json
{
  "message": "Updated 3 vehicles; Failed to process 1 rows"
}
```

## CSV Format

### Required Columns

The CSV file must contain the following columns in any order:

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `plat_num_extid` | Integer | External plate number ID (unique identifier) | 1001 |
| `plat_num` | Integer | Plate number | 12345 |
| `veh_class` | String | Vehicle class/type | سيارة |
| `eng_capcity` | Integer | Engine capacity | 2000 |
| `fuel_type` | String | Fuel type | بنزين |
| `veh_city` | String | Vehicle city | الرياض |

### Sample CSV Content

```csv
plat_num_extid,plat_num,veh_class,eng_capcity,fuel_type,veh_city
1001,12345,سيارة,2000,بنزين,الرياض
1002,67890,شاحنة,3000,ديزل,جدة
1003,11111,دراجة نارية,250,بنزين,الدمام
```

### Optional Columns

When exporting, the CSV will also include:
- `id`: System-generated UUID
- `created_at`: Record creation timestamp
- `updated_at`: Record last update timestamp

## Frontend Interface

### Location
Navigate to **إدارة المركبات** (Vehicles Management) in the sidebar.

### Import/Export Panel
The page includes a dedicated panel with:

#### Export Section
- **Export Button**: Downloads all vehicle data as CSV
- **File Naming**: Automatic naming with timestamp
- **Progress Indicator**: Shows export status

#### Import Section
- **File Selection**: Browse and select CSV files
- **Update Option**: Checkbox to enable updating existing vehicles
- **Progress Bar**: Shows upload progress
- **Validation**: Real-time file type validation

#### Instructions Panel
- **Required Columns**: Lists all mandatory CSV columns
- **Data Types**: Specifies expected data formats
- **Error Handling**: Explains how errors are processed
- **Update Behavior**: Describes how existing records are handled

## Error Handling

### File Validation
- **File Type**: Only `.csv` files are accepted
- **File Size**: Reasonable size limits enforced
- **Encoding**: UTF-8 encoding recommended for Arabic text

### Data Validation
- **Required Columns**: All mandatory columns must be present
- **Data Types**: Numeric fields must contain valid integers
- **Unique Constraints**: `plat_num_extid` must be unique for new records

### Error Reporting
- **Row-Level Errors**: Specific error messages for each failed row
- **Summary Statistics**: Count of successful/failed operations
- **Partial Success**: Successfully processes valid rows even if some fail

## Usage Examples

### Basic Import
1. Prepare CSV file with required columns
2. Navigate to Vehicles Management page
3. Click "اختيار ملف CSV" (Select CSV File)
4. Choose your CSV file
5. Click "استيراد البيانات" (Import Data)
6. Review import results

### Update Existing Vehicles
1. Export current vehicle data for reference
2. Modify the exported CSV with updates
3. Check "تحديث المركبات الموجودة" (Update Existing Vehicles)
4. Import the modified CSV
5. Existing vehicles will be updated based on `plat_num_extid`

### Export for Backup
1. Navigate to Vehicles Management page
2. Click "تصدير إلى CSV" (Export to CSV)
3. File will be automatically downloaded
4. Use for backup or external processing

## Technical Implementation

### Backend
- **Framework**: FastAPI with pandas for CSV processing
- **File Handling**: Secure file upload with validation
- **Database**: SQLModel with PostgreSQL
- **Error Handling**: Comprehensive exception handling
- **Performance**: Efficient batch processing

### Frontend
- **Framework**: React with TypeScript
- **UI Components**: Chakra UI v3
- **File Upload**: HTML5 file input with validation
- **State Management**: React Query for API calls
- **Internationalization**: Arabic RTL interface

### Security
- **Authentication**: JWT token required for all operations
- **Authorization**: Role-based access control
- **File Validation**: Strict file type and content validation
- **Input Sanitization**: Proper data validation and sanitization

## Testing

### Backend Tests
Comprehensive test suite covering:
- CSV export with various scenarios
- CSV import with valid and invalid data
- Update functionality
- Error handling and edge cases
- Authentication and authorization

### Frontend Tests
- Component rendering and interaction
- File upload functionality
- Error state handling
- Success state handling

### Test Files
- `backend/app/tests/api/test_vehicles_csv.py`: Backend API tests
- `sample_vehicles.csv`: Sample data for testing

## Performance Considerations

### Large Files
- **Streaming**: Large CSV files are processed in chunks
- **Memory Management**: Efficient memory usage for large datasets
- **Timeout Handling**: Appropriate timeouts for large operations

### Database Performance
- **Batch Operations**: Efficient bulk insert/update operations
- **Indexing**: Proper database indexing for performance
- **Connection Pooling**: Optimized database connections

## Troubleshooting

### Common Issues

#### "File must be a CSV file"
- Ensure file has `.csv` extension
- Check file is properly formatted as CSV

#### "Missing required columns"
- Verify all required columns are present
- Check column names match exactly (case-sensitive)

#### "Invalid data type" errors
- Ensure numeric fields contain valid integers
- Check for empty or non-numeric values in numeric columns

#### Import partially successful
- Review error messages for specific row issues
- Fix data issues and re-import failed rows
- Successfully imported rows don't need to be re-imported

### Support
For technical support or feature requests, please contact the development team or create an issue in the project repository. 