"""
Tests for background tasks module.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from app.tasks import update_anpr_data
from app.models.models import ANPRData


class TestUpdateAnprData:
    """Test cases for update_anpr_data function."""

    @patch('app.tasks.Session')
    @patch('app.tasks.pyodbc')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_success(self, mock_pyodbc, mock_session_class):
        """Test successful ANPR data update."""
        # Mock MSSQL connection and cursor
        mock_mssql_conn = Mock()
        mock_cursor = Mock()
        mock_mssql_conn.cursor.return_value = mock_cursor
        mock_pyodbc.connect.return_value = mock_mssql_conn
        
        # Mock PostgreSQL session
        mock_pg_session = Mock()
        mock_session_class.return_value = mock_pg_session
        
        # Mock existing latest record
        mock_latest_record = Mock()
        mock_latest_record.read_id = 100
        mock_pg_session.exec.return_value.first.return_value = mock_latest_record
        
        # Mock MSSQL query results
        mock_rows = [
            (101, 1, "ABC123", datetime(2024, 1, 1, 10, 0, 0)),
            (102, 2, "XYZ789", datetime(2024, 1, 1, 10, 1, 0)),
        ]
        mock_cursor.fetchmany.side_effect = [mock_rows, []]  # First batch, then empty
        
        # Mock no existing records in PostgreSQL
        mock_pg_session.exec.return_value.first.side_effect = [
            mock_latest_record,  # For getting latest read_id
            None,  # For checking existing record 101
            None,  # For checking existing record 102
        ]
        
        # Execute the function
        update_anpr_data()
        
        # Verify MSSQL connection
        mock_pyodbc.connect.assert_called_once()
        mock_cursor.execute.assert_called_once()
        
        # Verify PostgreSQL operations
        assert mock_pg_session.add_all.call_count >= 1
        assert mock_pg_session.commit.call_count >= 1
        mock_pg_session.close.assert_called_once()
        mock_mssql_conn.close.assert_called_once()

    @patch('app.tasks.PYODBC_AVAILABLE', False)
    def test_update_anpr_data_pyodbc_not_available(self):
        """Test when pyodbc is not available."""
        # Execute the function (should return early)
        update_anpr_data()
        
        # Function should return early without doing anything

    @patch('app.tasks.Session')
    @patch('app.tasks.pyodbc')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_no_new_records(self, mock_pyodbc, mock_session_class):
        """Test when no new records are found."""
        # Mock MSSQL connection and cursor
        mock_mssql_conn = Mock()
        mock_cursor = Mock()
        mock_mssql_conn.cursor.return_value = mock_cursor
        mock_pyodbc.connect.return_value = mock_mssql_conn
        
        # Mock PostgreSQL session
        mock_pg_session = Mock()
        mock_session_class.return_value = mock_pg_session
        
        # Mock existing latest record
        mock_latest_record = Mock()
        mock_latest_record.read_id = 100
        mock_pg_session.exec.return_value.first.return_value = mock_latest_record
        
        # Mock empty MSSQL query results
        mock_cursor.fetchmany.return_value = []
        
        # Execute the function
        update_anpr_data()
        
        # Verify no records were added
        mock_pg_session.add_all.assert_not_called()
        mock_pg_session.commit.assert_not_called()

    @patch('app.tasks.Session')
    @patch('app.tasks.pyodbc')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_skip_existing_records(self, mock_pyodbc, mock_session_class):
        """Test skipping records that already exist."""
        # Mock MSSQL connection and cursor
        mock_mssql_conn = Mock()
        mock_cursor = Mock()
        mock_mssql_conn.cursor.return_value = mock_cursor
        mock_pyodbc.connect.return_value = mock_mssql_conn
        
        # Mock PostgreSQL session
        mock_pg_session = Mock()
        mock_session_class.return_value = mock_pg_session
        
        # Mock existing latest record
        mock_latest_record = Mock()
        mock_latest_record.read_id = 100
        
        # Mock existing record check
        mock_existing_record = Mock()
        mock_pg_session.exec.return_value.first.side_effect = [
            mock_latest_record,  # For getting latest read_id
            mock_existing_record,  # Record already exists
        ]
        
        # Mock MSSQL query results
        mock_rows = [(101, 1, "ABC123", datetime(2024, 1, 1, 10, 0, 0))]
        mock_cursor.fetchmany.side_effect = [mock_rows, []]
        
        # Execute the function
        update_anpr_data()
        
        # Verify no records were added (existing record was skipped)
        mock_pg_session.add_all.assert_not_called()

    @patch('app.tasks.Session')
    @patch('app.tasks.pyodbc')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_mssql_connection_error(self, mock_pyodbc, mock_session_class):
        """Test handling of MSSQL connection errors."""
        # Create a mock pyodbc.Error
        mock_error = Exception("Connection failed")
        mock_error.__class__.__name__ = "Error"
        
        # Mock MSSQL connection error
        mock_pyodbc.connect.side_effect = mock_error
        mock_pyodbc.Error = Exception
        
        # Mock PostgreSQL session
        mock_pg_session = Mock()
        mock_session_class.return_value = mock_pg_session
        
        # Execute the function (should not raise exception)
        update_anpr_data()
        
        # Verify rollback was called
        mock_pg_session.rollback.assert_called_once()
        mock_pg_session.close.assert_called_once()

    @patch('app.tasks.Session')
    @patch('app.tasks.pyodbc')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_general_exception(self, mock_pyodbc, mock_session_class):
        """Test handling of general exceptions."""
        # Mock MSSQL connection
        mock_mssql_conn = Mock()
        mock_pyodbc.connect.return_value = mock_mssql_conn
        
        # Mock PostgreSQL session with exception
        mock_pg_session = Mock()
        mock_session_class.return_value = mock_pg_session
        mock_pg_session.exec.side_effect = Exception("Database error")
        
        # Execute the function (should not raise exception)
        update_anpr_data()
        
        # Verify cleanup was performed
        mock_pg_session.rollback.assert_called_once()
        mock_pg_session.close.assert_called_once()
        mock_mssql_conn.close.assert_called_once()

    @patch('app.tasks.Session')
    @patch('app.tasks.pyodbc')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_batch_processing(self, mock_pyodbc, mock_session_class):
        """Test batch processing of large datasets."""
        # Mock MSSQL connection and cursor
        mock_mssql_conn = Mock()
        mock_cursor = Mock()
        mock_mssql_conn.cursor.return_value = mock_cursor
        mock_pyodbc.connect.return_value = mock_mssql_conn
        
        # Mock PostgreSQL session
        mock_pg_session = Mock()
        mock_session_class.return_value = mock_pg_session
        
        # Mock no existing latest record (start from 0)
        mock_pg_session.exec.return_value.first.side_effect = [
            None,  # No latest record
            None, None, None,  # No existing records for the new ones
        ]
        
        # Mock large batch of MSSQL results (more than batch_size=100)
        mock_rows_batch1 = [(i, 1, f"PLATE{i}", datetime(2024, 1, 1, 10, 0, 0)) for i in range(1, 101)]
        mock_rows_batch2 = [(i, 1, f"PLATE{i}", datetime(2024, 1, 1, 10, 0, 0)) for i in range(101, 151)]
        mock_cursor.fetchmany.side_effect = [mock_rows_batch1, mock_rows_batch2, []]
        
        # Execute the function
        update_anpr_data()
        
        # Verify multiple batches were processed
        assert mock_pg_session.add_all.call_count >= 2
        assert mock_pg_session.commit.call_count >= 2

    @patch('app.tasks.Session')
    @patch('app.tasks.pyodbc')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_no_existing_records(self, mock_pyodbc, mock_session_class):
        """Test when no existing records in PostgreSQL (first run)."""
        # Mock MSSQL connection and cursor
        mock_mssql_conn = Mock()
        mock_cursor = Mock()
        mock_mssql_conn.cursor.return_value = mock_cursor
        mock_pyodbc.connect.return_value = mock_mssql_conn
        
        # Mock PostgreSQL session
        mock_pg_session = Mock()
        mock_session_class.return_value = mock_pg_session
        
        # Mock no existing records (first run)
        mock_pg_session.exec.return_value.first.side_effect = [
            None,  # No latest record
            None,  # No existing record for new one
        ]
        
        # Mock MSSQL query results
        mock_rows = [(1, 1, "ABC123", datetime(2024, 1, 1, 10, 0, 0))]
        mock_cursor.fetchmany.side_effect = [mock_rows, []]
        
        # Execute the function
        update_anpr_data()
        
        # Verify query used read_id > 0 (since no existing records)
        mock_cursor.execute.assert_called_once()
        args = mock_cursor.execute.call_args[0]
        assert args[1] == (0,)  # Should query for read_id > 0 