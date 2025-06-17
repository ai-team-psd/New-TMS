"""
Fixed tests for update_anpr_data function with proper mock configuration.
These tests avoid the pyodbc.Error mock issues by using more reliable test patterns.
"""

import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, date, time
from freezegun import freeze_time

from app.tasks import update_anpr_data


class TestUpdateANPRDataFixed:
    """Fixed tests that avoid mock configuration issues."""

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_mssql_connection_error_fixed(self, mock_session_class, mock_pyodbc):
        """Test MSSQL connection error handling with proper exception mocking."""
        # Create a proper exception class that inherits from BaseException
        class MockPyodbcError(Exception):
            """Mock pyodbc.Error that properly inherits from BaseException."""
            pass
        
        # Set up the mock properly
        mock_pyodbc.Error = MockPyodbcError
        mock_pyodbc.connect.side_effect = MockPyodbcError("MSSQL connection failed")
        
        # Mock session (won't be created due to MSSQL failure)
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Execute function (should not raise exception)
        update_anpr_data()
        
        # Verify error was handled - pg_session should be None, so no rollback
        mock_session.rollback.assert_not_called()
        mock_session.close.assert_not_called()

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_database_commit_error_fixed(self, mock_session_class, mock_pyodbc):
        """Test database commit error handling with proper cleanup."""
        # Set up MSSQL mocks
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # Set up session mock
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Mock successful queries but failing commit
        mock_session.exec.return_value.first.side_effect = [None, None]  # No existing records
        mock_mssql_rows = [(1001, "ABC123", date(2024, 1, 15), time(14, 30), 5)]
        mock_cursor.fetchmany.side_effect = [mock_mssql_rows, []]
        
        # Make commit fail
        mock_session.commit.side_effect = Exception("Database commit failed")
        
        # Execute function
        update_anpr_data()
        
        # Verify error handling
        mock_session.rollback.assert_called()
        mock_session.close.assert_called()
        mock_connection.close.assert_called()

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_postgresql_session_error_fixed(self, mock_session_class, mock_pyodbc):
        """Test PostgreSQL session creation error handling."""
        # Set up MSSQL mocks successfully
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        # Make session creation fail
        mock_session_class.side_effect = Exception("PostgreSQL session creation failed")
        
        # Execute function
        update_anpr_data()
        
        # Verify cleanup - only MSSQL connection should be closed
        mock_connection.close.assert_called()

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    def test_update_anpr_data_successful_error_free_execution(self, mock_session_class, mock_pyodbc):
        """Test completely successful execution without any errors."""
        # Set up all mocks for success
        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_pyodbc.connect.return_value = mock_connection
        mock_connection.cursor.return_value = mock_cursor
        
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Mock no existing records, some new records
        mock_session.exec.return_value.first.side_effect = [None, None, None]
        mock_mssql_rows = [
            (1001, "ABC123", date(2024, 1, 15), time(14, 30), 5),
            (1002, "XYZ789", date(2024, 1, 15), time(15, 45), 6)
        ]
        mock_cursor.fetchmany.side_effect = [mock_mssql_rows, []]
        
        # Execute function
        update_anpr_data()
        
        # Verify successful execution
        mock_session.add_all.assert_called()
        mock_session.commit.assert_called()
        mock_session.rollback.assert_not_called()  # No errors, no rollback
        
        # Verify cleanup
        mock_connection.close.assert_called()
        mock_session.close.assert_called()

    @patch('app.tasks.pyodbc')
    @patch('app.tasks.Session')
    @patch('app.tasks.PYODBC_AVAILABLE', True)
    @patch('app.tasks.app_logger')
    def test_update_anpr_data_error_logging_verification(self, mock_logger, mock_session_class, mock_pyodbc):
        """Test that errors are properly logged."""
        # Create proper exception class
        class MockPyodbcError(Exception):
            pass
        
        mock_pyodbc.Error = MockPyodbcError
        mock_pyodbc.connect.side_effect = MockPyodbcError("Connection failed")
        
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session
        
        # Execute function
        update_anpr_data()
        
        # Verify error was logged (the function now logs all errors as general errors)
        mock_logger.error.assert_called_with("❌ Error updating ANPR data: Connection failed")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])