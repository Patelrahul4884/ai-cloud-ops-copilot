import sys
import os
from unittest.mock import MagicMock

# Add root folder to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from history import extract_section, query_similar_incidents, summarize_historical_incidents

MOCK_REPORT = """
# AI Operations Report
1. Executive Summary
This is executive summary.

2. Root Cause Analysis
This is root cause analysis line 1.
This is root cause analysis line 2.

3. Comparison With Previous Incidents
No similar alerts.

5. Recommended GitOps Configuration Changes
- Upgrade to larger instances.
"""

def test_extract_section():
    rc = extract_section(MOCK_REPORT, ["root cause"])
    assert "This is root cause analysis line 1." in rc
    assert "This is root cause analysis line 2." in rc
    assert "Executive Summary" not in rc
    
    rem = extract_section(MOCK_REPORT, ["gitops", "remediation"])
    assert "- Upgrade to larger instances." in rem

def test_summarize_historical_incidents():
    incidents = [
        {
            "timestamp": "2026-06-25T10:00:00Z",
            "alarm_name": "CPUAlarm",
            "resource_id": "i-123",
            "confidence_score": 90,
            "analysis_report": MOCK_REPORT
        }
    ]
    summary = summarize_historical_incidents(incidents)
    assert "i-123" in summary
    assert "CPUAlarm" in summary
    assert "This is root cause analysis line 1." in summary
    assert "Upgrade to larger instances." in summary

def test_query_similar_incidents():
    mock_session = MagicMock()
    mock_dynamodb = MagicMock()
    mock_table = MagicMock()
    mock_session.resource.return_value = mock_dynamodb
    mock_dynamodb.Table.return_value = mock_table
    
    mock_table.scan.return_value = {
        "Items": [
            {
                "incident_id": "historical-uuid",
                "alarm_name": "CPUAlarm",
                "service": "AWS/EC2",
                "timestamp": "2026-06-25T10:00:00Z"
            }
        ]
    }
    
    res = query_similar_incidents("CPUAlarm", "AWS/EC2", "i-123", mock_session)
    assert len(res) == 1
    assert res[0]["incident_id"] == "historical-uuid"
    
    # Assert correct parameters were sent to scan
    mock_table.scan.assert_called_once()
    args, kwargs = mock_table.scan.call_args
    assert "ExpressionAttributeValues" in kwargs
    values = kwargs["ExpressionAttributeValues"]
    assert values[":an"] == "CPUAlarm"
    assert values[":svc"] == "AWS/EC2"
    assert values[":rid"] == "i-123"
