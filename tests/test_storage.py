import sys
import os
import decimal
from unittest.mock import MagicMock

# Add root folder to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from storage import float_to_decimal, decimal_to_float, save_incident, get_incident, list_recent_incidents, find_incidents_by_alarm

def test_converters():
    # Test float_to_decimal
    data = {"float_val": 95.5, "list_val": [1.2, 3.4], "dict_val": {"nested": 5.6}}
    converted = float_to_decimal(data)
    assert isinstance(converted["float_val"], decimal.Decimal)
    assert converted["float_val"] == decimal.Decimal("95.5")
    assert isinstance(converted["list_val"][0], decimal.Decimal)
    assert isinstance(converted["dict_val"]["nested"], decimal.Decimal)
    
    # Test decimal_to_float
    back = decimal_to_float(converted)
    assert isinstance(back["float_val"], float)
    assert back["float_val"] == 95.5
    assert isinstance(back["list_val"][0], float)
    assert isinstance(back["dict_val"]["nested"], float)

def test_save_incident():
    mock_session = MagicMock()
    mock_dynamodb = MagicMock()
    mock_table = MagicMock()
    mock_session.resource.return_value = mock_dynamodb
    mock_dynamodb.Table.return_value = mock_table
    
    mock_table.put_item.return_value = {"ResponseMetadata": {"HTTPStatusCode": 200}}
    
    data = {"incident_id": "uuid-123", "value": 90.5}
    success = save_incident(data, mock_session)
    assert success is True
    mock_table.put_item.assert_called_once()
    
    # Assert put_item item has converted types
    args, kwargs = mock_table.put_item.call_args
    item = kwargs["Item"]
    assert isinstance(item["value"], decimal.Decimal)

def test_get_incident():
    mock_session = MagicMock()
    mock_dynamodb = MagicMock()
    mock_table = MagicMock()
    mock_session.resource.return_value = mock_dynamodb
    mock_dynamodb.Table.return_value = mock_table
    
    mock_table.get_item.return_value = {
        "Item": {
            "incident_id": "uuid-123",
            "value": decimal.Decimal("85.5")
        }
    }
    
    res = get_incident("uuid-123", mock_session)
    assert res is not None
    assert res["incident_id"] == "uuid-123"
    assert isinstance(res["value"], float)
    assert res["value"] == 85.5

def test_list_recent_incidents():
    mock_session = MagicMock()
    mock_dynamodb = MagicMock()
    mock_table = MagicMock()
    mock_session.resource.return_value = mock_dynamodb
    mock_dynamodb.Table.return_value = mock_table
    
    mock_table.scan.return_value = {
        "Items": [
            {"incident_id": "uuid-1", "timestamp": "2026-06-25T10:00:00Z"},
            {"incident_id": "uuid-2", "timestamp": "2026-06-26T10:00:00Z"}
        ]
    }
    
    res = list_recent_incidents(10, mock_session)
    assert len(res) == 2
    # Ensure they are sorted: uuid-2 (newer timestamp) should be first
    assert res[0]["incident_id"] == "uuid-2"
    assert res[1]["incident_id"] == "uuid-1"

def test_find_incidents_by_alarm():
    mock_session = MagicMock()
    mock_dynamodb = MagicMock()
    mock_table = MagicMock()
    mock_session.resource.return_value = mock_dynamodb
    mock_dynamodb.Table.return_value = mock_table
    
    mock_table.scan.return_value = {
        "Items": [
            {"incident_id": "uuid-1", "alarm_name": "TestAlarm"}
        ]
    }
    
    res = find_incidents_by_alarm("TestAlarm", mock_session)
    assert len(res) == 1
    assert res[0]["incident_id"] == "uuid-1"
    mock_table.scan.assert_called_once()
    args, kwargs = mock_table.scan.call_args
    assert "FilterExpression" in kwargs
    assert kwargs["ExpressionAttributeValues"] == {":an": "TestAlarm"}
