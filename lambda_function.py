import json
import uuid
import time
import re
from datetime import datetime, timezone
import boto3
from parser import parse_cloudwatch_alarm_event
from enrichment import enrich_incident
from history import query_similar_incidents, summarize_historical_incidents
from analyzer import load_runbook, analyze_incident
from storage import save_incident
from planner import parse_remediation_plan
from dataclasses import asdict

def extract_confidence_score(report_text: str) -> int:
    """
    Parses the Bedrock report text using regex to extract a numerical confidence score (0-100).
    Defaults to 80 if not found.
    
    Args:
        report_text (str): Markdown text from Bedrock.
        
    Returns:
        int: Extracted confidence score.
    """
    try:
        # Match 'Confidence Score: X', 'Confidence Score (0-100): X' etc.
        match = re.search(r"Confidence Score\s*(?:\([^)]*\))?\s*:\s*(\d+)", report_text, re.IGNORECASE)
        if match:
            return int(match.group(1))
        # Fallback to general 'Confidence: X'
        match = re.search(r"Confidence\s*:\s*(\d+)", report_text, re.IGNORECASE)
        if match:
            return int(match.group(1))
    except Exception:
        pass
    return 80  # Default fallback score

def lambda_handler(event, context):
    """
    AWS Lambda entry point triggered by EventBridge.
    Parses, enriches, retrieves history, analyzes, structures remediation plans,
    and persists detailed workflows in Amazon DynamoDB.
    
    Args:
        event (dict): EventBridge event payload.
        context (object): Lambda context object.
        
    Returns:
        dict: Response containing incident_id, status, and planning results.
    """
    # Start execution timing
    start_time = time.time()
    
    # 1. Generate unique incident ID and timestamp
    incident_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()
    
    print(f"Starting Lambda execution for incident_id: {incident_id}")
    
    # 2. Parse EventBridge event to standardized incident schema
    try:
        incident = parse_cloudwatch_alarm_event(event)
        print("Standardized Incident Schema:")
        print(json.dumps(incident, indent=2))
    except Exception as e:
        print(f"Error parsing EventBridge event: {e}")
        raise e

    # Initialize session for AWS operations
    session = boto3.Session()

    # 3. Enrich incident with live AWS environment configurations
    try:
        infrastructure_context = enrich_incident(incident, session)
        print("Enriched Infrastructure Context:")
        print(json.dumps(infrastructure_context, indent=2))
    except Exception as e:
        print(f"Warning: Incident enrichment failed: {e}")
        infrastructure_context = {}

    # 4. Retrieve historical similar incidents (before current incident is saved to DynamoDB)
    try:
        past_incidents = query_similar_incidents(
            alarm_name=incident.get("alarm_name"),
            service=incident.get("service"),
            resource_id=incident.get("resource_id"),
            session=session,
            limit=5,
            region=incident.get("region", "us-east-1")
        )
        # Exclude the current incident ID just in case
        past_incidents = [x for x in past_incidents if x.get("incident_id") != incident_id]
        
        historical_context = summarize_historical_incidents(past_incidents)
        print("Retrieved similar historical incidents:")
        print(historical_context)
    except Exception as e:
        print(f"Warning: Incident history retrieval failed: {e}")
        historical_context = "No previous similar incidents found in operational history."

    # 5. Load operational runbook
    incident_type = incident.get("incident_type", "cloudwatch_alarm")
    runbook_content = load_runbook(incident_type)

    # 6. Invoke Bedrock for operations analysis
    model_name = "us.amazon.nova-2-lite-v1:0"
    try:
        analysis_report = analyze_incident(
            incident=incident,
            runbook_content=runbook_content,
            infrastructure_context=infrastructure_context,
            historical_context=historical_context
        )
    except Exception as e:
        print(f"Error executing AI Analysis via Bedrock: {e}")
        raise e

    # 7. Log AI analysis report directly to CloudWatch Logs
    print("\n" + "="*80)
    print(f"AI INCIDENT ANALYSIS REPORT (Incident ID: {incident_id})")
    print("="*80)
    print(analysis_report)
    print("="*80 + "\n")

    # 8. AI Remediation Planner
    try:
        remediation_plan = parse_remediation_plan(incident_id, analysis_report)
        planner_output = asdict(remediation_plan)
        print("Generated AI Remediation Plan:")
        print(json.dumps(planner_output, indent=2))
    except Exception as e:
        print(f"Warning: Failed to generate remediation plan: {e}")
        # Build safe fallback as dict
        planner_output = {
            "incident_id": incident_id,
            "recommended_action_summary": "Review incident config manually",
            "reason": f"Planner execution threw exception: {str(e)}",
            "requires_human_approval": True,
            "candidate_actions": []
        }

    # Extract score from Bedrock report
    confidence_score = extract_confidence_score(analysis_report)
    
    # Calculate execution duration
    execution_duration_ms = int((time.time() - start_time) * 1000)

    # 9. Persist enriched incident to Amazon DynamoDB
    db_record = {
        "incident_id": incident_id,
        "timestamp": timestamp,
        "alarm_name": incident.get("alarm_name", "Unknown"),
        "incident_type": incident_type,
        "service": incident.get("service", "Unknown"),
        "resource_id": incident.get("resource_id", "Unknown"),
        "region": incident.get("region", "us-east-1"),
        "infrastructure_context": infrastructure_context,
        "analysis_report": analysis_report,
        "confidence_score": confidence_score,
        "runbook_used": incident_type,
        "model_name": model_name,
        "execution_duration_ms": execution_duration_ms,
        "alarm_state": incident.get("current_state", "Unknown"),
        "raw_event": event,
        
        # Extended fields for Sprint 6
        "planner_output": planner_output,
        "approval_status": "Pending",
        "approved_by": "N/A",
        "approval_timestamp": "N/A",
        "selected_action": "N/A",
        "execution_notes": "N/A"
    }

    try:
        print(f"Attempting to persist incident {incident_id} to DynamoDB...")
        save_success = save_incident(db_record, session, region=incident.get("region", "us-east-1"))
        if save_success:
            print(f"Successfully persisted incident record to DynamoDB: {incident_id}")
        else:
            print(f"Warning: Failed to save incident record {incident_id} to DynamoDB (returned False)")
    except Exception as e:
        print(f"Warning: Exception encountered during DynamoDB save for {incident_id}: {e}")

    # 10. Return success response
    return {
        "statusCode": 200,
        "body": {
            "message": "Incident analyzed, enriched, and processed successfully.",
            "incident_id": incident_id,
            "incident": incident,
            "infrastructure_context": infrastructure_context,
            "analysis_report": analysis_report,
            "planner_output": planner_output,
            "approval_status": "Pending"
        }
    }
