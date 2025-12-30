"""
Guardian Agent
Safety validation agent for risk assessment and operation approval.
"""
from typing import Dict, Any
from ..base.base_agent import BaseAgent


class GuardianAgent(BaseAgent):
    """
    Guardian agent for safety validation and risk management.
    
    Responsibilities:
    - Validate risk scores from Commander decisions
    - Block high-risk operations
    - Enforce safety thresholds
    - Log safety violations
    """
    
    # Default risk threshold
    DEFAULT_RISK_THRESHOLD = 7
    
    def __init__(self, agent_id: str, agent_name: str, tenant_id: str, mission_payload: Dict[str, Any], configuration: Dict[str, Any] = None):
        super().__init__(agent_id, agent_name, tenant_id, mission_payload, configuration)
        
        # Load custom risk threshold from configuration
        self.risk_threshold = self.get_config("risk_threshold", self.DEFAULT_RISK_THRESHOLD)
    
    def validate_mission(self) -> bool:
        """Validate that the mission contains a risk score."""
        if "risk_score" not in self.mission_payload:
            self.log_error("Missing required field: risk_score")
            return False
        
        risk_score = self.mission_payload["risk_score"]
        
        if not isinstance(risk_score, (int, float)):
            self.log_error(f"Invalid risk_score type: {type(risk_score)}")
            return False
        
        if risk_score < 0 or risk_score > 10:
            self.log_error(f"Risk score out of range: {risk_score}")
            return False
        
        return True
    
    def execute_mission(self) -> Dict[str, Any]:
        """
        Execute the guardian's validation process.
        
        Returns:
            Dictionary containing validation results
        """
        risk_score = self.mission_payload["risk_score"]
        operation = self.mission_payload.get("operation", "unknown")
        context = self.mission_payload.get("context", {})
        
        self.log_info(f"Validating operation '{operation}' with risk score {risk_score}")
        
        # Perform validation
        is_approved = risk_score < self.risk_threshold
        status = "APPROVED" if is_approved else "BLOCKED"
        
        # Log the decision
        if not is_approved:
            self.log_warning(f"Operation '{operation}' BLOCKED due to high risk score: {risk_score}")
        else:
            self.log_info(f"Operation '{operation}' APPROVED with risk score: {risk_score}")
        
        result = {
            "operation": operation,
            "risk_score": risk_score,
            "risk_threshold": self.risk_threshold,
            "status": status,
            "approved": is_approved,
            "context": context
        }
        
        return result
    
    def shutdown(self) -> None:
        """Perform cleanup after validation."""
        self.log_info("Guardian validation complete")
