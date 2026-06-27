import sys
import os
from unittest.mock import MagicMock

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from approval import initialize_approval, update_approval_status

def test_initialize_approval_success():
    mock_session = MagicMock()
    mock_dynamodb = MagicMock()
    mock_table = MagicMock()
    mock_session.resource.return_value = mock_dynamodb
    mock_dynamodb.Table.return_value = mock_table
    
    mock_table.update_item.return_value = {"ResponseMetadata": {"HTTPStatusCode": 200}}
    
    planner_output = {"recommended_action_summary": "Action"}
    success = initialize_approval("test-id", planner_output, mock_session)
    
    assert success is True
    mock_table.update_item.assert_called_once()
    args, kwargs = mock_table.update_item.call_args
    assert kwargs["Key"] == {"incident_id": "test-id"}
    assert "recommended_action_summary" in kwargs["ExpressionAttributeValues"][":po"]

def test_update_approval_status_success():
    mock_session = MagicMock()
    mock_dynamodb = MagicMock()
    mock_table = MagicMock()
    mock_session.resource.return_value = mock_dynamodb
    mock_dynamodb.Table.return_value = mock_table
    
    mock_table.update_item.return_value = {"ResponseMetadata": {"HTTPStatusCode": 200}}
    
    success = update_approval_status(
        incident_id="test-id",
        status="Approved",
        approved_by="OperatorA",
        execution_notes="Approved scaling",
        selected_action_id="scale_out",
        session=mock_session
    )
    
    assert success is True
    mock_table.update_item.assert_called_once()
    args, kwargs = mock_table.update_item.call_args
    values = kwargs["ExpressionAttributeValues"]
    assert values[":status"] == "Approved"
    assert values[":ab"] == "OperatorA"
    assert values[":sa"] == "scale_out"
    assert values[":en"] == "Approved scaling"

def test_update_approval_status_invalid():
    mock_session = MagicMock()
    success = update_approval_status(
        incident_id="test-id",
        status="InvalidStatus",
        approved_by="OperatorA",
        execution_notes="Approved scaling",
        selected_action_id="scale_out",
        session=mock_session
    )
    assert success is False
