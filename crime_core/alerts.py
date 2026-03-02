"""
Alert System Module.
Handles alert generation, notification dispatch, and alert management.
"""
import logging
import json
from datetime import datetime

logger = logging.getLogger(__name__)


class AlertManager:
    """Manages crime detection alerts."""

    def __init__(self):
        self.active_alerts = []
        self.alert_history = []
        self.max_active = 20
        self.cooldown_seconds = 10  # Prevent duplicate alerts
        self._last_alert_times = {}

    def create_alert(self, alert_data):
        """
        Create a new alert from detection data.
        Returns alert dict if created, None if in cooldown.
        """
        alert_type = alert_data.get('type', 'unknown')

        # Check cooldown
        now = datetime.now()
        last_time = self._last_alert_times.get(alert_type)
        if last_time and (now - last_time).total_seconds() < self.cooldown_seconds:
            return None

        alert = {
            'id': len(self.alert_history) + 1,
            'type': alert_type,
            'severity': alert_data.get('severity', 'medium'),
            'confidence': alert_data.get('confidence', 0),
            'description': alert_data.get('description', ''),
            'timestamp': now.isoformat(),
            'acknowledged': False,
        }

        self.active_alerts.insert(0, alert)
        self.alert_history.insert(0, alert)
        self._last_alert_times[alert_type] = now

        # Trim active alerts
        if len(self.active_alerts) > self.max_active:
            self.active_alerts = self.active_alerts[:self.max_active]

        logger.warning(f"🚨 ALERT: {alert['description']}")
        return alert

    def acknowledge_alert(self, alert_id):
        """Mark an alert as acknowledged."""
        for alert in self.active_alerts:
            if alert['id'] == alert_id:
                alert['acknowledged'] = True
                self.active_alerts = [a for a in self.active_alerts if not a['acknowledged']]
                return True
        return False

    def get_active_alerts(self):
        """Get all unacknowledged alerts."""
        return [a for a in self.active_alerts if not a['acknowledged']]

    def get_latest_alert(self):
        """Get the most recent alert."""
        return self.active_alerts[0] if self.active_alerts else None

    def get_severity_counts(self):
        """Get count of alerts by severity."""
        counts = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0}
        for alert in self.active_alerts:
            sev = alert.get('severity', 'low')
            counts[sev] = counts.get(sev, 0) + 1
        return counts

    def clear_all(self):
        """Clear all active alerts."""
        self.active_alerts.clear()

    def to_json(self):
        """Serialize active alerts to JSON."""
        return json.dumps(self.get_active_alerts(), default=str)


# Global alert manager
_alert_manager = None


def get_alert_manager() -> AlertManager:
    """Get or create the global alert manager."""
    global _alert_manager
    if _alert_manager is None:
        _alert_manager = AlertManager()
    return _alert_manager
