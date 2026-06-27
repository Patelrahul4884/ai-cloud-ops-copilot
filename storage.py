import logging
import decimal
import boto3
from botocore.exceptions import ClientError
from botocore.config import Config
from typing import Dict, Any, List, Optional

# Configure structured logging
logger = logging.getLogger("incident_storage")
logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "module": "%(name)s", "message": "%(message)s"}'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

TABLE_NAME = "CloudOpsIncidents"

# Retry configuration for production robustness
BOTO3_CONFIG = Config(
    retries={
        "max_attempts": 3,
        "mode": "standard"
    }
)

def float_to_decimal(obj: Any) -> Any:
    """
    Recursively converts float values to decimal.Decimal for DynamoDB compatibility.
    """
    if isinstance(obj, float):
        return decimal.Decimal(str(obj))
    elif isinstance(obj, dict):
        return {k: float_to_decimal(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [float_to_decimal(x) for x in obj]
    return obj

def decimal_to_float(obj: Any) -> Any:
    """
    Recursively converts decimal.Decimal values to standard Python float/int for JSON compatibility.
    """
    if isinstance(obj, decimal.Decimal):
        if obj % 1 == 0:
            return int(obj)
        return float(obj)
    elif isinstance(obj, dict):
        return {k: decimal_to_float(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [decimal_to_float(x) for x in obj]
    return obj

def save_incident(
    incident_data: Dict[str, Any],
    session: boto3.Session,
    region: str = "us-east-1"
) -> bool:
    """
    Persists an enriched incident payload into the DynamoDB incidents table.
    
    Args:
        incident_data (Dict[str, Any]): Complete incident configuration.
        session (boto3.Session): Boto3 session.
        region (str): AWS Region.
        
    Returns:
        bool: True if save succeeded, False otherwise.
    """
    logger.info(f"Saving incident {incident_data.get('incident_id')} to DynamoDB table {TABLE_NAME}")
    try:
        db_resource = session.resource("dynamodb", region_name=region, config=BOTO3_CONFIG)
        table = db_resource.Table(TABLE_NAME)
        
        # Prepare item for DynamoDB (convert floats)
        db_item = float_to_decimal(incident_data)
        
        table.put_item(Item=db_item)
        logger.info(f"Successfully saved incident {incident_data.get('incident_id')} to DynamoDB")
        return True
    except ClientError as e:
        logger.error(
            f"AWS ClientError saving incident {incident_data.get('incident_id')} to DynamoDB: {e}",
            exc_info=True
        )
        return False
    except Exception as e:
        logger.error(
            f"Unexpected error saving incident {incident_data.get('incident_id')} to DynamoDB: {e}",
            exc_info=True
        )
        return False

def get_incident(
    incident_id: str,
    session: boto3.Session,
    region: str = "us-east-1"
) -> Optional[Dict[str, Any]]:
    """
    Retrieves a single incident by its UUID.
    
    Args:
        incident_id (str): UUID Partition Key.
        session (boto3.Session): Boto3 session.
        region (str): AWS Region.
        
    Returns:
        Optional[Dict[str, Any]]: Parsed Python dictionary of the incident or None.
    """
    logger.info(f"Retrieving incident {incident_id} from DynamoDB")
    try:
        db_resource = session.resource("dynamodb", region_name=region, config=BOTO3_CONFIG)
        table = db_resource.Table(TABLE_NAME)
        
        response = table.get_item(Key={"incident_id": incident_id})
        item = response.get("Item")
        if item:
            logger.info(f"Found incident {incident_id} in DynamoDB")
            return decimal_to_float(item)
        else:
            logger.warning(f"Incident {incident_id} not found in DynamoDB")
            return None
    except ClientError as e:
        logger.error(f"AWS ClientError retrieving incident {incident_id}: {e}", exc_info=True)
        return None
    except Exception as e:
        logger.error(f"Unexpected error retrieving incident {incident_id}: {e}", exc_info=True)
        return None

def list_recent_incidents(
    limit: int,
    session: boto3.Session,
    region: str = "us-east-1"
) -> List[Dict[str, Any]]:
    """
    Lists recent incidents ordered by timestamp descending.
    
    Args:
        limit (int): Maximum number of recent incidents to return.
        session (boto3.Session): Boto3 session.
        region (str): AWS Region.
        
    Returns:
        List[Dict[str, Any]]: List of sorted incidents.
    """
    logger.info(f"Listing up to {limit} recent incidents from DynamoDB")
    try:
        db_resource = session.resource("dynamodb", region_name=region, config=BOTO3_CONFIG)
        table = db_resource.Table(TABLE_NAME)
        
        # Scan is utilized since incident_id is a partition key and no index exists.
        # Note: Scans are expensive for large tables; in production use GSIs.
        response = table.scan(Limit=100)  # Scan a limited pool
        items = response.get("Items", [])
        
        # Sort in memory by timestamp descending
        items.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        
        # Limit results and convert decimals
        recent_items = [decimal_to_float(item) for item in items[:limit]]
        logger.info(f"Successfully retrieved {len(recent_items)} recent incidents")
        return recent_items
    except ClientError as e:
        logger.error(f"AWS ClientError scanning recent incidents: {e}", exc_info=True)
        return []
    except Exception as e:
        logger.error(f"Unexpected error scanning recent incidents: {e}", exc_info=True)
        return []

def find_incidents_by_alarm(
    alarm_name: str,
    session: boto3.Session,
    region: str = "us-east-1"
) -> List[Dict[str, Any]]:
    """
    Queries incidents triggered by a specific CloudWatch Alarm.
    
    Args:
        alarm_name (str): Alarm name.
        session (boto3.Session): Boto3 session.
        region (str): AWS Region.
        
    Returns:
        List[Dict[str, Any]]: List of incidents.
    """
    logger.info(f"Searching incidents with alarm name '{alarm_name}' in DynamoDB")
    try:
        db_resource = session.resource("dynamodb", region_name=region, config=BOTO3_CONFIG)
        table = db_resource.Table(TABLE_NAME)
        
        # Scan with a FilterExpression to find matching alarm names
        response = table.scan(
            FilterExpression="alarm_name = :an",
            ExpressionAttributeValues={":an": alarm_name}
        )
        items = response.get("Items", [])
        
        results = [decimal_to_float(item) for item in items]
        logger.info(f"Found {len(results)} incidents matching alarm name '{alarm_name}'")
        return results
    except ClientError as e:
        logger.error(f"AWS ClientError querying alarm '{alarm_name}': {e}", exc_info=True)
        return []
    except Exception as e:
        logger.error(f"Unexpected error querying alarm '{alarm_name}': {e}", exc_info=True)
        return []
