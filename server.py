import os
import logging
from flask import Flask, jsonify, request
import boto3
from storage import list_recent_incidents
from approval import update_approval_status

app = Flask(__name__)

logging.basicConfig(
    level=logging.INFO,
    format='{"timestamp": "%(asctime)s", "level": "%(levelname)s", "module": "%(name)s", "message": "%(message)s"}'
)
logger = logging.getLogger("server")

@app.route("/api/incidents", methods=["GET"])
def get_incidents():
    """
    Scans and retrieves the latest incident records from DynamoDB table.
    """
    logger.info("Received request to list incidents.")
    session = boto3.Session()
    try:
        incidents = list_recent_incidents(30, session)
        return jsonify(incidents)
    except Exception as e:
        logger.error(f"Error listing incidents from DynamoDB: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500

@app.route("/api/incidents/<incident_id>/approve", methods=["POST"])
def approve_incident(incident_id):
    """
    Performs atomic approval status transition updates on specified incidents.
    """
    logger.info(f"Received approval update request for incident {incident_id}")
    data = request.get_json() or {}
    status = data.get("status")
    approved_by = data.get("approved_by", "Operations Console")
    execution_notes = data.get("execution_notes", "")
    selected_action_id = data.get("selected_action_id", "N/A")
    
    if not status:
        return jsonify({"error": "Missing 'status' in request body"}), 400
        
    session = boto3.Session()
    try:
        success = update_approval_status(
            incident_id=incident_id,
            status=status,
            approved_by=approved_by,
            execution_notes=execution_notes,
            selected_action_id=selected_action_id,
            session=session
        )
        if success:
            return jsonify({"message": "Incident status updated successfully"}), 200
        else:
            return jsonify({"error": "Failed to update incident status"}), 500
    except Exception as e:
        logger.error(f"Error updating incident status: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    logger.info(f"Starting Flask integration server on port {port}")
    app.run(host="0.0.0.0", port=port, debug=True)
