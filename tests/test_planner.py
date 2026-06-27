import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from planner import parse_remediation_plan

def test_parse_remediation_plan_success():
    report_text = """
Some initial text.
=== STRUCTURED REMEDIATION PLAN ===
```json
{
  "recommended_action_summary": "Perform ASG Scaling",
  "reason": "High CPU load detected.",
  "requires_human_approval": true,
  "candidate_actions": [
    {
      "action_id": "scale_out",
      "description": "Increase scale",
      "risk": "Low",
      "confidence": 95,
      "estimated_operational_impact": "None",
      "estimated_cost_impact": "$10/mo",
      "rollback_strategy": "Scale down",
      "suggested_validation_steps": "Verify health status"
    }
  ]
}
```
=== END STRUCTURED REMEDIATION PLAN ===
"""
    plan = parse_remediation_plan("test-id", report_text)
    assert plan.incident_id == "test-id"
    assert plan.recommended_action_summary == "Perform ASG Scaling"
    assert plan.requires_human_approval is True
    assert len(plan.candidate_actions) == 1
    assert plan.candidate_actions[0].action_id == "scale_out"

def test_parse_remediation_plan_fallback():
    # Malformed JSON should trigger fallback
    report_text = "Some random report with no valid JSON block inside delimiters."
    plan = parse_remediation_plan("test-id", report_text)
    assert plan.incident_id == "test-id"
    assert "Operators must review" in plan.recommended_action_summary
    assert len(plan.candidate_actions) == 1
    assert plan.candidate_actions[0].action_id == "manual_operator_review"
