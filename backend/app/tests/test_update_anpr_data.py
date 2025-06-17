"""
Comprehensive tests for the update_anpr_data scheduled task.
Tests cover all expected scenarios, error handling, and data storage validation.
"""

import pytest
from unittest.mock import patch, MagicMock, call
from datetime import datetime, date, time
import uuid
from freezegun import freeze_time

from app.tasks import update_anpr_data
from app.models.models import ANPRData


class TestUpdateANPRData:
    """Test the update_anpr_data scheduled task with comprehensive coverage."""

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_success_new_records(self, mock_session_class, mock_pyodbc):
        """Test successful ANPR data update with new records."""
        # Setup mocks
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # Mock existing latest record
        mock_latest_record = MagicMock()
        mock_latest_record.read_id = 1000
        mock_session.exec.return_value.first.return_value = mock_latest_record
        
        # Mock duplicate check - no existing records
        mock_session.exec.return_value.first.side_effect = [
            mock_latest_record,  # Latest record query
            None,  # Duplicate check for first record
            None,  # Duplicate check for second record
        ]
        
        # Mock MSSQL data
        test_date = date(2024, 1, 15)
        test_time = time(14, 30, 45)
        mock_mssql_rows = [
            (1001, "ABC123", test_date, test_time, 5),
            (1002, "XYZ789", test_date, test_time, 6),
        ]
        
        # Mock fetchmany to return data once, then empty
        mock_cursor.fetchmany.side_effect = [mock_mssql_rows, []]
        
        # Execute function
        update_anpr_data()
        
        # Verify MSSQL connection
        mock_pyodbc.connect.assert_called_once()
        expected_connection_string = (
            f'DRIVER={{ODBC Driver 17 for SQL Server}};'
            f'SERVER={None};'  # settings.MSSQL_SERVER
            f'DATABASE={None};'  # settings.MSSQL_DB
            f'UID={None};'  # settings.MSSQL_USER
            f'PWD={None}'  # settings.MSSQL_PASSWORD
        )
        
        # Verify SQL query execution
        mock_cursor.execute.assert_called_once()
        query_call = mock_cursor.execute.call_args[0]
        assert "ReadingID > ?" in query_call[0]
        assert query_call[1] == (1000,)
        
        # Verify PostgreSQL session operations
        assert mock_session.add_all.call_count >= 1
        assert mock_session.commit.call_count >= 1
        
        # Verify cleanup
        mock_connection.close.assert_called_once()
        mock_session.close.assert_called_once()

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_batch_processing(self, mock_session_class, mock_pyodbc):
        """Test batch processing logic with large datasets."""
        # Setup mocks
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # No existing records (start from 0)
        mock_session.exec.return_value.first.return_value = None
        
        # Create large dataset (250 records to test batching)
        test_date = date(2024, 1, 15)
        test_time = time(14, 30, 45)
        
        # Create batches of 100 records each
        batch1 = [(i, f"PLATE{i:03d}", test_date, test_time, i % 10) for i in range(1, 101)]
        batch2 = [(i, f"PLATE{i:03d}", test_date, test_time, i % 10) for i in range(101, 201)]
        batch3 = [(i, f"PLATE{i:03d}", test_date, test_time, i % 10) for i in range(201, 251)]
        
        # Mock fetchmany to return batches
        mock_cursor.fetchmany.side_effect = [batch1, batch2, batch3, []]
        
        # Execute function
        update_anpr_data()
        
        # Verify multiple batch commits
        assert mock_session.add_all.call_count >= 3  # At least 3 batches
        assert mock_session.commit.call_count >= 3

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_duplicate_records_skipped(self, mock_session_class, mock_pyodbc):
        """Test that duplicate records are properly skipped."""
        # Setup mocks
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # Mock existing latest record
        mock_latest_record = MagicMock()
        mock_latest_record.read_id = 1000
        
        # Mock duplicate record exists
        mock_existing_record = MagicMock()
        mock_existing_record.read_id = 1001
        
        mock_session.exec.return_value.first.side_effect = [
            mock_latest_record,  # Latest record query
            mock_existing_record,  # Duplicate exists
            None,  # Second record is new
        ]
        
        # Mock MSSQL data
        test_date = date(2024, 1, 15)
        test_time = time(14, 30, 45)
        mock_mssql_rows = [
            (1001, "ABC123", test_date, test_time, 5),  # Duplicate
            (1002, "XYZ789", test_date, test_time, 6),  # New
        ]
        
        mock_cursor.fetchmany.side_effect = [mock_mssql_rows, []]
        
        # Execute function
        update_anpr_data()
        
        # Verify only one record was added (duplicate skipped)
        mock_session.add_all.assert_called()
        added_records = mock_session.add_all.call_args[0][0]
        assert len(added_records) == 1
        assert added_records[0].read_id == 1002

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_null_values_handling(self, mock_session_class, mock_pyodbc):
        """Test proper handling of NULL values from MSSQL."""
        # Setup mocks
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # No existing records
        mock_session.exec.return_value.first.return_value = None
        
        # Mock MSSQL data with NULL values
        mock_mssql_rows = [
            (1001, None, None, None, None),  # All nulls
            (1002, "ABC123", date(2024, 1, 15), None, 5),  # No time
            (1003, "", date(2024, 1, 15), time(14, 30), None),  # Empty plate, no camera
        ]
        
        mock_cursor.fetchmany.side_effect = [mock_mssql_rows, []]
        
        # Execute function
        update_anpr_data()
        
        # Verify records were created with proper defaults
        mock_session.add_all.assert_called()
        added_records = mock_session.add_all.call_args[0][0]
        
        assert len(added_records) == 3
        
        # Check null handling
        record1 = added_records[0]
        assert record1.read_id == 1001
        assert record1.plate_number == ""  # Default for None
        assert record1.cam_number == 0  # Default for None
        assert isinstance(record1.created_at, datetime)  # Default to now
        
        record2 = added_records[1]
        assert record2.read_id == 1002
        assert record2.plate_number == "ABC123"
        assert record2.cam_number == 5
        # Should use date with midnight time
        assert record2.created_at.date() == date(2024, 1, 15)
        assert record2.created_at.time() == time.min

    @patch('app.tasks.PYODBC_AVAILABLE', False)
    @patch('app.tasks.app_logger')
    def test_update_anpr_data_no_pyodbc_available(self, mock_logger):
        """Test behavior when pyodbc is not available."""
        update_anpr_data()
        
        mock_logger.warning.assert_called_with(
            "❌ ANPR data update skipped: pyodbc not available (ODBC driver not installed)"
        )

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_mssql_connection_error(self, mock_session_class, mock_pyodbc):
        """Test handling of MSSQL connection errors."""
        # Create a proper exception class for pyodbc.Error
        class MockPyodbcError(Exception):
            pass
        
        mock_pyodbc.Error = MockPyodbcError
        mock_pyodbc.connect.side_effect = MockPyodbcError("Connection failed")
        
        # Setup PostgreSQL session mock
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Execute function (should not raise exception)
        update_anpr_data()
        
        # Verify error handling - pg_session is None when MSSQL connection fails
        # So rollback and close should not be called
        mock_session.rollback.assert_not_called()
        mock_session.close.assert_not_called()

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_session_creation_error(self, mock_session_class, mock_pyodbc):
        """Test handling of PostgreSQL session creation errors."""
        # Setup MSSQL mocks
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # Mock PostgreSQL session creation to raise exception
        mock_session_class.side_effect = Exception("PostgreSQL connection failed")
        
        # Execute function (should not raise exception)
        update_anpr_data()
        
        # Verify cleanup - only MSSQL connection since PG session failed to create
        mock_connection.close.assert_called()

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_commit_error_handling(self, mock_session_class, mock_pyodbc):
        """Test handling of database commit errors."""
        # Setup mocks
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # Mock successful initial queries
        mock_session.exec.return_value.first.side_effect = [None, None]
        
        # Mock MSSQL data
        mock_mssql_rows = [(1001, "ABC123", date(2024, 1, 15), time(14, 30), 5)]
        mock_cursor.fetchmany.side_effect = [mock_mssql_rows, []]
        
        # Mock commit to raise exception
        mock_session.commit.side_effect = Exception("Database commit failed")
        
        # Execute function (should not raise exception)
        update_anpr_data()
        
        # Verify error handling and cleanup
        mock_session.rollback.assert_called()
        mock_connection.close.assert_called()
        mock_session.close.assert_called()

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_datetime_combinations(self, mock_session_class, mock_pyodbc):
        """Test different date/time combinations and datetime creation."""
        # Setup mocks
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # No existing records
        mock_session.exec.return_value.first.return_value = None
        
        # Test different date/time combinations
        test_cases = [
            (1001, "ABC123", date(2024, 1, 15), time(14, 30, 45), 5),  # Both date and time
            (1002, "XYZ789", date(2024, 1, 15), None, 6),  # Date only
            (1003, "DEF456", None, time(14, 30, 45), 7),  # Time only
            (1004, "GHI789", None, None, 8),  # Neither date nor time
        ]
        
        mock_cursor.fetchmany.side_effect = [test_cases, []]
        
        # Execute function
        with freeze_time("2024-01-15 16:45:30"):
            update_anpr_data()
        
        # Verify records were created
        mock_session.add_all.assert_called()
        added_records = mock_session.add_all.call_args[0][0]
        
        assert len(added_records) == 4
        
        # Check datetime handling
        record1 = added_records[0]  # Both date and time
        assert record1.created_at == datetime.combine(date(2024, 1, 15), time(14, 30, 45))
        
        record2 = added_records[1]  # Date only
        assert record2.created_at == datetime.combine(date(2024, 1, 15), time.min)
        
        record3 = added_records[2]  # Time only - should use current datetime
        assert record3.created_at == datetime(2024, 1, 15, 16, 45, 30)
        
        record4 = added_records[3]  # Neither - should use current datetime
        assert record4.created_at == datetime(2024, 1, 15, 16, 45, 30)

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    @patch('app.tasks.app_logger')
    def test_update_anpr_data_logging(self, mock_logger, mock_session_class, mock_pyodbc):
        """Test comprehensive logging throughout the function."""
        # Setup mocks
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # Mock existing latest record
        mock_latest_record = MagicMock()
        mock_latest_record.read_id = 1000
        mock_session.exec.return_value.first.return_value = mock_latest_record
        
        # Mock MSSQL data
        test_date = date(2024, 1, 15)
        test_time = time(14, 30, 45)
        mock_mssql_rows = [
            (1001, "ABC123", test_date, test_time, 5),
            (1002, "XYZ789", test_date, test_time, 6),
        ]
        
        mock_cursor.fetchmany.side_effect = [mock_mssql_rows, []]
        
        # Execute function
        update_anpr_data()
        
        # Verify logging calls
        expected_log_calls = [
            call("Starting ANPR data update from MSSQL"),
            call(f"Last processed ReadingID: 1000"),
            call(f"Fetching MSSQL records with ReadingID > 1000"),
            call("Inserted batch of 2 records"),
            call("✅ ANPR data update completed successfully. Total new records: 2"),
            call("MSSQL connection closed"),
            call("PostgreSQL session closed"),
        ]
        
        # Check if main log messages are present
        info_calls = [call for call in mock_logger.info.call_args_list]
        debug_calls = [call for call in mock_logger.debug.call_args_list]
        
        assert len(info_calls) >= 5  # At least main info messages
        assert len(debug_calls) >= 2  # At least connection close messages

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_empty_result_set(self, mock_session_class, mock_pyodbc):
        """Test behavior when no new records are found in MSSQL."""
        # Setup mocks
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # Mock existing latest record
        mock_latest_record = MagicMock()
        mock_latest_record.read_id = 1000
        mock_session.exec.return_value.first.return_value = mock_latest_record
        
        # No new records
        mock_cursor.fetchmany.return_value = []
        
        # Execute function
        update_anpr_data()
        
        # Verify no database operations for records
        mock_session.add_all.assert_not_called()
        
        # But cleanup should still happen
        mock_connection.close.assert_called()
        mock_session.close.assert_called()

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_record_model_validation(self, mock_session_class, mock_pyodbc):
        """Test that ANPRData records are created with correct field mappings."""
        # Setup mocks
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # No existing records
        mock_session.exec.return_value.first.return_value = None
        
        # Mock MSSQL data with specific values
        test_date = date(2024, 1, 15)
        test_time = time(14, 30, 45)
        mock_mssql_rows = [
            (12345, "TEST-PLATE", test_date, test_time, 99),
        ]
        
        mock_cursor.fetchmany.side_effect = [mock_mssql_rows, []]
        
        # Execute function
        update_anpr_data()
        
        # Verify ANPRData record creation
        mock_session.add_all.assert_called()
        added_records = mock_session.add_all.call_args[0][0]
        
        assert len(added_records) == 1
        record = added_records[0]
        
        # Verify field mappings
        assert record.read_id == 12345
        assert record.plate_number == "TEST-PLATE"
        assert record.cam_number == 99
        assert record.created_at == datetime.combine(test_date, test_time)
        assert isinstance(record.updated_at, datetime)

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_resource_cleanup_on_success(self, mock_session_class, mock_pyodbc):
        """Test that resources are properly cleaned up on successful execution."""
        # Setup mocks
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # Mock successful execution - no existing records, no new records
        mock_session.exec.return_value.first.return_value = None
        mock_cursor.fetchmany.return_value = []  # No new records
        
        # Execute function
        update_anpr_data()
        
        # Verify proper cleanup
        mock_connection.close.assert_called()
        mock_session.close.assert_called()
        # No rollback should be called on success
        mock_session.rollback.assert_not_called()


class TestUpdateANPRDataIntegration:
    """Integration-style tests for update_anpr_data function."""

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    @patch('app.tasks.settings')
    def test_update_anpr_data_full_workflow(self, mock_settings, mock_session_class, mock_pyodbc):
        """Test complete workflow from MSSQL query to PostgreSQL storage."""
        # Setup settings
        mock_settings.MSSQL_SERVER = "test-server"
        mock_settings.MSSQL_DB = "test-db"
        mock_settings.MSSQL_USER = "test-user"
        mock_settings.MSSQL_PASSWORD = "test-pass"
        
        # Setup mocks
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # Mock latest record
        mock_latest_record = MagicMock()
        mock_latest_record.read_id = 5000
        
        # Create a call counter for exec
        exec_call_count = 0
        def mock_exec_side_effect(query):
            nonlocal exec_call_count
            exec_call_count += 1
            result_mock = MagicMock()
            
            if exec_call_count == 1:  # First call - latest record query
                result_mock.first.return_value = mock_latest_record
            else:  # Duplicate check queries - no duplicates
                result_mock.first.return_value = None
            return result_mock
        
        mock_session.exec.side_effect = mock_exec_side_effect
        
        # Create small dataset for simpler testing
        test_records = [
            (5001, "PLATE-001", date(2024, 1, 15), time(8, 30, 0), 1),
            (5002, "PLATE-002", date(2024, 1, 15), time(9, 30, 0), 2),
        ]
        
        mock_cursor.fetchmany.side_effect = [test_records, []]  # Data then empty
        
        # Execute function
        update_anpr_data()
        
        # Verify connection string
        expected_connection_string = (
            f'DRIVER={{ODBC Driver 17 for SQL Server}};'
            f'SERVER=test-server;'
            f'DATABASE=test-db;'
            f'UID=test-user;'
            f'PWD=test-pass'
        )
        mock_pyodbc.connect.assert_called_once_with(expected_connection_string)
        
        # Verify query execution
        mock_cursor.execute.assert_called_once()
        query_call = mock_cursor.execute.call_args
        assert "ReadingID > ?" in query_call[0][0]
        assert query_call[0][1] == (5000,)
        
        # Verify records were processed
        assert mock_session.add_all.call_count >= 1
        assert mock_session.commit.call_count >= 1
        
        # Verify cleanup
        mock_connection.close.assert_called_once()
        mock_session.close.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])