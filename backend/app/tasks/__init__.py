# Tasks package for TMS background processing

# Import functions from the main tasks_module.py file to resolve naming conflict
from ..tasks_module import (
    update_anpr_data_best_available,
    process_new_anpr_detections_sync,
    cleanup_old_alerts,
    generate_alert_statistics,
)

# Import aggregation tasks from the local module
from .anpr_aggregation_tasks import (
    run_minutely_aggregation,
    run_hourly_aggregation,
    run_daily_aggregation,
    check_aggregation_health,
)
