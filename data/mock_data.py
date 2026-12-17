import random

CITIES_DATA = [
    ("Москва", 55.7558, 37.6173, "Центр"),
    ("Санкт-Петербург", 59.9343, 30.3351, "Северо-Запад"),
    ("Новосибирск", 55.0084, 82.9357, "Сибирь"),
    ("Екатеринбург", 56.8389, 60.6057, "Урал"),
    ("Казань", 55.7963, 49.1088, "Поволжье"),
    ("Нижний Новгород", 56.3269, 44.0059, "Поволжье"),
    ("Челябинск", 55.1644, 61.4368, "Урал"),
    ("Омск", 54.9885, 73.3242, "Сибирь"),
    ("Самара", 53.1959, 50.1002, "Поволжье"),
    ("Ростов-на-Дону", 47.2357, 39.7015, "Юг"),
    ("Уфа", 54.7388, 55.9721, "Урал"),
    ("Красноярск", 56.0153, 92.8932, "Сибирь"),
    ("Воронеж", 51.6720, 39.1843, "Центр"),
    ("Пермь", 58.0105, 56.2502, "Урал"),
    ("Волгоград", 48.7080, 44.5133, "Юг"),
    ("Краснодар", 45.0355, 38.9753, "Юг"),
    ("Саратов", 51.5336, 46.0343, "Поволжье"),
    ("Тюмень", 57.1522, 65.5272, "Урал"),
    ("Тольятти", 53.5303, 49.3461, "Поволжье"),
    ("Ижевск", 56.8527, 53.2115, "Урал"),
    ("Барнаул", 53.3548, 83.7698, "Сибирь"),
    ("Ульяновск", 54.3142, 48.4031, "Поволжье"),
    ("Иркутск", 52.2870, 104.3050, "Сибирь"),
    ("Хабаровск", 48.4827, 135.0838, "Дальний Восток"),
    ("Ярославль", 57.6261, 39.8845, "Центр"),
    ("Владивосток", 43.1155, 131.8855, "Дальний Восток"),
    ("Махачкала", 42.9764, 47.5024, "Кавказ"),
    ("Томск", 56.4846, 84.9476, "Сибирь"),
    ("Оренбург", 51.7682, 55.0969, "Урал"),
    ("Кемерово", 55.3547, 86.0873, "Сибирь"),
    ("Рязань", 54.6269, 39.6916, "Центр"),
    ("Астрахань", 46.3497, 48.0408, "Юг"),
    ("Пенза", 53.1959, 45.0183, "Поволжье"),
    ("Липецк", 52.6031, 39.5708, "Центр"),
    ("Киров", 58.6035, 49.6679, "Поволжье"),
    ("Чебоксары", 56.1439, 47.2489, "Поволжье"),
    ("Тула", 54.1961, 37.6182, "Центр"),
    ("Калининград", 54.7104, 20.4522, "Северо-Запад"),
    ("Сочи", 43.5855, 39.7231, "Юг"),
    ("Мурманск", 68.9585, 33.0827, "Северо-Запад"),
    ("Норильск", 69.3535, 88.2027, "Сибирь"),
    ("Якутск", 62.0355, 129.6755, "Дальний Восток"),
    ("Сургут", 61.2540, 73.3962, "Урал"),
    ("Чита", 52.0340, 113.4994, "Сибирь"),
    ("Магадан", 59.5682, 150.8085, "Дальний Восток"),
    ("Архангельск", 64.5393, 40.5182, "Северо-Запад"),
]


class MockData:
    def __init__(self):
        self.districts = ["Центр", "Северо-Запад", "Сибирь", "Урал", "Поволжье", "Юг", "Дальний Восток", "Кавказ"]
        self.sensors = self._generate_sensors()
        self.history = self._generate_history()
        self.user_thresholds = {
            "pm25": 35.0,
            "co2": 1000.0,
            "check_pm25": True,
            "check_co2": True,
            "check_temp_hum": True,
            "pm25_weight": 0.8,
            "co2_weight": 0.6,
            "risk_group": "Обычный человек"
        }
        self.metrics = self._generate_metrics()
        self.learning_questions = []

    def _generate_sensors(self):
        sensors = []
        for i, (city, lat, lon, region) in enumerate(CITIES_DATA, start=1):
            pm25 = round(random.uniform(8, 75), 1)
            co2 = random.randint(420, 1150)
            temp = round(random.uniform(8, 26), 1)
            humidity = random.randint(40, 80)

            if pm25 > 50:
                status = "danger"
            elif pm25 > 25:
                status = "warning"
            else:
                status = "ok"

            sensors.append({
                "id": f"sensor_{i:02d}",
                "city": city,
                "district": region,
                "lat": lat + random.uniform(-0.25, 0.25),
                "lon": lon + random.uniform(-0.25, 0.25),
                "address": f"{city}, пост наблюдения №{i}",
                "pm25": pm25,
                "co2": co2,
                "temp": temp,
                "humidity": humidity,
                "status": status,
                "online": random.random() > 0.05,
                "date": "2026-12-16"
            })
        return sensors

    def _generate_history(self):
        hist = {}
        for s in self.sensors:
            base = s["pm25"]
            hist[s["city"]] = [round(max(2, base + random.uniform(-15, 15)), 1) for _ in range(12)]
        return hist

    def _generate_metrics(self):
        return {
            "mae": 4.5,
            "availability": 99.6,
            "false_alarms": 10.0,
            "active_sensors": len(self.sensors) - 2,
            "measurements_processed": 12547,
            "avg_latency": "2.1 сек"
        }

    def get_sensors_by_district(self, district=None):
        if district and district != "Все районы":
            return [s for s in self.sensors if s["district"] == district]
        return self.sensors

    def get_sensor_by_city(self, city):
        for s in self.sensors:
            if s["city"] == city:
                return s
        return self.sensors[0]

    def get_cities(self):
        return [s["city"] for s in self.sensors]

    def update_user_thresholds(self, new_thresholds):
        self.user_thresholds.update(new_thresholds)

    def add_learning_question(self, question):
        self.learning_questions.append(question)

    def get_learning_questions(self):
        return self.learning_questions.copy()

    def clear_learning_questions(self):
        self.learning_questions.clear()


mock_data = MockData()
