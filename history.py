import logging
import boto3
from botocore.exceptions import ClientError
from typing import Dict, Any, List
from storage import decimal_to_float, TABLE_NAME, BOTO3_CONFIG

# Configure structured logging
logger = logging.getLogger("incident_history")
logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "module": "%(name)s", "message": "%(message)s"}'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

def extract_section(report_text: str, section_keywords: List[str]) -> str:
    """
    Parses a markdown report to extract a specific section based on matching header keywords.
    
    Args:
        report_text (str): Raw report text in markdown.
        section_keywords (List[str]): Keywords to identify the target header.
        
    Returns:
        str: Extracted text contents of the section.
    """
    if not report_text:
        return "N/A"
        
    lines = report_text.split('\n')
    section_lines = []
    capturing = False
    
    for line in lines:
        stripped = line.strip()
        is_header = False
        
        # Check if line matches standard Markdown headers or numbered section lists
        if stripped.startswith('#') or any(stripped.startswith(f"{i}.") for i in range(1, 15)):
            is_header = True
            
        if is_header:
            if any(kw.lower() in stripped.lower() for kw in section_keywords):
                capturing = True
                continue
            elif capturing:
                # Reached the next section header, stop capturing
                break
                
        if capturing:
            section_lines.append(line)
            
    result = "\n".join(section_lines).strip()
    return result if result else "N/A"

def query_similar_incidents(
    alarm_name: str,
    service: str,
    resource_id: str,
    session: boto3.Session,
    limit: int = 5,
    region: str = "us-east-1"
) -> List[Dict[str, Any]]:
    """
    Queries DynamoDB table for recent incidents sharing the same alarm name, service, or resource.
    
    Args:
        alarm_name (str): Name of the CloudWatch Alarm.
        service (str): AWS service namespace.
        resource_id (str): Affected resource identifier.
        session (boto3.Session): Boto3 session.
        limit (int): Maximum number of recent similar incidents to return.
        region (str): AWS region.
        
    Returns:
        List[Dict[str, Any]]: Top N recent similar incidents sorted by timestamp descending.
    """
    logger.info(f"Querying similar incidents: alarm={alarm_name}, service={service}, resource={resource_id}")
    similar_incidents = []
    
    try:
        db_resource = session.resource("dynamodb", region_name=region, config=BOTO3_CONFIG)
        table = db_resource.Table(TABLE_NAME)
        
        filter_exprs = []
        expression_values = {}
        
        # Avoid matching on "Unknown" or empty strings to prevent false correlations
        if alarm_name and alarm_name != "Unknown":
            filter_exprs.append("alarm_name = :an")
            expression_values[":an"] = alarm_name
            
        if service and service != "Unknown":
            filter_exprs.append("service = :svc")
            expression_values[":svc"] = service
            
        if resource_id and resource_id != "Unknown":
            filter_exprs.append("resource_id = :rid")
            expression_values[":rid"] = resource_id
            
        if not filter_exprs:
            logger.info("No queryable incident details for historical lookup.")
            return []
            
        # Scan with OR criteria to catch related incidents broadly
        filter_expression = " OR ".join(filter_exprs)
        
        response = table.scan(
            FilterExpression=filter_expression,
            ExpressionAttributeValues=expression_values,
            Limit=100
        )
        items = response.get("Items", [])
        
        # Sort in memory by timestamp descending
        items.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        
        # Convert DynamoDB Decimals to standard floats and limit
        similar_incidents = [decimal_to_float(item) for item in items[:limit]]
        logger.info(f"Successfully retrieved {len(similar_incidents)} similar incidents.")
        
    except ClientError as e:
        logger.error(f"AWS ClientError during historical incident lookup: {e}", exc_info=True)
    except Exception as e:
        logger.error(f"Unexpected error during historical incident lookup: {e}", exc_info=True)
        
    return similar_incidents

def summarize_historical_incidents(incidents: List[Dict[str, Any]]) -> str:
    """
    Generates a concise markdown summary of historical incidents.
    
    Args:
        incidents (List[Dict[str, Any]]): List of raw incident dictionaries.
        
    Returns:
        str: Concise markdown context to be injected into the prompt.
    """
    if not incidents:
        return "No previous similar incidents found in operational history."
        
    summaries = []
    for idx, inc in enumerate(incidents, 1):
        timestamp = inc.get("timestamp", "N/A")
        alarm_name = inc.get("alarm_name", "N/A")
        resource = inc.get("resource_id", "N/A")
        score = inc.get("confidence_score", "N/A")
        report = inc.get("analysis_report", "")
        
        # Extract specific sections to reduce prompt token footprint
        root_cause = extract_section(report, ["root cause"])
        remediation = extract_section(report, ["remediation", "gitops", "changes"])
        
        summary = f"""Incident {idx}:
- **Incident ID:** {inc.get('incident_id', 'N/A')}
- **Timestamp:** {timestamp}
- **Alarm Name:** {alarm_name}
- **Resource ID:** {resource}
- **Confidence Score:** {score}
- **AI Root Cause Summary:** {root_cause}
- **Recommended Remediation:** {remediation}"""
        summaries.append(summary)
        
    return "\n\n".join(summaries)
