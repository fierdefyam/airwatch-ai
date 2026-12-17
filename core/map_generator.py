try:
    import folium
    HAS_FOLIUM = True
except Exception:
    HAS_FOLIUM = False

from config.settings import NORM_PM25
from data.mock_data import mock_data
from core.health import (
    get_marker_color_hex, get_pm25_norm_diff, get_pm25_effect,
    get_status_panel_info, get_co2_norm_diff, get_co2_effect, get_hum_norm_text
)


def generate_russia_map_html(file_path="russia_air_map.html"):
    if not HAS_FOLIUM:
        return False

    threshold = mock_data.user_thresholds["pm25"]

    m = folium.Map(
        location=[61.5240, 95.0],
        zoom_start=3,
        min_zoom=2,
        tiles="OpenStreetMap",
        control_scale=True
    )

    for s in mock_data.sensors:
        color = get_marker_color_hex(s["pm25"], threshold)
        norm_diff = get_pm25_norm_diff(s["pm25"])
        health_text = get_pm25_effect(s["pm25"])
        status_panel, status_health, _, _, _ = get_status_panel_info(s["pm25"], threshold)

        popup_html = (
            f"<div style='font-family:Segoe UI,Arial; font-size:12px; width:240px;'>"
            f"<b>{s['city']}</b> ({s['district']})<br>"
            f"PM2.5: <b>{s['pm25']} мкг/м³</b> ({norm_diff})<br>"
            f"Влияние: {health_text}<br>"
            f"CO₂: {s['co2']} ppm ({get_co2_norm_diff(s['co2'])}); {get_co2_effect(s['co2'])}<br>"
            f"Температура: {s['temp']} °C · Влажность: {s['humidity']}% ({get_hum_norm_text(s['humidity'])})<br>"
            f"Статус: <b>{status_panel}</b> — {status_health}"
            f"</div>"
        )

        folium.CircleMarker(
            location=[s["lat"], s["lon"]],
            radius=9,
            popup=folium.Popup(popup_html, max_width=280),
            tooltip=f"{s['city']}: PM2.5 = {s['pm25']} ({norm_diff})",
            color="#ffffff",
            weight=2,
            fill=True,
            fill_color=color,
            fill_opacity=0.9
        ).add_to(m)

    legend_html = f"""
    <div style="
        position: fixed; bottom: 20px; left: 20px; width: 210px;
        background-color: white; border: 1px solid #cbd5e1;
        border-radius: 10px; padding: 8px 12px;
        font-family: 'Segoe UI', Arial; font-size: 11px;
        z-index: 9999; box-shadow: 0 2px 8px rgba(0,0,0,0.15);
    ">
        <b>Качество воздуха (PM2.5)</b><br>
        <span style="color:#2ecc71; font-size:14px;">●</span> Чисто (&le; {threshold*0.7:.0f})<br>
        <span style="color:#f1c40f; font-size:14px;">●</span> Средне ({threshold*0.7:.0f}–{threshold:.0f})<br>
        <span style="color:#e74c3c; font-size:14px;">●</span> Загрязнено ({threshold:.0f}–{threshold*1.3:.0f})<br>
        <span style="color:#8e44ad; font-size:14px;">●</span> Очень грязно (&gt; {threshold*1.3:.0f})<br>
        <hr style="margin:5px 0;">
        <small>Норма PM2.5: {NORM_PM25:.0f} мкг/м³<br>Ваш порог: {threshold} мкг/м³</small>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    title_html = """
    <div style="
        position: fixed; top: 12px; left: 50%; transform: translateX(-50%);
        background: rgba(255,255,255,0.92);
        padding: 6px 16px; border-radius: 10px;
        font-family: 'Segoe UI', Arial; font-size: 14px; font-weight: 600;
        color: #0f172a; z-index: 9999; box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    ">
        AirWatch AI — Карта качества воздуха в России
    </div>
    """
    m.get_root().html.add_child(folium.Element(title_html))

    hide_attribution_css = """
    <style>
        .leaflet-control-attribution {
            display: none !important;
        }
    </style>
    """
    m.get_root().html.add_child(folium.Element(hide_attribution_css))

    m.save(file_path)
    return True
