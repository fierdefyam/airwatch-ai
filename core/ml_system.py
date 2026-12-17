import random
from datetime import datetime, timedelta
from data.mock_data import mock_data


class MockMLSystem:
    def __init__(self):
        self.feedback_history = []
        self.adaptive_learning_enabled = True

    def get_ranked_sensors(self, sensors, thresholds, limit=20):
        scored = []
        for s in sensors:
            score = 0
            if thresholds.get("check_pm25", True):
                ratio = s["pm25"] / max(1.0, thresholds["pm25"])
                score += ratio * 100 * thresholds.get("pm25_weight", 0.8)
            if thresholds.get("check_co2", True):
                ratio = s["co2"] / max(1.0, thresholds["co2"])
                score += ratio * 50 * thresholds.get("co2_weight", 0.6)
            score += random.randint(0, 15)
            scored.append((score, s))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [s for _, s in scored[:limit]]

    def get_forecast(self, sensor, thresholds, hours=6):
        base = sensor["pm25"]
        trend = random.uniform(-1.0, 2.0)
        forecast = []
        for h in range(1, hours + 1):
            val = round(max(0, base + trend * h + random.uniform(-1.5, 1.5)), 1)
            forecast.append({"hour": h, "pm25": val})
        peak = max(f["pm25"] for f in forecast)
        return {
            "forecast": forecast,
            "peak_pm25": peak,
            "exceed_alert": peak > thresholds["pm25"],
            "threshold": thresholds["pm25"]
        }

    def process_feedback(self, sensor_id, feedback_type, district):
        self.feedback_history.append({
            "sensor_id": sensor_id,
            "feedback": feedback_type,
            "district": district,
            "timestamp": datetime.now()
        })
        return self.analyze_feedback_patterns()

    def analyze_feedback_patterns(self):
        if not self.adaptive_learning_enabled:
            return None
        recent = self.feedback_history[-10:]
        if len(recent) < 3:
            return None
        stats = {}
        for fb in recent:
            d = fb["district"]
            stats.setdefault(d, {"ack": 0, "false_alarm": 0})
            stats[d][fb["feedback"]] += 1
        for district, st in stats.items():
            total = st["ack"] + st["false_alarm"]
            if total >= 2:
                ratio = st["ack"] / total
                if 0.3 <= ratio <= 0.7:
                    return {
                        "type": "clarification",
                        "district": district,
                        "message": f"По региону «{district}» смешанные отзывы.\nВы чувствительны к воздуху здесь?",
                        "confidence": 0.6
                    }
        return None

    def update_thresholds_based_on_feedback(self, current_thresholds, history):
        updated = current_thresholds.copy()
        limit = datetime.now() - timedelta(hours=24)
        for fb in [x for x in history if x["timestamp"] > limit]:
            if fb["feedback"] == "false_alarm":
                updated["pm25"] = round(min(100.0, updated["pm25"] + 1.5), 1)
            elif fb["feedback"] == "ack":
                updated["pm25"] = round(max(10.0, updated["pm25"] - 0.5), 1)
        return updated

    def get_learning_metrics(self):
        total = len(self.feedback_history)
        positive = len([f for f in self.feedback_history if f["feedback"] == "ack"])
        return {
            "total_feedback_processed": total,
            "model_accuracy": (positive / total) if total else 0.5,
            "active_learning_questions": len(mock_data.learning_questions),
            "adaptation_rate": min(0.95, total / 50)
        }


ml_system = MockMLSystem()
