"""
Comprehensive tests for ANPR data update scheduler functions.
Tests both standard and optimized implementations with mocked MSSQL data.
"""
import pytest
from datetime import datetime, date, time
from unittest.mock import Mock, MagicMock, patch
from typing import List, Tuple, Any
import uuid

from sqlmodel import Session, select
# Using standard mock instead of pytest-mock for broader compatibility

from app.tasks import update_anpr_data, update_anpr_data_best_available
from app.tasks_optimized import update_anpr_data_optimized
from app.models.models import ANPRData
from app.core.db import engine


class TestANPRTasks:
    """Test suite for ANPR data update functions."""

    @pytest.fixture
    def mock_mssql_data(self) -> List[Tuple[int, str, date, time, int]]:
        """Generate mock MSSQL data for testing."""
        return [
            (2147483649, "ABC123", date(2024, 6, 24), time(10, 30, 0), 1),
            (2147483650, "XYZ789", date(2024, 6, 24), time(10, 31, 0), 2),
            (2147483651, "DEF456", date(2024, 6, 24), time(10, 32, 0), 1),
            (2147483652, None, date(2024, 6, 24), time(10, 33, 0), None),  # Test null values
            (2147483653, "GHI789", None, time(10, 34, 0), 3),  # Test null date
            (2147483654, "JKL012", date(2024, 6, 24), None, 4),  # Test null time
        ]

    @pytest.fixture
    def mock_existing_anpr_data(self) -> List[ANPRData]:
        """Generate existing ANPR data in database."""
        return [
            ANPRData(
                id=uuid.uuid4(),
                read_id=2147483648,
                cam_number=1,
                plate_number="OLD123",
                created_at=datetime(2024, 6, 24, 9, 0, 0),
                updated_at=datetime(2024, 6, 24, 9, 0, 0)
            )
        ]

    @pytest.fixture
    def mock_pyodbc_connection(self, mocker, mock_mssql_data):
        """Mock pyodbc connection and cursor with test data."""
        # Mock pyodbc module availability
        mocker.patch("app.tasks.PYODBC_AVAILABLE", True)
        mocker.patch("app.tasks_optimized.PYODBC_AVAILABLE", True)
        
        # Create mock connection and cursor
        mock_cursor = Mock()
        mock_connection = Mock()
        mock_connection.cursor.return_value = mock_cursor
        
        # Configure cursor to return mock data in batches
        mock_cursor.fetchmany.side_effect = [
            mock_mssql_data[:3],  # First batch
            mock_mssql_data[3:],  # Second batch
            [],  # End of data
        ]
        
        # Mock pyodbc.connect
        mock_pyodbc_connect = mocker.patch("app.tasks.pyodbc.connect")
        mock_pyodbc_connect.return_value = mock_connection
        
        # Also mock for optimized module
        mock_pyodbc_connect_opt = mocker.patch("app.tasks_optimized.pyodbc.connect")
        mock_pyodbc_connect_opt.return_value = mock_connection
        
        return mock_connection, mock_cursor

    @pytest.fixture
    def mock_database_session(self, mocker: MockerFixture, mock_existing_anpr_data):
        """Mock database session for PostgreSQL operations."""
        mock_session = Mock(spec=Session)
        
        # Mock session context manager
        mock_session.__enter__ = Mock(return_value=mock_session)
        mock_session.__exit__ = Mock(return_value=None)
        
        # Mock existing data query
        mock_result = Mock()
        mock_result.first.return_value = mock_existing_anpr_data[0] if mock_existing_anpr_data else None
        mock_session.exec.return_value = mock_result
        
        # Mock Session creation
        mocker.patch("app.tasks.Session", return_value=mock_session)
        mocker.patch("app.tasks_optimized.Session", return_value=mock_session)
        
        return mock_session

    @pytest.fixture
    def mock_settings(self, mocker: MockerFixture):
        """Mock application settings."""
        mock_settings = Mock()
        mock_settings.MSSQL_SERVER = "test-server"
        mock_settings.MSSQL_DB = "test-db"
        mock_settings.MSSQL_USER = "test-user"
        mock_settings.MSSQL_PASSWORD = "test-password"
        mock_settings.POSTGRES_SERVER = "localhost"
        mock_settings.POSTGRES_PORT = 5432
        mock_settings.POSTGRES_USER = "postgres"
        mock_settings.POSTGRES_PASSWORD = "password"
        mock_settings.POSTGRES_DB = "test_db"
        
        mocker.patch("app.tasks.settings", mock_settings)
        mocker.patch("app.tasks_optimized.settings", mock_settings)
        
        return mock_settings

    def test_update_anpr_data_standard_success(
        self, 
        mock_pyodbc_connection, 
        mock_database_session, 
        mock_settings,
        mock_mssql_data,
        caplog
    ):
        """Test standard ANPR data update function with successful execution."""
        mock_connection, mock_cursor = mock_pyodbc_connection
        
        # Execute the function
        update_anpr_data()
        
        # Verify MSSQL connection was established
        assert mock_connection.cursor.called
        assert mock_cursor.execute.called
        
        # Verify SQL query was executed correctly
        executed_query = mock_cursor.execute.call_args[0][0]
        assert "SELECT ReadingID, Plate, Date, Time, CameraID" in executed_query
        assert "FROM [dbo].[Vw_ReadingData2]" in executed_query
        assert "WHERE ReadingID > ?" in executed_query
        
        # Verify database session operations
        assert mock_database_session.add_all.called
        assert mock_database_session.commit.called
        
        # Verify logging
        assert "Starting ANPR data update from MSSQL" in caplog.text
        assert "✅ ANPR data update completed successfully" in caplog.text

    def test_update_anpr_data_optimized_success(
        self, 
        mock_pyodbc_connection, 
        mock_database_session, 
        mock_settings,
        mock_mssql_data,
        caplog
    ):
        """Test optimized ANPR data update function with successful execution."""
        mock_connection, mock_cursor = mock_pyodbc_connection
        
        # Mock ThreadPoolExecutor
        with patch("app.tasks_optimized.ThreadPoolExecutor") as mock_executor:
            mock_future = Mock()
            mock_future.result.return_value = {"inserted": 3, "skipped": 0}
            mock_executor.return_value.__enter__.return_value.submit.return_value = mock_future
            
            # Execute the function
            update_anpr_data_optimized()
        
        # Verify MSSQL connection was established
        assert mock_connection.cursor.called
        assert mock_cursor.execute.called
        
        # Verify threading was used
        assert mock_executor.called
        
        # Verify logging includes optimization metrics
        assert "🚀 Starting optimized ANPR data update from MSSQL" in caplog.text
        assert "✅ Optimized ANPR data update completed successfully!" in caplog.text
        assert "Performance Statistics" in caplog.text

    def test_update_anpr_data_pyodbc_unavailable(self, mocker: MockerFixture, caplog):
        """Test behavior when pyodbc is not available."""
        # Mock pyodbc as unavailable
        mocker.patch("app.tasks.PYODBC_AVAILABLE", False)
        
        # Execute the function
        update_anpr_data()
        
        # Verify appropriate warning was logged
        assert "pyodbc not available" in caplog.text
        assert "ODBC driver not installed" in caplog.text

    def test_update_anpr_data_mssql_connection_error(
        self, 
        mocker: MockerFixture, 
        mock_settings,
        caplog
    ):
        """Test handling of MSSQL connection errors."""
        # Mock pyodbc available but connection fails
        mocker.patch("app.tasks.PYODBC_AVAILABLE", True)
        mock_pyodbc_connect = mocker.patch("app.tasks.pyodbc.connect")
        mock_pyodbc_connect.side_effect = Exception("Connection failed")
        
        # Execute the function
        update_anpr_data()
        
        # Verify error was logged
        assert "❌ Error updating ANPR data" in caplog.text
        assert "Connection failed" in caplog.text

    def test_update_anpr_data_database_error(
        self, 
        mock_pyodbc_connection, 
        mocker: MockerFixture,
        mock_settings,
        caplog
    ):
        """Test handling of database errors during insertion."""
        mock_connection, mock_cursor = mock_pyodbc_connection
        
        # Mock database session that raises an error
        mock_session = Mock()
        mock_session.__enter__ = Mock(return_value=mock_session)
        mock_session.__exit__ = Mock(return_value=None)
        mock_session.add_all.side_effect = Exception("Database error")
        
        mocker.patch("app.tasks.Session", return_value=mock_session)
        
        # Execute the function
        update_anpr_data()
        
        # Verify error handling
        assert mock_session.rollback.called
        assert "❌ Error updating ANPR data" in caplog.text

    def test_update_anpr_data_large_read_id_values(
        self, 
        mock_pyodbc_connection, 
        mock_database_session, 
        mock_settings
    ):
        """Test that large read_id values (> INTEGER limit) are handled correctly."""
        mock_connection, mock_cursor = mock_pyodbc_connection
        
        # Override with very large read_id values
        large_values = [
            (9223372036854775800, "TEST1", date(2024, 6, 24), time(10, 30, 0), 1),
            (9223372036854775801, "TEST2", date(2024, 6, 24), time(10, 31, 0), 2),
        ]
        mock_cursor.fetchmany.side_effect = [large_values, []]
        
        # Execute the function
        update_anpr_data()
        
        # Verify that add_all was called (indicating records were processed)
        assert mock_database_session.add_all.called
        
        # Get the records that were added
        added_records = mock_database_session.add_all.call_args[0][0]
        
        # Verify large read_id values are preserved
        assert any(record.read_id == 9223372036854775800 for record in added_records)
        assert any(record.read_id == 9223372036854775801 for record in added_records)

    def test_update_anpr_data_null_value_handling(
        self, 
        mock_pyodbc_connection, 
        mock_database_session, 
        mock_settings
    ):
        """Test proper handling of NULL values from MSSQL."""
        mock_connection, mock_cursor = mock_pyodbc_connection
        
        # Override with null values
        null_values = [
            (2147483660, None, date(2024, 6, 24), time(10, 30, 0), None),  # Null plate and camera
            (2147483661, "VALID", None, time(10, 31, 0), 1),  # Null date
            (2147483662, "VALID2", date(2024, 6, 24), None, 2),  # Null time
        ]
        mock_cursor.fetchmany.side_effect = [null_values, []]
        
        # Execute the function
        update_anpr_data()
        
        # Verify that add_all was called
        assert mock_database_session.add_all.called
        
        # Get the records that were added
        added_records = mock_database_session.add_all.call_args[0][0]
        
        # Verify null handling
        null_plate_record = next(r for r in added_records if r.read_id == 2147483660)
        assert null_plate_record.plate_number == ""  # Should default to empty string
        assert null_plate_record.cam_number == 0  # Should default to 0

    def test_update_anpr_data_duplicate_detection(
        self, 
        mock_pyodbc_connection, 
        mock_database_session, 
        mock_settings,
        caplog
    ):
        """Test that duplicate records are properly detected and skipped."""
        mock_connection, mock_cursor = mock_pyodbc_connection
        
        # Configure session to simulate existing record
        existing_record = Mock()
        existing_record.read_id = 2147483649
        mock_result = Mock()
        mock_result.first.return_value = existing_record
        mock_database_session.exec.return_value = mock_result
        
        # Execute the function
        update_anpr_data()
        
        # Verify duplicate detection logging
        assert "already exists, skipping" in caplog.text

    def test_update_anpr_data_best_available_chooses_optimized(
        self, 
        mocker: MockerFixture,
        caplog
    ):
        """Test that best_available function chooses optimized version when available."""
        # Mock optimized version as available
        mocker.patch("app.tasks.OPTIMIZED_AVAILABLE", True)
        mock_optimized = mocker.patch("app.tasks.update_anpr_data_optimized")
        
        # Execute the function
        update_anpr_data_best_available()
        
        # Verify optimized version was called
        assert mock_optimized.called
        assert "🚀 Using optimized multi-threaded ANPR data update" in caplog.text

    def test_update_anpr_data_best_available_fallback_to_standard(
        self, 
        mocker: MockerFixture,
        caplog
    ):
        """Test that best_available function falls back to standard when optimized unavailable."""
        # Mock optimized version as unavailable
        mocker.patch("app.tasks.OPTIMIZED_AVAILABLE", False)
        mock_standard = mocker.patch("app.tasks.update_anpr_data")
        
        # Execute the function
        update_anpr_data_best_available()
        
        # Verify standard version was called
        assert mock_standard.called
        assert "📋 Using standard ANPR data update" in caplog.text

    def test_update_anpr_optimized_batch_processing(
        self, 
        mock_pyodbc_connection, 
        mock_database_session, 
        mock_settings,
        caplog
    ):
        """Test optimized version's batch processing and threading."""
        mock_connection, mock_cursor = mock_pyodbc_connection
        
        # Create large dataset to test batching
        large_dataset = [
            (2147483650 + i, f"PLATE{i}", date(2024, 6, 24), time(10, 30, i % 60), 1)
            for i in range(2500)  # More than batch size
        ]
        
        # Configure cursor to return large dataset
        mock_cursor.fetchmany.side_effect = [
            large_dataset[:1000],
            large_dataset[1000:2000],
            large_dataset[2000:],
            []
        ]
        
        with patch("app.tasks_optimized.ThreadPoolExecutor") as mock_executor:
            mock_future = Mock()
            mock_future.result.return_value = {"inserted": 1000, "skipped": 0}
            mock_executor.return_value.__enter__.return_value.submit.return_value = mock_future
            
            # Execute the function
            update_anpr_data_optimized()
        
        # Verify batching occurred
        assert mock_executor.called
        assert "📦 Submitted batch" in caplog.text
        assert "⏳ Waiting for all batch processing to complete" in caplog.text

    @pytest.mark.parametrize("batch_size,expected_batches", [
        (500, 5),   # Small batches
        (1000, 3),  # Medium batches
        (2000, 2),  # Large batches
    ])
    def test_optimized_batch_size_configuration(
        self, 
        mock_pyodbc_connection, 
        mock_database_session, 
        mock_settings,
        batch_size,
        expected_batches,
        mocker: MockerFixture
    ):
        """Test that different batch sizes work correctly."""
        # Patch batch size configuration
        with patch("app.tasks_optimized.INSERT_BATCH_SIZE", batch_size):
            mock_connection, mock_cursor = mock_pyodbc_connection
            
            # Create test dataset
            test_data = [
                (2147483650 + i, f"PLATE{i}", date(2024, 6, 24), time(10, 30), 1)
                for i in range(2500)
            ]
            mock_cursor.fetchmany.side_effect = [test_data, []]
            
            with patch("app.tasks_optimized.ThreadPoolExecutor") as mock_executor:
                mock_future = Mock()
                mock_future.result.return_value = {"inserted": batch_size, "skipped": 0}
                mock_executor.return_value.__enter__.return_value.submit.return_value = mock_future
                
                # Execute the function
                update_anpr_data_optimized()
            
            # Verify expected number of submit calls (batches)
            submit_calls = mock_executor.return_value.__enter__.return_value.submit.call_count
            assert submit_calls >= expected_batches - 1  # Allow for remainder batch

    def test_update_anpr_data_performance_metrics(
        self, 
        mock_pyodbc_connection, 
        mock_database_session, 
        mock_settings,
        caplog
    ):
        """Test that performance metrics are logged correctly."""
        mock_connection, mock_cursor = mock_pyodbc_connection
        
        with patch("app.tasks_optimized.ThreadPoolExecutor") as mock_executor:
            mock_future = Mock()
            mock_future.result.return_value = {"inserted": 100, "skipped": 5}
            mock_executor.return_value.__enter__.return_value.submit.return_value = mock_future
            
            # Execute the function
            update_anpr_data_optimized()
        
        # Verify performance metrics are logged
        assert "📊 Performance Statistics:" in caplog.text
        assert "Total records fetched:" in caplog.text
        assert "Total records inserted:" in caplog.text
        assert "Duplicates skipped:" in caplog.text
        assert "Processing time:" in caplog.text
        assert "Insertion rate:" in caplog.text
        assert "Worker threads:" in caplog.text

    def test_mssql_connection_string_formation(
        self, 
        mock_pyodbc_connection, 
        mock_database_session, 
        mock_settings
    ):
        """Test that MSSQL connection string is formed correctly."""
        mock_connection, mock_cursor = mock_pyodbc_connection
        
        # Execute the function
        update_anpr_data()
        
        # Verify connection string components
        import app.tasks
        connect_call = app.tasks.pyodbc.connect.call_args[0][0]
        
        assert "DRIVER={ODBC Driver 17 for SQL Server}" in connect_call
        assert f"SERVER={mock_settings.MSSQL_SERVER}" in connect_call
        assert f"DATABASE={mock_settings.MSSQL_DB}" in connect_call
        assert f"UID={mock_settings.MSSQL_USER}" in connect_call
        assert f"PWD={mock_settings.MSSQL_PASSWORD}" in connect_call

    def test_concurrent_execution_error_isolation(
        self, 
        mock_pyodbc_connection, 
        mock_database_session, 
        mock_settings,
        caplog
    ):
        """Test that errors in one thread don't affect others in optimized version."""
        mock_connection, mock_cursor = mock_pyodbc_connection
        
        with patch("app.tasks_optimized.ThreadPoolExecutor") as mock_executor:
            # Simulate one successful future and one failed future
            success_future = Mock()
            success_future.result.return_value = {"inserted": 100, "skipped": 0}
            
            error_future = Mock()
            error_future.result.side_effect = Exception("Thread error")
            
            mock_executor.return_value.__enter__.return_value.submit.side_effect = [
                success_future, error_future
            ]
            
            # Execute the function
            update_anpr_data_optimized()
        
        # Verify error isolation
        assert "❌ Batch processing failed" in caplog.text
        assert "Thread error" in caplog.text