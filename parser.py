import json

def parse_cloudwatch_alarm_event(event):
    """
    Parses a CloudWatch Alarm EventBridge event and converts it into a standardized incident schema.
    
    Expected incident schema keys:
    - incident_type: str ("cloudwatch_alarm")
    - service: str (e.g. "AWS/EC2", "AWS/ApplicationELB", etc.)
    - alarm_name: str
    - resource_id: str (e.g. InstanceId or other identifier)
    - metric: str
    - current_value: float or int (extracted from reasonData recentDatapoints)
    - threshold: float or int (extracted from reasonData)
    - region: str
    - current_state: str (e.g. "ALARM")
    - reason: str (reason for the alarm state)
    """
    detail = event.get("detail", {})
    
    # Extract metric details
    configuration = detail.get("configuration", {})
    metrics = configuration.get("metrics", [])
    
    service = "Unknown"
    metric_name = "Unknown"
    resource_id = "Unknown"
    
    if metrics:
        metric_stat = metrics[0].get("metricStat", {})
        metric_info = metric_stat.get("metric", {})
        metric_name = metric_info.get("name", "Unknown")
        service = metric_info.get("namespace", "Unknown")
        
        dimensions = metric_info.get("dimensions", {})
        # Commonly, instance ID is under "InstanceId" for EC2 alarms.
        # For other AWS services, we check for common identifiers or fall back to the first dimension.
        if "InstanceId" in dimensions:
            resource_id = dimensions["InstanceId"]
        elif dimensions:
            # Fallback to the first dimension value if InstanceId is not found
            resource_id = next(iter(dimensions.values()))
            
    # Base incident object matching the schema in incident.json
    incident = {
        "incident_type": "cloudwatch_alarm",
        "service": service,
        "alarm_name": detail.get("alarmName", "Unknown"),
        "resource_id": resource_id,
        "metric": metric_name,
        "region": event.get("region", "us-east-1"),
        "current_state": detail.get("state", {}).get("value", "Unknown"),
        "reason": detail.get("state", {}).get("reason", "")
    }
    
    # Extract actual value and threshold from the nested reasonData JSON
    reason_data_str = detail.get("state", {}).get("reasonData")
    if reason_data_str:
        try:
            reason_data = json.loads(reason_data_str)
            recent_datapoints = reason_data.get("recentDatapoints", [])
            if recent_datapoints:
                incident["current_value"] = recent_datapoints[0]
            if "threshold" in reason_data:
                incident["threshold"] = reason_data["threshold"]
        except Exception as e:
            # Log parsing error but do not raise, so we still have partial data
            print(f"Warning: Failed to parse reasonData JSON: {e}")
            
    return incident
