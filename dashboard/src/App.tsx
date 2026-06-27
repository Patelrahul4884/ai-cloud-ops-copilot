import { useState, useEffect } from 'react'
import { 
  ShieldAlert, 
  CheckCircle, 
  Clock, 
  Database, 
  TrendingUp, 
  Cpu, 
  AlertTriangle, 
  FileText, 
  RefreshCw 
} from 'lucide-react'
import './App.css'

// Types based on incident schemas
interface CandidateAction {
  action_id: string
  description: string
  risk: string
  confidence: number
  estimated_operational_impact: string
  estimated_cost_impact: string
  rollback_strategy: string
  suggested_validation_steps: string
}

interface PlannerOutput {
  incident_id: string
  recommended_action_summary: string
  reason: string
  requires_human_approval: boolean
  candidate_actions: CandidateAction[]
}

interface Incident {
  incident_id: string
  timestamp: string
  alarm_name: string
  incident_type: string
  service: string
  resource_id: string
  region: string
  infrastructure_context: any
  analysis_report: string
  confidence_score: number
  runbook_used: string
  model_name: string
  execution_duration_ms: number
  alarm_state: string
  planner_output: PlannerOutput
  approval_status: string
  approved_by: string
  approval_timestamp: string
  selected_action: string
  execution_notes: string
}

// 6 High-fidelity mock items to load when running in Simulator/Offline Mode
const MOCK_INCIDENTS: Incident[] = [
  {
    incident_id: "02aad579-2efb-4e2f-bc37-e3f9c290c1b6",
    timestamp: new Date(Date.now() - 3600000 * 2).toISOString(), // 2 hours ago
    alarm_name: "HighCPUAlarm-prod-web",
    incident_type: "cloudwatch_alarm",
    service: "AWS/EC2",
    resource_id: "i-0987654321fedcba0",
    region: "us-east-1",
    confidence_score: 95,
    runbook_used: "cloudwatch_alarm",
    model_name: "us.amazon.nova-lite-v1:0",
    execution_duration_ms: 2450,
    alarm_state: "ALARM",
    approval_status: "Pending",
    approved_by: "N/A",
    approval_timestamp: "N/A",
    selected_action: "N/A",
    execution_notes: "N/A",
    infrastructure_context: {
      ec2_context: {
        instance_id: "i-0987654321fedcba0",
        instance_name: "prod-web-server-01",
        instance_type: "t3.medium",
        availability_zone: "us-east-1a",
        private_ip: "10.0.1.55",
        public_ip: "54.210.12.94",
        platform: "Linux/UNIX (Ubuntu 22.04 LTS)",
        current_state: "running",
        launch_time: "2026-06-20T12:00:00Z",
        vpc_id: "vpc-0abcde123456789ff",
        subnet_id: "subnet-0fedcba9876543210",
        security_groups: ["sg-prod-web", "sg-prod-internal"],
        iam_instance_profile: "arn:aws:iam::123456789012:instance-profile/WebRole",
        tags: {
          "Environment": "prod",
          "Team": "devops",
          "Application": "web-frontend"
        }
      },
      cloudwatch_context: {
        alarm_name: "HighCPUAlarm-prod-web",
        metric_namespace: "AWS/EC2",
        metric_name: "CPUUtilization",
        threshold: 80.0,
        alarm_state: "ALARM",
        alarm_description: "Triggers when CPU exceeds 80% for 5 mins.",
        evaluation_periods: 1,
        comparison_operator: "GreaterThanOrEqualToThreshold"
      }
    },
    analysis_report: `# AI Operations Report
1. Executive Summary
Critical alert triggered due to CPU utilization exceeding the configured 80.0% threshold on Instance i-0987654321fedcba0 (prod-web-server-01).

2. Root Cause Analysis
The metric CPUUtilization reached 92.5%. Analysis of infrastructure configuration tags indicates this server handles application-tier processing. An active deployment was initiated 2 hours ago, which likely caused an application thread leak or thread exhaustion.

3. Comparison With Previous Incidents
This is repetitive. A similar CPU alarm triggered on i-0987654321fedcba0 2 days ago (2026-06-25). Both incidents share the same threshold (80.0%) and service (AWS/EC2). Previous root cause was identified as connection pooling exhaustion.

4. Infrastructure Context Summary
- **Resource ID:** i-0987654321fedcba0
- **Type:** t3.medium
- **Region:** us-east-1
- **Network:** Private IP: 10.0.1.55, VPC: vpc-0abcde123456789ff

5. Recommended GitOps Configuration Changes
To handle the load fluctuation and avoid direct console changes, update the desired capacity parameters in your Terraform environment workspace files.

6. Validation Steps
- Verify target instances health status in Target Group tg-prod-web.
- Check CloudWatch custom metrics for connection counts.

7. Confidence Score (0-100): 95
8. Historical Confidence Assessment: High.`,
    planner_output: {
      incident_id: "02aad579-2efb-4e2f-bc37-e3f9c290c1b6",
      recommended_action_summary: "Scale out Auto Scaling Group capacity",
      reason: "Sustained high CPU utilization requires scaling out instances to distribute processing load.",
      requires_human_approval: true,
      candidate_actions: [
        {
          action_id: "scale_out_asg",
          description: "Increase Auto Scaling Group desired capacity from 2 to 4 in environment configuration variables.",
          risk: "Low",
          confidence: 95,
          estimated_operational_impact: "Distributes transaction load across new instances; zero downtime.",
          estimated_cost_impact: "$12/month",
          rollback_strategy: "Reduce Auto Scaling Group desired capacity back to 2.",
          suggested_validation_steps: "Verify new instances launch in us-east-1a/b and pass ALB target health checks."
        },
        {
          action_id: "vertical_upgrade",
          description: "Modify instance type setting from t3.medium to t3.large in production variables.",
          risk: "Medium",
          confidence: 85,
          estimated_operational_impact: "Requires rolling instance reboot which may cause minor connection drops.",
          estimated_cost_impact: "$24/month",
          rollback_strategy: "Revert instance type variable back to t3.medium.",
          suggested_validation_steps: "Monitor target group health and connection recovery status."
        }
      ]
    }
  },
  {
    incident_id: "9f8e7d6c-5b4a-3a2a-1a0a-9f8e7d6c5b4a",
    timestamp: new Date(Date.now() - 3600000 * 6).toISOString(), // 6 hours ago
    alarm_name: "DiskSpaceAlarm-database",
    incident_type: "cloudwatch_alarm",
    service: "AWS/RDS",
    resource_id: "db-prod-replica-01",
    region: "us-west-2",
    confidence_score: 90,
    runbook_used: "cloudwatch_alarm",
    model_name: "us.amazon.nova-lite-v1:0",
    execution_duration_ms: 2210,
    alarm_state: "ALARM",
    approval_status: "Approved",
    approved_by: "Lead DBA (Database Team)",
    approval_timestamp: new Date(Date.now() - 3600000 * 5).toISOString(),
    selected_action: "expand_volume",
    execution_notes: "Approved storage expansion. CloudWatch will monitor resize completion.",
    infrastructure_context: {
      cloudwatch_context: {
        alarm_name: "DiskSpaceAlarm-database",
        metric_namespace: "AWS/RDS",
        metric_name: "FreeStorageSpace",
        threshold: 20.0,
        alarm_state: "ALARM"
      }
    },
    analysis_report: `# AI Operations Report
1. Executive Summary
Free storage space is below the 20GB warning threshold on rds-replica.

2. Root Cause Analysis
Database replication logs and binary logs have experienced size accumulation due to a batch report process.

3. Recommended GitOps Configuration Changes
Modify the RDS module storage configuration.`,
    planner_output: {
      incident_id: "9f8e7d6c-5b4a-3a2a-1a0a-9f8e7d6c5b4a",
      recommended_action_summary: "Increase allocated storage",
      reason: "Storage size must be increased to accommodate binary replication logs.",
      requires_human_approval: true,
      candidate_actions: [
        {
          action_id: "expand_volume",
          description: "Modify RDS storage capacity from 100GB to 150GB in terraform.tfvars database definitions.",
          risk: "Low",
          confidence: 98,
          estimated_operational_impact: "Dynamic online storage expansion without downtime.",
          estimated_cost_impact: "$5/month",
          rollback_strategy: "Storage size increases cannot be reversed. Requires snapshot restore if downgraded.",
          suggested_validation_steps: "Verify FreeStorageSpace metric returns above warning threshold."
        }
      ]
    }
  },
  {
    incident_id: "7a8b9c0d-1e2f-3a4b-5c6d-7e8f9a0b1c2d",
    timestamp: new Date(Date.now() - 3600000 * 24).toISOString(), // 24 hours ago
    alarm_name: "TerraformDeploymentFailure",
    incident_type: "terraform_failure",
    service: "CI/CD Pipeline",
    resource_id: "workflow-run-99812",
    region: "us-east-1",
    confidence_score: 92,
    runbook_used: "terraform_failure",
    model_name: "us.amazon.nova-lite-v1:0",
    execution_duration_ms: 3100,
    alarm_state: "ALARM",
    approval_status: "Executed",
    approved_by: "DevOps Engineer",
    approval_timestamp: new Date(Date.now() - 3600000 * 23.5).toISOString(),
    selected_action: "fix_dependency_locking",
    execution_notes: "Applied lock release. Pipeline successfully executed on retry.",
    infrastructure_context: {
      pipeline_context: {
        run_id: "99812",
        repository: "ops-infrastructure",
        branch: "main",
        status: "failed"
      }
    },
    analysis_report: `# AI Operations Report
1. Executive Summary
Terraform deployment pipeline failed due to lock state constraints.

2. Root Cause Analysis
Another runner did not clean up its execution lock on DynamoDB state lock table.`,
    planner_output: {
      incident_id: "7a8b9c0d-1e2f-3a4b-5c6d-7e8f9a0b1c2d",
      recommended_action_summary: "Force unlock state",
      reason: "Locked state block requires administrative lock release to resume CI deployment.",
      requires_human_approval: true,
      candidate_actions: [
        {
          action_id: "fix_dependency_locking",
          description: "Execute terraform force-unlock using lock ID printed in pipeline console output.",
          risk: "Medium",
          confidence: 90,
          estimated_operational_impact: "Releases state locks to allow deployment runs to execute.",
          estimated_cost_impact: "N/A",
          rollback_strategy: "Re-lock state if needed.",
          suggested_validation_steps: "Rerun deployment pipeline workflow."
        }
      ]
    }
  }
];

export default function App() {
  const [incidents, setIncidents] = useState<Incident[]>(MOCK_INCIDENTS);
  const [selectedIncident, setSelectedIncident] = useState<Incident | null>(MOCK_INCIDENTS[0]);
  const [activeTab, setActiveTab] = useState<string>("analysis");
  const [isSimulator, setIsSimulator] = useState<boolean>(true);
  const [selectedActionId, setSelectedActionId] = useState<string>("");
  const [operatorName, setOperatorName] = useState<string>("");
  const [executionNotes, setExecutionNotes] = useState<string>("");
  const [isLoading, setIsLoading] = useState<boolean>(false);

  // Fetch incidents list from local API
  const fetchIncidents = async () => {
    setIsLoading(true);
    try {
      const response = await fetch('/api/incidents');
      if (response.ok) {
        const data = await response.json();
        if (data && data.length > 0) {
          setIncidents(data);
          setSelectedIncident(data[0]);
          setIsSimulator(false);
          setIsLoading(false);
          return;
        }
      }
    } catch (e) {
      console.log("No backend API detected. Running dashboard in Simulator mode.");
    }
    // Fall back to Mock
    setIncidents(MOCK_INCIDENTS);
    setSelectedIncident(MOCK_INCIDENTS[0]);
    setIsSimulator(true);
    setIsLoading(false);
  };

  useEffect(() => {
    fetchIncidents();
  }, []);

  // Set default action selection when incident changes
  useEffect(() => {
    if (selectedIncident && selectedIncident.planner_output?.candidate_actions?.length > 0) {
      setSelectedActionId(selectedIncident.planner_output.candidate_actions[0].action_id);
    } else {
      setSelectedActionId("");
    }
    setOperatorName("");
    setExecutionNotes("");
  }, [selectedIncident]);

  // Handle human approval status updates
  const handleApprovalUpdate = async (status: 'Approved' | 'Rejected' | 'Executed') => {
    if (!selectedIncident) return;
    
    if (!operatorName) {
      alert("Please provide the Operator Name before updating status.");
      return;
    }

    setIsLoading(true);
    
    if (isSimulator) {
      // Simulate DynamoDB update state in React
      const updated = incidents.map(item => {
        if (item.incident_id === selectedIncident.incident_id) {
          return {
            ...item,
            approval_status: status,
            approved_by: operatorName,
            execution_notes: executionNotes || "Workflow status updated in simulator.",
            selected_action: selectedActionId || "N/A",
            approval_timestamp: new Date().toISOString()
          };
        }
        return item;
      });
      setIncidents(updated);
      const activeItem = updated.find(x => x.incident_id === selectedIncident.incident_id) || null;
      setSelectedIncident(activeItem);
      alert(`Simulator Mode: Incident status transitioned to '${status}' successfully.`);
      setIsLoading(false);
    } else {
      // Real API POST call to Flask backend
      try {
        const response = await fetch(`/api/incidents/${selectedIncident.incident_id}/approve`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            status,
            approved_by: operatorName,
            execution_notes: executionNotes,
            selected_action_id: selectedActionId
          })
        });
        if (response.ok) {
          alert(`Successfully updated status to '${status}' in DynamoDB.`);
          await fetchIncidents();
        } else {
          alert("Error applying approval status update to backend.");
        }
      } catch (e) {
        alert("Failed to connect to API server.");
      }
      setIsLoading(false);
    }
  };

  // Helper values for Summary counts
  const totalAlerts = incidents.length;
  const pendingApprovals = incidents.filter(x => x.approval_status === "Pending").length;
  const approvedAlerts = incidents.filter(x => x.approval_status === "Approved").length;
  const executedAlerts = incidents.filter(x => x.approval_status === "Executed").length;

  return (
    <div className="console-container">
      {/* 1. Sidebar - Incidents Listing */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <div className="logo-block">
            <Cpu className="logo-icon" size={24} />
            <div>
              <div className="logo-text">CLOUDOPS COPILOT</div>
              <div className="logo-subtitle">AI Incident Console</div>
            </div>
          </div>
          
          {isSimulator ? (
            <div className="status-banner simulator">
              <span className="pulse-dot"></span>
              <span>Simulator Mode (Offline)</span>
            </div>
          ) : (
            <div className="status-banner connected">
              <span className="pulse-dot"></span>
              <span>Connected to DynamoDB</span>
            </div>
          )}
        </div>

        <div className="incidents-list">
          <div style={{ fontSize: '0.72rem', color: '#64748b', fontWeight: 600, padding: '0 8px', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            Active Incident Log
          </div>
          {incidents.map(item => (
            <div 
              key={item.incident_id}
              className={`incident-card ${selectedIncident?.incident_id === item.incident_id ? 'active' : ''}`}
              onClick={() => setSelectedIncident(item)}
            >
              <div className="incident-card-header">
                <span className="incident-title">{item.alarm_name}</span>
                <span className={`badge ${item.approval_status.toLowerCase()}`}>
                  {item.approval_status}
                </span>
              </div>
              <div className="incident-detail-row">
                <span>{item.service}</span>
                <span className="incident-timestamp">
                  {new Date(item.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </span>
              </div>
              <div className="incident-detail-row" style={{ color: '#64748b', fontSize: '0.65rem' }}>
                <span>Region: {item.region}</span>
                <span>Score: {item.confidence_score}%</span>
              </div>
            </div>
          ))}
        </div>
      </aside>

      {/* 2. Main Workspace Panel */}
      {selectedIncident ? (
        <main className="main-workspace">
          {/* Main Header */}
          <header className="main-header">
            <div>
              <div className="header-meta">
                <span className="badge alarm">{selectedIncident.alarm_state}</span>
                <span className="meta-item">
                  <Database size={13} className="meta-icon" />
                  ID: {selectedIncident.incident_id}
                </span>
                <span className="meta-item">
                  <Clock size={13} className="meta-icon" />
                  {new Date(selectedIncident.timestamp).toLocaleString()}
                </span>
              </div>
              <h1 className="main-title">{selectedIncident.alarm_name}</h1>
            </div>
            
            <div className="header-actions">
              <button className="btn btn-secondary" onClick={fetchIncidents} disabled={isLoading}>
                <RefreshCw size={14} className={isLoading ? "pulse-dot" : ""} />
                Sync Console
              </button>
            </div>
          </header>

          {/* Tab Selection */}
          <nav className="tabs-container">
            <button 
              className={`tab-btn ${activeTab === "analysis" ? "active" : ""}`}
              onClick={() => setActiveTab("analysis")}
            >
              AI Report & Analysis
            </button>
            <button 
              className={`tab-btn ${activeTab === "remediation" ? "active" : ""}`}
              onClick={() => setActiveTab("remediation")}
            >
              Remediation Planner
            </button>
            <button 
              className={`tab-btn ${activeTab === "infrastructure" ? "active" : ""}`}
              onClick={() => setActiveTab("infrastructure")}
            >
              Infrastructure Context
            </button>
            <button 
              className={`tab-btn ${activeTab === "trends" ? "active" : ""}`}
              onClick={() => setActiveTab("trends")}
            >
              System Operations Trends
            </button>
          </nav>

          {/* Workspace Scroll Area */}
          <section className="workspace-scrollable">
            {/* TAB: AI ANALYSIS REPORT */}
            {activeTab === "analysis" && (
              <div className="panel-grid">
                <div className="glass-card report-content">
                  <div className="card-title-block">
                    <h2 className="card-title">
                      <FileText size={18} className="card-icon" />
                      9-Section AI Incident Analysis Report
                    </h2>
                    <span style={{ fontSize: '0.75rem', color: '#64748b' }}>Model: {selectedIncident.model_name}</span>
                  </div>
                  
                  {/* Parse basic sections cleanly */}
                  {selectedIncident.analysis_report.split(/\n(?=\d\.\s)/).map((section, idx) => {
                    const lines = section.trim().split("\n");
                    const header = lines[0];
                    const body = lines.slice(1).join("\n");
                    
                    return (
                      <div key={idx} className="report-section">
                        <div className="report-section-header">{header}</div>
                        <div className="report-section-body">{body}</div>
                      </div>
                    );
                  })}
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                  <div className="glass-card">
                    <h3 className="card-title" style={{ fontSize: '0.9rem', marginBottom: '14px' }}>
                      Operational Runbook
                    </h3>
                    <div className="meta-card">
                      <div className="meta-label">Associated Profile</div>
                      <div className="meta-value" style={{ textTransform: 'capitalize' }}>
                        {selectedIncident.runbook_used.replace("_", " ")}
                      </div>
                    </div>
                    <div className="meta-card" style={{ marginTop: '10px' }}>
                      <div className="meta-label">LLM Performance</div>
                      <div className="meta-value">{selectedIncident.execution_duration_ms} ms</div>
                    </div>
                  </div>

                  <div className="glass-card">
                    <h3 className="card-title" style={{ fontSize: '0.9rem', marginBottom: '14px' }}>
                      Reviewer Auditing
                    </h3>
                    <div className="meta-card">
                      <div className="meta-label">Workflow Status</div>
                      <div className="meta-value">
                        <span className={`badge ${selectedIncident.approval_status.toLowerCase()}`}>
                          {selectedIncident.approval_status}
                        </span>
                      </div>
                    </div>
                    <div className="meta-card" style={{ marginTop: '10px' }}>
                      <div className="meta-label">Assigned Operator</div>
                      <div className="meta-value">{selectedIncident.approved_by}</div>
                    </div>
                    {selectedIncident.approval_timestamp !== "N/A" && (
                      <div className="meta-card" style={{ marginTop: '10px' }}>
                        <div className="meta-label">Timestamp</div>
                        <div className="meta-value" style={{ fontSize: '0.75rem' }}>
                          {new Date(selectedIncident.approval_timestamp).toLocaleString()}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* TAB: REMEDIATION PLANNER */}
            {activeTab === "remediation" && (
              <div className="panel-single">
                <div className="glass-card">
                  <div className="card-title-block">
                    <h2 className="card-title">
                      <ShieldAlert size={18} className="card-icon" />
                      Remediation Planner (Human-in-the-Loop Gate)
                    </h2>
                    <span className="badge pending">GitOps Safe</span>
                  </div>

                  {selectedIncident.planner_output ? (
                    <div>
                      <div className="plan-header-block">
                        <div className="plan-summary">
                          Summary: {selectedIncident.planner_output.recommended_action_summary}
                        </div>
                        <div className="plan-reason">
                          Justification: {selectedIncident.planner_output.reason}
                        </div>
                      </div>

                      <div className="form-label" style={{ marginBottom: '10px' }}>
                        Candidate Remediation Choices (Select Action)
                      </div>
                      
                      <div className="candidates-container">
                        {selectedIncident.planner_output.candidate_actions.map(action => (
                          <div 
                            key={action.action_id}
                            className={`candidate-action-card ${selectedActionId === action.action_id ? 'selected' : ''}`}
                            onClick={() => {
                              if (selectedIncident.approval_status === "Pending") {
                                setSelectedActionId(action.action_id);
                              }
                            }}
                          >
                            <div className="candidate-action-header">
                              <span className="candidate-id">{action.action_id}</span>
                              <div style={{ display: 'flex', gap: '8px' }}>
                                <span className={`risk-indicator ${action.risk.toLowerCase()}`}>
                                  Risk: {action.risk}
                                </span>
                                <span className="risk-indicator" style={{ background: 'rgba(255,255,255,0.05)', color: '#fff' }}>
                                  Confidence: {action.confidence}%
                                </span>
                              </div>
                            </div>
                            
                            <div className="candidate-desc">{action.description}</div>
                            
                            <div className="candidate-details-grid">
                              <div className="candidate-detail-col">
                                <span className="candidate-detail-label">Cost Impact</span>
                                <span className="candidate-detail-value cost-impact">{action.estimated_cost_impact}</span>
                              </div>
                              <div className="candidate-detail-col">
                                <span className="candidate-detail-label">Rollback Policy</span>
                                <span className="candidate-detail-value">{action.rollback_strategy}</span>
                              </div>
                              <div className="candidate-detail-col">
                                <span className="candidate-detail-label">Validation Steps</span>
                                <span className="candidate-detail-value">{action.suggested_validation_steps}</span>
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>

                      {/* Interactive Sign-off form */}
                      {selectedIncident.approval_status === "Pending" ? (
                        <div className="approval-form">
                          <div className="form-group">
                            <label className="form-label">Operator Sign-Off Signature</label>
                            <input 
                              type="text" 
                              className="input-text" 
                              placeholder="e.g. Lead DevOps Engineer"
                              value={operatorName}
                              onChange={(e) => setOperatorName(e.target.value)}
                            />
                          </div>
                          <div className="form-group">
                            <label className="form-label">Audit Logs / Execution Notes</label>
                            <input 
                              type="text" 
                              className="input-text" 
                              placeholder="Add justifications, validation logs, or ticket references"
                              value={executionNotes}
                              onChange={(e) => setExecutionNotes(e.target.value)}
                            />
                          </div>
                          <div className="actions-row">
                            <button 
                              className="btn btn-approve"
                              onClick={() => handleApprovalUpdate("Approved")}
                            >
                              Approve Configuration Change
                            </button>
                            <button 
                              className="btn btn-reject"
                              onClick={() => handleApprovalUpdate("Rejected")}
                            >
                              Reject Change
                            </button>
                          </div>
                        </div>
                      ) : (
                        <div style={{ marginTop: '24px', padding: '16px', borderRadius: '8px', background: 'rgba(255,255,255,0.02)', border: '1px solid rgba(255,255,255,0.04)', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                          <div className="form-label" style={{ color: '#38bdf8' }}>Audited Workflow Activity</div>
                          <div style={{ fontSize: '0.85rem' }}>
                            <strong>Selected Action ID:</strong> <code>{selectedIncident.selected_action}</code>
                          </div>
                          <div style={{ fontSize: '0.85rem' }}>
                            <strong>Auditor User:</strong> {selectedIncident.approved_by}
                          </div>
                          <div style={{ fontSize: '0.85rem' }}>
                            <strong>Operation Status:</strong> <span className={`badge ${selectedIncident.approval_status.toLowerCase()}`}>{selectedIncident.approval_status}</span>
                          </div>
                          <div style={{ fontSize: '0.85rem', color: '#94a3b8' }}>
                            <strong>Audit Logs:</strong> {selectedIncident.execution_notes}
                          </div>
                          
                          {selectedIncident.approval_status === "Approved" && (
                            <div className="actions-row" style={{ marginTop: '12px', borderTop: '1px solid rgba(255,255,255,0.04)', paddingTop: '16px' }}>
                              <button 
                                className="btn btn-primary"
                                onClick={() => handleApprovalUpdate("Executed")}
                              >
                                Simulate GitOps Execution (Pipeline Run)
                              </button>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  ) : (
                    <div>No structured remediation plan generated for this incident type.</div>
                  )}
                </div>
              </div>
            )}

            {/* TAB: INFRASTRUCTURE CONTEXT */}
            {activeTab === "infrastructure" && (
              <div className="panel-single">
                <div className="glass-card">
                  <div className="card-title-block">
                    <h2 className="card-title">
                      <Database size={18} className="card-icon" />
                      Live Infrastructure Enrichment Context
                    </h2>
                  </div>

                  {selectedIncident.infrastructure_context?.ec2_context ? (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
                      <div>
                        <div className="form-label" style={{ marginBottom: '12px', color: '#38bdf8' }}>EC2 Server Context</div>
                        <div className="meta-grid">
                          <div className="meta-card">
                            <div className="meta-label">Instance Name</div>
                            <div className="meta-value">{selectedIncident.infrastructure_context.ec2_context.instance_name}</div>
                          </div>
                          <div className="meta-card">
                            <div className="meta-label">Instance Type</div>
                            <div className="meta-value">{selectedIncident.infrastructure_context.ec2_context.instance_type}</div>
                          </div>
                          <div className="meta-card">
                            <div className="meta-label">Availability Zone</div>
                            <div className="meta-value">{selectedIncident.infrastructure_context.ec2_context.availability_zone}</div>
                          </div>
                          <div className="meta-card">
                            <div className="meta-label">Private IP</div>
                            <div className="meta-value">{selectedIncident.infrastructure_context.ec2_context.private_ip}</div>
                          </div>
                          <div className="meta-card">
                            <div className="meta-label">VPC ID</div>
                            <div className="meta-value" style={{ fontSize: '0.78rem' }}>
                              {selectedIncident.infrastructure_context.ec2_context.vpc_id}
                            </div>
                          </div>
                          <div className="meta-card">
                            <div className="meta-label">State</div>
                            <div className="meta-value" style={{ color: '#34d399' }}>
                              {selectedIncident.infrastructure_context.ec2_context.current_state}
                            </div>
                          </div>
                        </div>

                        <div className="meta-card" style={{ marginTop: '16px' }}>
                          <div className="meta-label">Instance Tags</div>
                          <div className="tag-cloud">
                            {Object.entries(selectedIncident.infrastructure_context.ec2_context.tags || {}).map(([k, v]) => (
                              <span key={k} className="tag-item">{k}: {String(v)}</span>
                            ))}
                          </div>
                        </div>
                      </div>

                      {selectedIncident.infrastructure_context?.cloudwatch_context && (
                        <div>
                          <div className="form-label" style={{ marginBottom: '12px', color: '#38bdf8' }}>CloudWatch Configuration</div>
                          <div className="meta-grid">
                            <div className="meta-card">
                              <div className="meta-label">Namespace</div>
                              <div className="meta-value">{selectedIncident.infrastructure_context.cloudwatch_context.metric_namespace}</div>
                            </div>
                            <div className="meta-card">
                              <div className="meta-label">Metric</div>
                              <div className="meta-value">{selectedIncident.infrastructure_context.cloudwatch_context.metric_name}</div>
                            </div>
                            <div className="meta-card">
                              <div className="meta-label">Threshold</div>
                              <div className="meta-value">{selectedIncident.infrastructure_context.cloudwatch_context.threshold}</div>
                            </div>
                            <div className="meta-card">
                              <div className="meta-label">Evaluation State</div>
                              <div className="meta-value" style={{ color: '#f87171' }}>
                                {selectedIncident.infrastructure_context.cloudwatch_context.alarm_state}
                              </div>
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  ) : (
                    <div>No server infrastructure metadata context was enriched for this incident.</div>
                  )}
                </div>
              </div>
            )}

            {/* TAB: SYSTEM OPERATIONS TRENDS */}
            {activeTab === "trends" && (
              <div className="panel-single">
                {/* Stats Summary Rows */}
                <div className="metrics-summary-row">
                  <div className="summary-card">
                    <div className="summary-icon-block">
                      <ShieldAlert size={20} />
                    </div>
                    <div className="summary-info">
                      <span className="summary-label">Total Alarms</span>
                      <span className="summary-value">{totalAlerts}</span>
                    </div>
                  </div>

                  <div className="summary-card">
                    <div className="summary-icon-block" style={{ color: '#3b82f6', background: 'rgba(59,130,246,0.08)' }}>
                      <Clock size={20} />
                    </div>
                    <div className="summary-info">
                      <span className="summary-label">Pending</span>
                      <span className="summary-value">{pendingApprovals}</span>
                    </div>
                  </div>

                  <div className="summary-card">
                    <div className="summary-icon-block" style={{ color: '#8b5cf6', background: 'rgba(139,92,246,0.08)' }}>
                      <CheckCircle size={20} />
                    </div>
                    <div className="summary-info">
                      <span className="summary-label">Approved</span>
                      <span className="summary-value">{approvedAlerts}</span>
                    </div>
                  </div>

                  <div className="summary-card">
                    <div className="summary-icon-block" style={{ color: '#10b981', background: 'rgba(16,185,129,0.08)' }}>
                      <CheckCircle size={20} />
                    </div>
                    <div className="summary-info">
                      <span className="summary-label">Executed</span>
                      <span className="summary-value">{executedAlerts}</span>
                    </div>
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '24px' }}>
                  <div className="glass-card">
                    <h3 className="card-title">
                      <TrendingUp size={16} className="card-icon" />
                      CPU Utilization History (i-0987654321fedcba0)
                    </h3>
                    <div className="chart-container">
                      <svg className="chart-svg" viewBox="0 0 400 200">
                        <defs>
                          <linearGradient id="chart-gradient" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="0%" stopColor="#00d2ff" />
                            <stop offset="100%" stopColor="#00d2ff" stopOpacity="0" />
                          </linearGradient>
                        </defs>
                        {/* Horizontal grid lines */}
                        <line className="chart-grid-line" x1="40" y1="30" x2="380" y2="30" />
                        <line className="chart-grid-line" x1="40" y1="80" x2="380" y2="80" />
                        <line className="chart-grid-line" x1="40" y1="130" x2="380" y2="130" />
                        <line className="chart-axis-line" x1="40" y1="170" x2="380" y2="170" />
                        
                        {/* Axis Labels */}
                        <text className="chart-axis-text" x="15" y="34">100%</text>
                        <text className="chart-axis-text" x="20" y="84">50%</text>
                        <text className="chart-axis-text" x="25" y="134">25%</text>
                        <text className="chart-axis-text" x="25" y="174">0%</text>

                        <text className="chart-axis-text" x="40" y="188">14:30</text>
                        <text className="chart-axis-text" x="125" y="188">14:40</text>
                        <text className="chart-axis-text" x="210" y="188">14:50</text>
                        <text className="chart-axis-text" x="295" y="188">15:00</text>
                        <text className="chart-axis-text" x="355" y="188">Live</text>
                        
                        {/* Alarm Threshold marker */}
                        <line x1="40" y1="50" x2="380" y2="50" stroke="#ef4444" strokeWidth="1.5" strokeDasharray="4 4" />
                        <text x="310" y="46" fill="#f87171" fontSize="9" fontWeight="600">Threshold: 80%</text>

                        {/* Chart Line Paths */}
                        <path className="chart-area-path" d="M 40 150 Q 80 160 120 120 T 200 90 T 280 60 T 360 40 L 360 170 L 40 170 Z" />
                        <path className="chart-line-path" d="M 40 150 Q 80 160 120 120 T 200 90 T 280 60 T 360 40" />
                      </svg>
                    </div>
                  </div>

                  <div className="glass-card">
                    <h3 className="card-title">
                      <TrendingUp size={16} className="card-icon" />
                      Incident Frequency (Weekly Distribution)
                    </h3>
                    <div className="chart-container">
                      <svg className="chart-svg" viewBox="0 0 400 200">
                        {/* Horizontal grid lines */}
                        <line className="chart-grid-line" x1="40" y1="40" x2="380" y2="40" />
                        <line className="chart-grid-line" x1="40" y1="100" x2="380" y2="100" />
                        <line className="chart-axis-line" x1="40" y1="160" x2="380" y2="160" />

                        {/* Axis Labels */}
                        <text className="chart-axis-text" x="20" y="44">10</text>
                        <text className="chart-axis-text" x="25" y="104">5</text>
                        <text className="chart-axis-text" x="25" y="164">0</text>

                        <text className="chart-axis-text" x="60" y="178">Mon</text>
                        <text className="chart-axis-text" x="110" y="178">Tue</text>
                        <text className="chart-axis-text" x="160" y="178">Wed</text>
                        <text className="chart-axis-text" x="210" y="178">Thu</text>
                        <text className="chart-axis-text" x="260" y="178">Fri</text>
                        <text className="chart-axis-text" x="310" y="178">Sat</text>
                        <text className="chart-axis-text" x="360" y="178">Sun</text>

                        {/* Bar graphics */}
                        <rect className="chart-bar" x="55" y="100" width="20" height="60" />
                        <rect className="chart-bar" x="105" y="124" width="20" height="36" />
                        <rect className="chart-bar" x="155" y="76" width="20" height="84" />
                        <rect className="chart-bar" x="205" y="52" width="20" height="108" />
                        <rect className="chart-bar" x="255" y="40" width="20" height="120" />
                        <rect className="chart-bar" x="305" y="136" width="20" height="24" />
                        <rect className="chart-bar" x="355" y="112" width="20" height="48" />
                      </svg>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </section>
        </main>
      ) : (
        <main className="main-workspace">
          <div className="empty-state">
            <AlertTriangle className="empty-icon" />
            <div className="empty-text">No active incident selected</div>
          </div>
        </main>
      )}
    </div>
  );
}
