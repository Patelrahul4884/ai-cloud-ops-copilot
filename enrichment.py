import logging
import boto3
from botocore.exceptions import ClientError
from typing import Dict, Any

# Configure structured logging
logger = logging.getLogger("incident_enrichment")
logger.setLevel(logging.INFO)

# Set up stream handler if not already configured
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "module": "%(name)s", "message": "%(message)s"}'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

def enrich_ec2(instance_id: str, region: str, session: boto3.Session) -> Dict[str, Any]:
    """
    Queries AWS EC2 DescribeInstances to collect real-time configuration details for an instance.
    
    Args:
        instance_id (str): The ID of the EC2 instance.
        region (str): The AWS region name.
        session (boto3.Session): An active boto3 session.
        
    Returns:
        Dict[str, Any]: Dictionary containing instance details or error records.
    """
    logger.info(f"Enriching EC2 instance context for {instance_id} in {region}")
    ec2_data = {}
    try:
        ec2_client = session.client("ec2", region_name=region)
        response = ec2_client.describe_instances(InstanceIds=[instance_id])
        
        reservations = response.get("Reservations", [])
        if not reservations:
            logger.warning(f"No reservations returned for InstanceId {instance_id}")
            return {"instance_id": instance_id, "status": "No reservations found"}
            
        instances = reservations[0].get("Instances", [])
        if not instances:
            logger.warning(f"No instances returned in reservation for InstanceId {instance_id}")
            return {"instance_id": instance_id, "status": "No instances found"}
            
        instance = instances[0]
        
        # Parse tags
        tags_list = instance.get("Tags", [])
        tags_dict = {tag["Key"]: tag["Value"] for tag in tags_list}
        instance_name = tags_dict.get("Name", "N/A")
        
        # Parse security groups
        sg_list = []
        for sg in instance.get("SecurityGroups", []):
            sg_list.append({
                "group_id": sg.get("GroupId"),
                "group_name": sg.get("GroupName")
            })
            
        # Parse IAM Instance Profile
        iam_profile = instance.get("IamInstanceProfile", {})
        iam_arn = iam_profile.get("Arn", "N/A")
        
        # Populate structured output
        ec2_data = {
            "instance_id": instance.get("InstanceId", instance_id),
            "instance_name": instance_name,
            "instance_type": instance.get("InstanceType", "N/A"),
            "availability_zone": instance.get("Placement", {}).get("AvailabilityZone", "N/A"),
            "private_ip": instance.get("PrivateIpAddress", "N/A"),
            "public_ip": instance.get("PublicIpAddress", "N/A"),
            "platform": instance.get("PlatformDetails", instance.get("Platform", "Linux/UNIX")),
            "current_state": instance.get("State", {}).get("Name", "N/A"),
            "launch_time": instance.get("LaunchTime").isoformat() if instance.get("LaunchTime") else "N/A",
            "vpc_id": instance.get("VpcId", "N/A"),
            "subnet_id": instance.get("SubnetId", "N/A"),
            "security_groups": sg_list,
            "iam_instance_profile": iam_arn,
            "tags": tags_dict
        }
        logger.info(f"Successfully enriched EC2 data for instance {instance_id}")
        
    except ClientError as e:
        logger.error(f"AWS ClientError during EC2 enrichment for {instance_id}: {e}", exc_info=True)
        ec2_data = {
            "instance_id": instance_id,
            "error": f"Failed to retrieve EC2 details: {e.response['Error']['Message']}"
        }
    except Exception as e:
        logger.error(f"Unexpected error during EC2 enrichment for {instance_id}: {e}", exc_info=True)
        ec2_data = {
            "instance_id": instance_id,
            "error": f"Unexpected enrichment error: {str(e)}"
        }
        
    return ec2_data

def enrich_cloudwatch(alarm_name: str, region: str, session: boto3.Session) -> Dict[str, Any]:
    """
    Queries AWS CloudWatch DescribeAlarms to collect current metric, threshold, state configuration.
    
    Args:
        alarm_name (str): The name of the CloudWatch Alarm.
        region (str): The AWS region name.
        session (boto3.Session): An active boto3 session.
        
    Returns:
        Dict[str, Any]: Dictionary containing CloudWatch alarm details or error records.
    """
    logger.info(f"Enriching CloudWatch Alarm context for {alarm_name} in {region}")
    cw_data = {}
    try:
        cw_client = session.client("cloudwatch", region_name=region)
        response = cw_client.describe_alarms(AlarmNames=[alarm_name])
        
        # Check metric alarms
        metric_alarms = response.get("MetricAlarms", [])
        if metric_alarms:
            alarm = metric_alarms[0]
            cw_data = {
                "alarm_name": alarm.get("AlarmName", alarm_name),
                "metric_namespace": alarm.get("Namespace", "N/A"),
                "metric_name": alarm.get("MetricName", "N/A"),
                "threshold": alarm.get("Threshold", "N/A"),
                "alarm_state": alarm.get("StateValue", "N/A"),
                "state_reason": alarm.get("StateReason", "N/A"),
                "timestamp": alarm.get("StateUpdatedTimestamp").isoformat() if alarm.get("StateUpdatedTimestamp") else "N/A",
                "alarm_description": alarm.get("AlarmDescription", "N/A"),
                "evaluation_periods": alarm.get("EvaluationPeriods", "N/A"),
                "comparison_operator": alarm.get("ComparisonOperator", "N/A")
            }
        else:
            # Check composite alarms
            composite_alarms = response.get("CompositeAlarms", [])
            if composite_alarms:
                alarm = composite_alarms[0]
                cw_data = {
                    "alarm_name": alarm.get("AlarmName", alarm_name),
                    "alarm_state": alarm.get("StateValue", "N/A"),
                    "state_reason": alarm.get("StateReason", "N/A"),
                    "timestamp": alarm.get("StateUpdatedTimestamp").isoformat() if alarm.get("StateUpdatedTimestamp") else "N/A",
                    "alarm_description": alarm.get("AlarmDescription", "N/A"),
                    "alarm_rule": alarm.get("AlarmRule", "N/A")
                }
            else:
                logger.warning(f"No alarm found with name {alarm_name}")
                cw_data = {"alarm_name": alarm_name, "status": "Alarm not found"}
                
        logger.info(f"Successfully enriched CloudWatch data for alarm {alarm_name}")
        
    except ClientError as e:
        logger.error(f"AWS ClientError during CloudWatch enrichment for {alarm_name}: {e}", exc_info=True)
        cw_data = {
            "alarm_name": alarm_name,
            "error": f"Failed to retrieve CloudWatch details: {e.response['Error']['Message']}"
        }
    except Exception as e:
        logger.error(f"Unexpected error during CloudWatch enrichment for {alarm_name}: {e}", exc_info=True)
        cw_data = {
            "alarm_name": alarm_name,
            "error": f"Unexpected enrichment error: {str(e)}"
        }
        
    return cw_data

def enrich_incident(incident: Dict[str, Any], session: boto3.Session) -> Dict[str, Any]:
    """
    Orchestrates the enrichment of an incident by invoking AWS APIs based on resource types.
    
    Args:
        incident (Dict[str, Any]): The parsed incident schema.
        session (boto3.Session): An active boto3 session.
        
    Returns:
        Dict[str, Any]: Enriched infrastructure payload.
    """
    region = incident.get("region", "us-east-1")
    enrichment_payload = {
        "ec2_context": {},
        "cloudwatch_context": {}
    }
    
    alarm_name = incident.get("alarm_name")
    if alarm_name and alarm_name != "Unknown":
        enrichment_payload["cloudwatch_context"] = enrich_cloudwatch(alarm_name, region, session)
        
    resource_id = incident.get("resource_id")
    is_ec2 = False
    if resource_id and str(resource_id).startswith("i-"):
        is_ec2 = True
    elif str(incident.get("service")).lower() in ["ec2", "aws/ec2"] and resource_id and resource_id != "Unknown":
        is_ec2 = True
        
    if is_ec2 and resource_id:
        enrichment_payload["ec2_context"] = enrich_ec2(resource_id, region, session)
        
    return enrichment_payload
