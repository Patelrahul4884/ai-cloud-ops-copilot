import sys
import os
from unittest.mock import patch, MagicMock

# Add root folder to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from analyzer import analyze_incident

@patch("boto3.Session")
def test_prompt_assembly(mock_session_class):
    # Setup mocks
    mock_session = MagicMock()
    mock_client = MagicMock()
    mock_session_class.return_value = mock_session
    mock_session.client.return_value = mock_client
    
    mock_client.converse.return_value = {
        "output": {
            "message": {
                "content": [
                    {"text": "1. Executive Summary\n2. Root Cause Analysis\n..."}
                ]
            }
        }
    }
    
    incident = {"alarm_name": "CPUAlarm", "service": "AWS/EC2"}
    infra_ctx = {"ec2_context": {"instance_id": "i-123"}}
    history_ctx = "Incident 1: historical-record"
    runbook = "Operational instructions here"
    
    analyze_incident(
        incident=incident,
        runbook_content=runbook,
        infrastructure_context=infra_ctx,
        historical_context=history_ctx,
        profile_name="prod",
        region_name="us-east-1"
    )
    
    # Assert converse was called and check the prompt contents
    mock_client.converse.assert_called_once()
    args, kwargs = mock_client.converse.call_args
    messages = kwargs["messages"]
    prompt_text = messages[0]["content"][0]["text"]
    
    # Assert all four headers exist in prompt
    assert "### Current Incident" in prompt_text
    assert "### Infrastructure Context" in prompt_text
    assert "### Historical Similar Incidents" in prompt_text
    assert "### Operational Runbook" in prompt_text
    
    # Assert GitOps rules are in system guidelines
    assert "Never recommend manual infrastructure changes" in prompt_text
    assert "Never generate Terraform code" in prompt_text
