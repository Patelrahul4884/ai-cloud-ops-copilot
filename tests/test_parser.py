import sys
import os

# Add root folder to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from parser import parse_cloudwatch_alarm_event

MOCK_EVENT = {
    "version": "0",
    "id": "event-12345",
    "detail-type": "CloudWatch Alarm State Change",
    "source": "aws.alarms",
    "region": "us-west-2",
    "detail": {
        "alarmName": "LowDiskSpaceAlarm",
        "state": {
            "value": "ALARM",
            "reason": "Threshold Crossed",
            "reasonData": '{"recentDatapoints": [90.5], "threshold": 80.0}'
        },
        "configuration": {
            "metrics": [
                {
                    "metricStat": {
                        "metric": {
                            "namespace": "AWS/EBS",
                            "name": "VolumeQueueLength",
                            "dimensions": {
                                "VolumeId": "vol-12345678"
                            }
                        }
                    }
                }
            ]
        }
    }
}

def test_parser_success():
    incident = parse_cloudwatch_alarm_event(MOCK_EVENT)
    
    assert incident["incident_type"] == "cloudwatch_alarm"
    assert incident["service"] == "AWS/EBS"
    assert incident["alarm_name"] == "LowDiskSpaceAlarm"
    assert incident["resource_id"] == "vol-12345678"
    assert incident["metric"] == "VolumeQueueLength"
    assert incident["region"] == "us-west-2"
    assert incident["current_state"] == "ALARM"
    assert incident["current_value"] == 90.5
    assert incident["threshold"] == 80.0
