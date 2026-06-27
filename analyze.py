import os
import sys
import json
import boto3
from datetime import datetime, timezone
from botocore.exceptions import ClientError
from analyzer import load_runbook, analyze_incident
from enrichment import enrich_incident
from history import query_similar_incidents, summarize_historical_incidents

# Ensure reports directory exists
os.makedirs("reports", exist_ok=True)

# Parse command-line argument
if len(sys.argv) < 2:
    print("Usage: python analyze.py <path_to_incident_json>")
    sys.exit(1)

incident_file = sys.argv[1]

# Load incident details
try:
    with open(incident_file, "r", encoding="utf-8") as f:
        incident = json.load(f)
except FileNotFoundError:
    print(f"Error: File '{incident_file}' not found.")
    sys.exit(1)
except json.JSONDecodeError:
    print(f"Error: File '{incident_file}' is not valid JSON.")
    sys.exit(1)

# Set up local run environment AWS profile
profile = os.environ.get("AWS_PROFILE", "dev")

# Initialize AWS Session, enrich incident and retrieve history
infrastructure_context = {}
historical_context = ""
try:
    session = boto3.Session(profile_name=profile)
    infrastructure_context = enrich_incident(incident, session)
    print("Enriched local infrastructure context successfully.")
    
    # Query history
    past_incidents = query_similar_incidents(
        alarm_name=incident.get("alarm_name"),
        service=incident.get("service"),
        resource_id=incident.get("resource_id"),
        session=session,
        limit=5,
        region=incident.get("region", "us-east-1")
    )
    historical_context = summarize_historical_incidents(past_incidents)
    print("Retrieved similar historical incidents locally.")
except Exception as e:
    print(f"Warning: Local incident enrichment/history skipped: {e}")
    # Fallback to default session
    try:
        profile = None
        session = boto3.Session()
        infrastructure_context = enrich_incident(incident, session)
        past_incidents = query_similar_incidents(
            alarm_name=incident.get("alarm_name"),
            service=incident.get("service"),
            resource_id=incident.get("resource_id"),
            session=session,
            limit=5,
            region=incident.get("region", "us-east-1")
        )
        historical_context = summarize_historical_incidents(past_incidents)
        print("Enriched/queried history using default session.")
    except Exception:
        infrastructure_context = {}
        historical_context = "No previous similar incidents found in operational history."

# Load matching runbook (if any exists)
incident_type = incident.get("incident_type", "")
runbook_content = load_runbook(incident_type)

print(f"Analyzing incident from '{incident_file}' using Bedrock...")

try:
    # Run the Bedrock analysis using our unified module
    analysis_report = analyze_incident(
        incident=incident,
        runbook_content=runbook_content,
        infrastructure_context=infrastructure_context,
        historical_context=historical_context,
        profile_name=profile
    )
    
    # Save the report locally
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    incident_name = incident_type if incident_type else "unknown_incident"
    filename = f"reports/{timestamp}_{incident_name}.md"
    
    with open(filename, "w", encoding="utf-8") as f:
        f.write(analysis_report)
        
    print(f"\nAnalysis complete! Report saved to: {filename}\n")
    print(analysis_report)

except ClientError as e:
    print(f"\nAWS Bedrock Error: {e}")
    sys.exit(1)
except Exception as e:
    print(f"\nUnexpected error during analysis: {e}")
    sys.exit(1)
