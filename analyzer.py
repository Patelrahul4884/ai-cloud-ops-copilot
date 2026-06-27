import os
import json
import boto3
from botocore.exceptions import ClientError, ProfileNotFound
from typing import Dict, Any, Optional

def load_runbook(incident_type: str, runbooks_dir: str = "runbooks") -> str:
    """
    Loads a runbook markdown file based on the incident type.
    
    Args:
        incident_type (str): The classification type of the incident.
        runbooks_dir (str): Relative directory path for runbooks.
        
    Returns:
        str: The content of the runbook, or empty string if not found.
    """
    if not incident_type:
        return ""
        
    runbook_file = os.path.join(runbooks_dir, f"{incident_type}.md")
    if os.path.exists(runbook_file):
        try:
            with open(runbook_file, "r", encoding="utf-8") as f:
                content = f.read()
                print(f"Loaded runbook: {runbook_file}")
                return content
        except Exception as e:
            print(f"Warning: Failed to read runbook file {runbook_file}: {e}")
            
    print(f"No matching runbook found for '{incident_type}'. Analyzing without a runbook.")
    return ""

def analyze_incident(
    incident: Dict[str, Any],
    runbook_content: str = "",
    infrastructure_context: Optional[Dict[str, Any]] = None,
    historical_context: str = "",
    profile_name: Optional[str] = None,
    region_name: str = "us-east-1"
) -> str:
    """
    Invokes Amazon Bedrock (Nova Lite) to analyze the current incident, comparing it with
    historical incident contexts and runbooks under GitOps operational constraints.
    
    Args:
        incident (Dict[str, Any]): The parsed EventBridge incident.
        runbook_content (str): Content of the runbook if found.
        infrastructure_context (Dict[str, Any]): Enriched context retrieved from AWS APIs.
        historical_context (str): Summarized past incidents query.
        profile_name (str): The local AWS profile name to use.
        region_name (str): The region to create the Bedrock client in.
        
    Returns:
        str: Bedrock's generated incident report.
    """
    # Initialize AWS Session
    profile = profile_name or os.environ.get("AWS_PROFILE")
    session = None
    if profile:
        try:
            session = boto3.Session(profile_name=profile)
            print(f"Using AWS Profile: {profile}")
        except ProfileNotFound:
            print(f"Profile '{profile}' not found in AWS config. Falling back to default session.")
            
    if not session:
        session = boto3.Session()
        
    client = session.client("bedrock-runtime", region_name=region_name)
    
    # Construct the four-section professional operations prompt with historical comparison rules
    prompt = f"""
You are a Senior Cloud Operations Engineer.
This organization follows GitOps and configuration-driven infrastructure.

Strict Operational Guidelines:
- Never recommend manual infrastructure changes.
- Always assume GitOps and CI/CD workflows.
- Never generate Terraform code.
- Recommend configuration or pipeline changes instead (e.g. updating config values, Helm values, variables, environment files, scaling configurations, or deployment manifests).

Analytical Guidelines for History Comparison:
- Compare the current incident with previous ones provided under 'Historical Similar Incidents'.
- Identify recurring operational patterns.
- Explain whether this incident appears new or repetitive.
- Recommend whether previous remediation should be reused, modified, or avoided.
- Mention when historical confidence is low (e.g. if previous cases have low confidence scores, are irrelevant, or if no history is available).

Provide an incident report containing exactly the following sections:
1. Executive Summary
2. Root Cause Analysis
3. Comparison With Previous Incidents
4. Infrastructure Context Summary
5. Business Impact
6. Recommended GitOps Configuration Changes
7. Validation Steps
8. Confidence Score (0-100)
9. Historical Confidence Assessment

At the very end of your response, output a structured JSON remediation plan enclosed between '=== STRUCTURED REMEDIATION PLAN ===' and '=== END STRUCTURED REMEDIATION PLAN ===' in this exact JSON schema:
```json
{{
  "recommended_action_summary": "Top recommended action summary",
  "reason": "Detailed justification why this action is chosen",
  "requires_human_approval": true,
  "candidate_actions": [
    {{
      "action_id": "unique-slug-id (e.g. increase_asg_capacity)",
      "description": "Remediation step description",
      "risk": "Low/Medium/High",
      "confidence": 95,
      "estimated_operational_impact": "Operational side effects",
      "estimated_cost_impact": "$12/month",
      "rollback_strategy": "Revert instructions",
      "suggested_validation_steps": "Verification instructions"
    }}
  ]
}}
```
Ensure you provide at least 2 distinct candidate remediation actions in the JSON plan.

Here are the details for analysis:

### Current Incident
{json.dumps(incident, indent=2)}

### Infrastructure Context
{json.dumps(infrastructure_context, indent=2) if infrastructure_context else "No additional infrastructure context gathered."}

### Historical Similar Incidents
{historical_context if historical_context else "No previous similar incidents found in operational history."}

### Operational Runbook
{runbook_content if runbook_content else "No runbook provided."}
"""

    print(f"Invoking Bedrock model (us.amazon.nova-2-lite-v1:0) in {region_name}...")
    
    try:
        response = client.converse(
            modelId="us.amazon.nova-2-lite-v1:0",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "text": prompt
                        }
                    ]
                }
            ]
        )
        
        result = response["output"]["message"]["content"][0]["text"]
        return result
        
    except ClientError as e:
        print(f"AWS Bedrock ClientError during analysis: {e}")
        raise e
