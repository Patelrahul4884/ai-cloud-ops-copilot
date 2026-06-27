import json
import re
from dataclasses import dataclass
from typing import List

@dataclass
class CandidateAction:
    """
    Represents an individual candidate remediation action suggested by the AI.
    """
    action_id: str
    description: str
    risk: str
    confidence: int
    estimated_operational_impact: str
    estimated_cost_impact: str
    rollback_strategy: str
    suggested_validation_steps: str

@dataclass
class RemediationPlan:
    """
    Represents the complete structured remediation plan generated from Bedrock report.
    """
    incident_id: str
    recommended_action_summary: str
    reason: str
    requires_human_approval: bool
    candidate_actions: List[CandidateAction]

def parse_remediation_plan(incident_id: str, report_text: str) -> RemediationPlan:
    """
    Parses the Bedrock markdown report to find and deserialize the structured JSON remediation plan.
    Falls back to a default manual-review plan if parsing fails or fields are missing.
    
    Args:
        incident_id (str): UUID for the current incident.
        report_text (str): Raw report output returned by Bedrock.
        
    Returns:
        RemediationPlan: Structured plan object.
    """
    # Safe default fallback plan
    default_plan = RemediationPlan(
        incident_id=incident_id,
        recommended_action_summary="Operators must review the incident manually.",
        reason="Could not parse AI structured remediation plan from Bedrock report.",
        requires_human_approval=True,
        candidate_actions=[
            CandidateAction(
                action_id="manual_operator_review",
                description="Manually inspect the affected instance parameters and logs.",
                risk="Low",
                confidence=70,
                estimated_operational_impact="Zero operational downtime. Safely review infrastructure.",
                estimated_cost_impact="N/A",
                rollback_strategy="N/A - Review action only",
                suggested_validation_steps="Verify configuration alignment in target Git repository."
            )
        ]
    )
    
    if not report_text:
        return default_plan

    try:
        # 1. Look for text block between defined delimiters first
        content_match = re.search(
            r"===\s*STRUCTURED REMEDIATION PLAN\s*===(.*?)===\s*END STRUCTURED REMEDIATION PLAN\s*===",
            report_text,
            re.DOTALL | re.IGNORECASE
        )
        
        target_text = content_match.group(1) if content_match else report_text
        
        # 2. Extract JSON code block
        json_match = re.search(r"```json\s*(\{.*?\})\s*```", target_text, re.DOTALL)
        if not json_match:
            # Fallback search for general braces
            json_match = re.search(r"(\{.*\})", target_text, re.DOTALL)
            
        if json_match:
            json_str = json_match.group(1).strip()
            data = json.loads(json_str)
            
            # Map candidate actions list safely
            candidate_list = []
            for action in data.get("candidate_actions", []):
                candidate_list.append(
                    CandidateAction(
                        action_id=str(action.get("action_id", "action_slug")),
                        description=str(action.get("description", "No description provided.")),
                        risk=str(action.get("risk", "Medium")),
                        confidence=int(action.get("confidence", 80)),
                        estimated_operational_impact=str(action.get("estimated_operational_impact", "N/A")),
                        estimated_cost_impact=str(action.get("estimated_cost_impact", "N/A")),
                        rollback_strategy=str(action.get("rollback_strategy", "N/A")),
                        suggested_validation_steps=str(action.get("suggested_validation_steps", "N/A"))
                    )
                )
                
            # If no actions were successfully parsed, fall back to default
            if not candidate_list:
                return default_plan
                
            return RemediationPlan(
                incident_id=incident_id,
                recommended_action_summary=str(data.get("recommended_action_summary", "Review configs.")),
                reason=str(data.get("reason", "N/A")),
                requires_human_approval=bool(data.get("requires_human_approval", True)),
                candidate_actions=candidate_list
            )
            
    except Exception as e:
        print(f"Warning: Exception encountered during structured plan parsing: {e}")
        
    return default_plan
