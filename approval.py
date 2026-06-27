import logging
import datetime
import boto3
from botocore.exceptions import ClientError
from typing import Dict, Any
from storage import TABLE_NAME, BOTO3_CONFIG, float_to_decimal

# Configure structured logging
logger = logging.getLogger("incident_approval")
logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "module": "%(name)s", "message": "%(message)s"}'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

def initialize_approval(
    incident_id: str,
    planner_output: Dict[str, Any],
    session: boto3.Session,
    region: str = "us-east-1"
) -> bool:
    """
    Initializes the approval lifecycle fields for an existing incident in DynamoDB.
    
    Args:
        incident_id (str): Unique incident UUID.
        planner_output (Dict[str, Any]): Structured planner dictionary (remediation choices).
        session (boto3.Session): Boto3 session.
        region (str): AWS region.
        
    Returns:
        bool: True if initialization succeeded, False otherwise.
    """
    logger.info(f"Initializing approval lifecycle for incident {incident_id}")
    try:
        db_resource = session.resource("dynamodb", region_name=region, config=BOTO3_CONFIG)
        table = db_resource.Table(TABLE_NAME)
        
        # Convert floats in planner_output to Decimals
        db_planner_output = float_to_decimal(planner_output)
        
        # Perform UpdateItem to inject the approval fields without overwriting other attributes
        table.update_item(
            Key={"incident_id": incident_id},
            UpdateExpression="SET planner_output = :po, approval_status = :status, approved_by = :ab, approval_timestamp = :at, selected_action = :sa, execution_notes = :en",
            ExpressionAttributeValues={
                ":po": db_planner_output,
                ":status": "Pending",
                ":ab": "N/A",
                ":at": "N/A",
                ":sa": "N/A",
                ":en": "N/A"
            }
        )
        logger.info(f"Successfully initialized approval fields for {incident_id}")
        return True
    except ClientError as e:
        logger.error(f"AWS ClientError initializing approval for {incident_id}: {e}", exc_info=True)
        return False
    except Exception as e:
        logger.error(f"Unexpected error initializing approval for {incident_id}: {e}", exc_info=True)
        return False

def update_approval_status(
    incident_id: str,
    status: str,
    approved_by: str,
    execution_notes: str,
    selected_action_id: str,
    session: boto3.Session,
    region: str = "us-east-1"
) -> bool:
    """
    Updates the approval workflow state in DynamoDB.
    
    Args:
        incident_id (str): Unique incident UUID.
        status (str): New workflow status (Pending, Approved, Rejected, Executed).
        approved_by (str): Name/role of the human reviewer.
        execution_notes (str): Operational logs/audit notes.
        selected_action_id (str): Action ID from the candidates.
        session (boto3.Session): Boto3 session.
        region (str): AWS region.
        
    Returns:
        bool: True if status update succeeded, False otherwise.
    """
    logger.info(f"Updating approval status for incident {incident_id} to '{status}' by '{approved_by}'")
    
    valid_statuses = ["Pending", "Approved", "Rejected", "Executed"]
    if status not in valid_statuses:
        logger.error(f"Invalid status: {status}. Must be one of {valid_statuses}")
        return False
        
    try:
        db_resource = session.resource("dynamodb", region_name=region, config=BOTO3_CONFIG)
        table = db_resource.Table(TABLE_NAME)
        
        timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        table.update_item(
            Key={"incident_id": incident_id},
            UpdateExpression="SET approval_status = :status, approved_by = :ab, approval_timestamp = :at, selected_action = :sa, execution_notes = :en",
            ExpressionAttributeValues={
                ":status": status,
                ":ab": approved_by,
                ":at": timestamp,
                ":sa": selected_action_id,
                ":en": execution_notes
            }
        )
        logger.info(f"Successfully updated approval status for {incident_id} to {status}")
        return True
    except ClientError as e:
        logger.error(f"AWS ClientError updating approval status for {incident_id}: {e}", exc_info=True)
        return False
    except Exception as e:
        logger.error(f"Unexpected error updating approval status for {incident_id}: {e}", exc_info=True)
        return False
