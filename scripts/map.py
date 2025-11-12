import folium
from folium.map import Popup
from matplotlib import colormaps
from matplotlib import colors
from pytups import SuperDict, TupList
from scripts.data import City, Route, Location


def make_map(
    plan: SuperDict[int, Route],
    locations: SuperDict[str, City],
    map_name: str = "map.html",
):
    some_location = locations.values_tl()[0]
    # Create the map and add the line
    m = get_map(some_location)
    all_colors = colormaps["Set3"].colors
    for i, my_route in enumerate(plan.values()):
        color = colors.rgb2hex(all_colors[i % len(all_colors)])
        add_route(my_route, m, locations, line_color=color)

    m.save(map_name)
    return m


def get_map(center: City, zoom=6):
    return folium.Map(
        location=[center.lat, center.lon],
        zoom_start=zoom,
        tiles="Cartodb Positron",
    )


def add_markers(stop: Location, m, locations: SuperDict[str, City], info=None):
    if info is None:
        info = f"""
        <div style="font-family: Arial, sans-serif; font-size: 14px;">
            <b>Location:</b> {stop.location}<br/>
            <b>Weight:</b> {locations[stop.location].weight}<br/>
        """
        info += "</div>"
    color = "black"
    popup = Popup(info, max_width=300)
    return folium.Marker(
        location=stop_to_coord(stop, locations),
        icon=folium.Icon(color=color, icon_color=color),
        popup=popup,
        tooltip=info,
    ).add_to(m)


def stop_to_coord(stop: Location, locations) -> tuple[float, float]:
    location = locations[stop.location]
    return location.lat, location.lon


def add_route(my_route: Route, m, locations, line_color="black"):
    # we add the nodes:
    # if start and end are the same, we need to combine the tooltip
    my_route_d = my_route.locations
    TupList(my_route_d).vapply(add_markers, m=m, locations=locations)

    # we add the arcs
    for stop1, stop2 in zip(my_route_d, my_route_d[1:]):
        # duration = stop2["arrival_int"] - stop1["arrival_int"]
        color = line_color
        # if stop2.get("handover_order") is None:
        #     # we're not driving
        #     color = "red"
        # info = f"Time: {duration} min<br/>"
        lat_lon1 = stop_to_coord(stop1, locations)
        lat_lon2 = stop_to_coord(stop2, locations)
        if lat_lon1 == lat_lon2:
            continue
        folium.PolyLine([lat_lon1, lat_lon2], color=color, weight=5).add_to(m)
        # draw_arrow(
        #     m, *lat_lon1, *lat_lon2, color=color, weight=5, text=info, tip=10, N=10
        # )
    return m
