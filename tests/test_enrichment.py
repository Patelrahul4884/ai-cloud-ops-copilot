import sys
import os
import datetime
from unittest.mock import MagicMock

# Add root folder to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from enrichment import enrich_ec2, enrich_cloudwatch, enrich_incident

def test_enrich_ec2_success():
    mock_session = MagicMock()
    mock_client = MagicMock()
    mock_session.client.return_value = mock_client
    
    mock_client.describe_instances.return_value = {
        "Reservations": [
            {
                "Instances": [
                    {
                        "InstanceId": "i-123",
                        "InstanceType": "t3.medium",
                        "Placement": {"AvailabilityZone": "us-east-1a"},
                        "PrivateIpAddress": "10.0.0.1",
                        "PlatformDetails": "Linux/UNIX",
                        "State": {"Name": "running"},
                        "LaunchTime": datetime.datetime(2026, 6, 25, 12, 0, 0),
                        "VpcId": "vpc-123",
                        "SubnetId": "subnet-123",
                        "Tags": [{"Key": "Name", "Value": "test-instance"}]
                    }
                ]
            }
        ]
    }
    
    res = enrich_ec2("i-123", "us-east-1", mock_session)
    assert res["instance_id"] == "i-123"
    assert res["instance_name"] == "test-instance"
    assert res["current_state"] == "running"
    assert res["vpc_id"] == "vpc-123"

def test_enrich_cloudwatch_success():
    mock_session = MagicMock()
    mock_client = MagicMock()
    mock_session.client.return_value = mock_client
    
    mock_client.describe_alarms.return_value = {
        "MetricAlarms": [
            {
                "AlarmName": "TestAlarm",
                "Namespace": "AWS/EC2",
                "MetricName": "CPUUtilization",
                "Threshold": 80.0,
                "StateValue": "ALARM",
                "StateUpdatedTimestamp": datetime.datetime(2026, 6, 27, 10, 0, 0)
            }
        ]
    }
    
    res = enrich_cloudwatch("TestAlarm", "us-east-1", mock_session)
    assert res["alarm_name"] == "TestAlarm"
    assert res["metric_namespace"] == "AWS/EC2"
    assert res["threshold"] == 80.0

def test_enrich_incident_orchestration():
    mock_session = MagicMock()
    mock_ec2_client = MagicMock()
    mock_cw_client = MagicMock()
    
    def get_client(service_name, region_name=None):
        if service_name == "ec2":
            return mock_ec2_client
        elif service_name == "cloudwatch":
            return mock_cw_client
        return MagicMock()
        
    mock_session.client.side_effect = get_client
    
    # Configure mock responses
    mock_ec2_client.describe_instances.return_value = {"Reservations": [{"Instances": [{"InstanceId": "i-123"}]}]}
    mock_cw_client.describe_alarms.return_value = {"MetricAlarms": [{"AlarmName": "Alarm1"}]}
    
    incident = {
        "incident_type": "cloudwatch_alarm",
        "alarm_name": "Alarm1",
        "resource_id": "i-123",
        "service": "AWS/EC2",
        "region": "us-east-1"
    }
    
    payload = enrich_incident(incident, mock_session)
    assert "ec2_context" in payload
    assert "cloudwatch_context" in payload
    assert payload["ec2_context"].get("instance_id") == "i-123"
    assert payload["cloudwatch_context"].get("alarm_name") == "Alarm1"
