"""
ANPR Alert Processing Service

This module handles the core logic for processing ANPR detections and generating alerts
based on configured rules and vehicle data.
"""

import logging
from datetime import datetime
from typing import Optional, List
from sqlmodel import Session, select, and_, or_, text
from fastapi import HTTPException

from app.models.models import (
    ANPRData, 
    Vehicles, 
    AlertRule, 
    ANPRAlert, 
    AlertType, 
    AlertPriority,
    ANPRAlertCreate
)
from app.core.db import engine
from app.core.logger import app_logger, alert_perf_logger

# Remove redundant module-level logger - using optimized app_logger instead


class AlertProcessor:
    """
    Core service for processing ANPR detections and generating alerts.
    
    This service handles:
    - Matching ANPR detections to vehicles in the database
    - Evaluating alert rules against detected vehicles
    - Generating alerts based on rule criteria
    - Critical plate number matching with concatenated format
    - Optimized production logging with batch processing
    """

    def __init__(self):
        # Use optimized app_logger instead of creating new logger instance
        # Batch logging counters for production efficiency
        self._detection_count = 0
        self._alert_count = 0
        self._last_batch_log = datetime.now()
        self._high_priority_alerts = 0

    async def process_anpr_detection(self, anpr_data: ANPRData) -> List[ANPRAlert]:
        """
        Main processing method for ANPR detections with optimized production logging.
        
        Args:
            anpr_data: The ANPR detection data to process
            
        Returns:
            List of generated alerts (if any)
        """
        try:
            # Increment counters for batch logging
            self._detection_count += 1
            
            with Session(engine) as session:
                # Step 1: Find matching vehicle by plate number
                vehicle = await self.match_vehicle_by_plate(session, anpr_data.plate_number)
                
                if not vehicle:
                    # Only log missing vehicles occasionally to avoid log spam
                    if self._detection_count % 100 == 0:  # Every 100th detection
                        app_logger.debug(f"🔍 No vehicle found for plate: {anpr_data.plate_number}")
                    return []
                
                # Step 2: Get all active alert rules
                active_rules = await self.get_active_alert_rules(session)
                
                # Step 3: Evaluate each rule against the vehicle and generate alerts
                generated_alerts = []
                for rule in active_rules:
                    alerts = await self.evaluate_alert_rule(session, rule, vehicle, anpr_data)
                    generated_alerts.extend(alerts)
                
                # Update alert counters
                self._alert_count += len(generated_alerts)
                
                # Check for high-priority alerts
                high_priority_count = sum(1 for alert in generated_alerts 
                                        if self._is_high_priority_alert(alert))
                self._high_priority_alerts += high_priority_count
                
                # Batch logging every 50 detections or 5 minutes
                now = datetime.now()
                if (self._detection_count % 50 == 0 or 
                    (now - self._last_batch_log).total_seconds() > 300):
                    
                    app_logger.info(
                        f"📊 ANPR Processing Status: {self._detection_count} detections, "
                        f"{self._alert_count} alerts generated, "
                        f"{self._high_priority_alerts} high-priority (last batch)"
                    )
                    self._last_batch_log = now
                    # Reset counters for next batch
                    if self._detection_count >= 50:
                        self._detection_count = 0
                        self._alert_count = 0
                        self._high_priority_alerts = 0
                
                # Only log individual alerts for high-priority cases
                if generated_alerts:
                    if high_priority_count > 0:
                        app_logger.warning(
                            f"🚨 HIGH PRIORITY: Generated {len(generated_alerts)} alerts "
                            f"({high_priority_count} high-priority) for vehicle {vehicle.id} "
                            f"plate {anpr_data.plate_number} on camera {anpr_data.cam_number}"
                        )
                    else:
                        # Normal priority - only debug level
                        app_logger.debug(
                            f"Generated {len(generated_alerts)} alerts for detection {anpr_data.id}"
                        )
                
                return generated_alerts
                
        except Exception as e:
            # Always log errors at ERROR level
            app_logger.error(
                f"❌ ANPR alert processing failed for detection {anpr_data.id}: {str(e)}", 
                exc_info=True
            )
            raise
    
    def _is_high_priority_alert(self, alert: ANPRAlert) -> bool:
        """
        Check if an alert is high priority based on vehicle criteria.
        
        Args:
            alert: The ANPR alert to check
            
        Returns:
            True if alert is high priority, False otherwise
        """
        try:
            # Define high-priority criteria for Arabic TMS
            high_priority_types = [
                "stolen_vehicle", 
                "wanted_person", 
                "security_alert", 
                "diplomatic_vehicle",
                "emergency_vehicle"
            ]
            
            return (alert.alert_type and 
                    any(priority_type in str(alert.alert_type).lower() 
                        for priority_type in high_priority_types))
        except Exception:
            return False

    async def match_vehicle_by_plate(self, session: Session, plate_number: str) -> Optional[Vehicles]:
        """
        Find vehicle in database by matching plate number.
        
        CRITICAL: ANPRData has plate_number field (e.g., '39-22814')
        CRITICAL: Vehicles has TWO plate fields: plat_num_extid and plat_num
        CRITICAL: Must concatenate vehicle plate fields with '-' for matching:
        - WHERE CONCAT(plat_num_extid, '-', plat_num) = anpr_data.plate_number
        - Example: plat_num_extid='39' + '-' + plat_num='22814' = '39-22814'
        
        Args:
            session: Database session
            plate_number: Plate number from ANPR detection (e.g., '39-22814')
            
        Returns:
            Matching vehicle or None
        """
        try:
            if not plate_number or plate_number.strip() == "":
                return None
            
            # Clean the plate number
            clean_plate = plate_number.strip()
            
            # Primary query: Case-sensitive exact match using SQL concatenation
            # Since plate fields are integers, we use SQL CONCAT function directly
            statement = select(Vehicles).where(
                text("CONCAT(plat_num_extid, '-', plat_num) = :plate_number")
            ).params(plate_number=clean_plate)
            
            result = session.exec(statement).first()
            
            if result:
                app_logger.debug(f"Found vehicle with exact match for plate: {clean_plate}")
                return result
            
            # Fallback: Case-insensitive match for OCR errors
            statement_lower = select(Vehicles).where(
                text("LOWER(CONCAT(plat_num_extid, '-', plat_num)) = LOWER(:plate_number)")
            ).params(plate_number=clean_plate)
            
            result = session.exec(statement_lower).first()
            
            if result:
                app_logger.debug(f"Found vehicle with case-insensitive match for plate: {clean_plate}")
                return result
            
            # Additional fallback: Try fuzzy matching for OCR errors
            # This could be implemented later for handling OCR recognition errors
            
            app_logger.debug(f"No vehicle found for plate: {clean_plate}")
            return None
            
        except Exception as e:
            app_logger.error(f"Error matching vehicle by plate {plate_number}: {str(e)}")
            return None

    async def get_active_alert_rules(self, session: Session) -> List[AlertRule]:
        """
        Get all active alert rules from the database.
        
        Args:
            session: Database session
            
        Returns:
            List of active alert rules
        """
        try:
            statement = select(AlertRule).where(AlertRule.is_active == True)
            return list(session.exec(statement).all())
        except Exception as e:
            app_logger.error(f"Error fetching active alert rules: {str(e)}")
            return []

    async def evaluate_alert_rule(
        self, 
        session: Session, 
        rule: AlertRule, 
        vehicle: Vehicles, 
        anpr_data: ANPRData
    ) -> List[ANPRAlert]:
        """
        Evaluate a specific alert rule against a vehicle and ANPR detection.
        
        Args:
            session: Database session
            rule: Alert rule to evaluate
            vehicle: Vehicle that was detected
            anpr_data: ANPR detection data
            
        Returns:
            List of generated alerts (0 or 1 typically)
        """
        try:
            alerts_to_generate = []
            
            # Check if rule matches vehicle criteria
            should_alert = False
            alert_reasons = []
            
            # Check vehicle need flag if enabled in rule
            if rule.check_veh_need and vehicle.veh_need:
                should_alert = True
                alert_reasons.append("veh_need")
                app_logger.debug(f"Vehicle {vehicle.id} matches veh_need criteria")
            
            # Check vehicle class if specified in rule
            if rule.vehicle_classes and vehicle.veh_class:
                # Check if vehicle class matches any of the rule's target classes
                vehicle_class_lower = vehicle.veh_class.lower()
                for target_class in rule.vehicle_classes:
                    if target_class.lower() in vehicle_class_lower:
                        should_alert = True
                        alert_reasons.append("veh_class")
                        app_logger.debug(f"Vehicle {vehicle.id} matches class criteria: {target_class}")
                        break
            
            # Generate alert if criteria are met
            if should_alert:
                alert = await self.generate_alert(session, rule, vehicle, anpr_data, alert_reasons)
                if alert:
                    alerts_to_generate.append(alert)
            
            return alerts_to_generate
            
        except Exception as e:
            app_logger.error(f"Error evaluating alert rule {rule.id}: {str(e)}")
            return []

    async def generate_alert(
        self, 
        session: Session, 
        rule: AlertRule, 
        vehicle: Vehicles, 
        anpr_data: ANPRData,
        alert_reasons: List[str]
    ) -> Optional[ANPRAlert]:
        """
        Generate an alert based on rule, vehicle, and ANPR data.
        
        Args:
            session: Database session
            rule: Alert rule that triggered
            vehicle: Vehicle that was detected
            anpr_data: ANPR detection data
            alert_reasons: Reasons why alert was triggered
            
        Returns:
            Generated alert or None if failed
        """
        try:
            # Determine alert type based on reasons
            if "veh_need" in alert_reasons and "veh_class" in alert_reasons:
                alert_type = AlertType.both
            elif "veh_need" in alert_reasons:
                alert_type = AlertType.veh_need
            else:
                alert_type = AlertType.veh_class
            
            # Generate alert message from template
            alert_message = await self.generate_alert_message(rule, vehicle, anpr_data, alert_reasons)
            
            # Collect vehicle metadata for the alert
            vehicle_metadata = {
                "veh_class": vehicle.veh_class,
                "veh_city": vehicle.veh_city,
                "fuel_type": vehicle.fuel_type,
                "eng_capacity": vehicle.eng_capcity,
                "veh_need": vehicle.veh_need,
                "full_plate": f"{vehicle.plat_num_extid}-{vehicle.plat_num}"
            }
            
            # Create alert instance
            alert_data = ANPRAlertCreate(
                alert_rule_id=rule.id,
                anpr_data_id=anpr_data.id,
                vehicle_id=vehicle.id,
                camera_number=anpr_data.cam_number,
                plate_number=anpr_data.plate_number,
                alert_type=alert_type,
                alert_priority=rule.alert_priority,
                alert_message=alert_message,
                detection_timestamp=anpr_data.created_at,
                vehicle_metadata=vehicle_metadata
            )
            
            # Save alert to database
            db_alert = ANPRAlert.model_validate(alert_data)
            session.add(db_alert)
            session.commit()
            session.refresh(db_alert)
            
            # Log to performance tracker
            alert_perf_logger.info(f"Alert generated - Rule: {rule.rule_name} - Vehicle: {vehicle.id} - Camera: {anpr_data.cam_number}")
            
            app_logger.info(f"Generated alert {db_alert.id} for vehicle {vehicle.id} on camera {anpr_data.cam_number}")
            
            # Send notifications (implement later)
            # await self.send_notifications(db_alert)
            
            return db_alert
            
        except Exception as e:
            app_logger.error(f"Error generating alert: {str(e)}")
            session.rollback()
            return None

    async def generate_alert_message(
        self, 
        rule: AlertRule, 
        vehicle: Vehicles, 
        anpr_data: ANPRData,
        alert_reasons: List[str]
    ) -> str:
        """
        Generate alert message from template with variable substitution.
        
        Args:
            rule: Alert rule with message template
            vehicle: Vehicle data
            anpr_data: ANPR detection data
            alert_reasons: Why alert was triggered
            
        Returns:
            Formatted alert message
        """
        try:
            # Available variables for template substitution
            variables = {
                'plate_number': anpr_data.plate_number,
                'camera_number': anpr_data.cam_number,
                'vehicle_class': vehicle.veh_class,
                'vehicle_city': vehicle.veh_city,
                'detection_time': anpr_data.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'alert_reasons': ', '.join(alert_reasons),
                'rule_name': rule.rule_name
            }
            
            # Simple template substitution
            message = rule.alert_message_template
            for key, value in variables.items():
                message = message.replace(f'{{{key}}}', str(value or 'N/A'))
            
            return message
            
        except Exception as e:
            app_logger.error(f"Error generating alert message: {str(e)}")
            # Fallback message
            return f"Vehicle {anpr_data.plate_number} detected on camera {anpr_data.cam_number} - Alert rule: {rule.rule_name}"

    async def send_notifications(self, alert: ANPRAlert) -> None:
        """
        Send notifications for generated alerts.
        
        Args:
            alert: Alert to send notifications for
            
        Note: This is a placeholder for notification system integration
        """
        # TODO: Implement notification system
        # - Dashboard notifications (real-time)
        # - Email notifications
        # - SMS notifications
        # - Push notifications
        app_logger.info(f"Notifications sent for alert {alert.id}")


# Global instance
alert_processor = AlertProcessor() 