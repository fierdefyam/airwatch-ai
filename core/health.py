from config.settings import NORM_PM25, NORM_CO2, NORM_HUM_LOW, NORM_HUM_HIGH


def get_pm25_norm_diff(pm25):
    diff = pm25 - NORM_PM25
    if abs(diff) < 0.05:
        return f"ровно норма {NORM_PM25:.0f}"
    if diff > 0:
        return f"на {diff:.1f} выше нормы {NORM_PM25:.0f}"
    return f"на {abs(diff):.1f} ниже нормы {NORM_PM25:.0f}"


def get_pm25_effect(pm25):
    if pm25 <= 15:
        return "идеально для лёгких"
    elif pm25 <= 25:
        return "безопасно, дыхание свободное"
    elif pm25 <= 35:
        return "в пределах нормы, риска нет"
    elif pm25 <= 55:
        return "першение в горле, раздражение глаз"
    elif pm25 <= 150:
        return "кашель, одышка, нагрузка на сердце"
    else:
        return "токсичное поражение лёгких и сосудов"


def get_co2_norm_diff(co2):
    diff = co2 - NORM_CO2
    if abs(diff) < 0.5:
        return f"ровно норма {NORM_CO2:.0f}"
    if diff > 0:
        return f"на {int(diff)} выше нормы {int(NORM_CO2)}"
    return f"на {int(abs(diff))} ниже нормы {int(NORM_CO2)}"


def get_co2_effect(co2):
    if co2 <= 800:
        return "свежо, максимальная концентрация"
    elif co2 <= 1000:
        return "норма, слегка заметна духота"
    elif co2 <= 1500:
        return "сонливость, вялость, головная боль"
    else:
        return "тяжело дышать, тошнота, падение внимания"


def get_hum_norm_text(hum):
    if hum < NORM_HUM_LOW:
        return f"на {int(NORM_HUM_LOW - hum)}% ниже нормы 40–65%"
    elif hum > NORM_HUM_HIGH:
        return f"на {int(hum - NORM_HUM_HIGH)}% выше нормы 40–65%"
    return "в норме 40–65%"


def get_hum_effect(hum):
    if hum < NORM_HUM_LOW:
        return "сухость слизистых и кожи"
    elif hum <= NORM_HUM_HIGH:
        return "комфортно"
    else:
        return "тяжесть, риск плесени"


def get_status_panel_info(pm25, threshold):
    if pm25 > threshold * 1.3:
        return (
            "🆘 Очень грязно",
            "токсичное воздействие на лёгкие и сосуды; выходить на улицу нельзя.",
            "#5b21b6", "#ede9fe", "#7c3aed"
        )
    elif pm25 > threshold:
        return (
            "🆘 Загрязнено",
            "кашель, одышка, нагрузка на сердце; астматикам остаться в помещении.",
            "#991b1b", "#fee2e2", "#dc2626"
        )
    elif pm25 > threshold * 0.7:
        return (
            "⚠️ Средне",
            "першение в горле и раздражение глаз; чувствительным сократить прогулку.",
            "#854d0e", "#fef9c3", "#eab308"
        )
    else:
        return (
            "🌿 Чисто",
            "воздух безопасен для всех, дыхание свободное, риска для организма нет.",
            "#166534", "#dcfce7", "#22c55e"
        )


def get_zone_status(pm25, threshold):
    if pm25 > threshold * 1.3:
        return "danger", "🆘 Загрязнено", "#7c3aed", "#ede9fe"
    elif pm25 > threshold:
        return "danger", "🆘 Загрязнено", "#dc2626", "#fee2e2"
    elif pm25 > threshold * 0.7:
        return "warning", "⚠️ Средне", "#ca8a04", "#fef9c3"
    else:
        return "ok", "🌿 Чисто", "#16a34a", "#dcfce7"


def get_marker_color_hex(pm25, threshold):
    if pm25 > threshold * 1.3:
        return "#8e44ad"
    elif pm25 > threshold:
        return "#e74c3c"
    elif pm25 > threshold * 0.7:
        return "#f1c40f"
    else:
        return "#2ecc71"
