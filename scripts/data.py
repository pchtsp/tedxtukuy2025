import math
from pytups import SuperDict
from dataclasses import dataclass, field


@dataclass
class City:
    city: str
    lat: float
    lon: float
    weight: int


@dataclass
class Dist:
    city1: str
    city2: str
    distance: int


@dataclass
class Parameters:
    capacity: int
    num_vehicles: int
    depot: str


@dataclass
class Location:
    location: str


@dataclass
class Route:
    locations: list[Location] = field(default_factory=list)


@dataclass
class Instance:
    parameters: Parameters
    dist: SuperDict[tuple[str, str], Dist]
    cities: SuperDict[str, City]


city_weights = {
    "Huaraz": 1,
    "Abancay": 3,
    "Arequipa": 1,
    "Ayacucho": 1,
    "Cajamarca": 1,
    # "Callao": 2,
    "Cusco": 4,
    "Huancavelica": 5,
    "Huánuco": 2,
    "Ica": 5,
    "Huancayo": 1,
    "Trujillo": 2,
    "Chiclayo": 2,
    "Huacho": 1,
    "Iquitos": 5,
    "Puerto Maldonado": 4,
    "Moquegua": 2,
    "Cerro de Pasco": 1,
    "Piura": 4,
    "Puno": 5,
    "Moyobamba": 3,
    "Tacna": 4,
    "Tumbes": 1,
    "Pucallpa": 4,
    "Chachapoyas": 4,
    "Lima": 4,
}


def get_data() -> Instance:
    # --- 1) Ciudades (nombre: (lat, lon) en grados) ---
    cities = {
        "Lima": (-12.06, -77.0375),
        "Chachapoyas": (-6.2170, -77.8500),
        "Huaraz": (-9.5261, -77.5288),
        "Abancay": (-13.6333, -72.8833),
        "Arequipa": (-16.4090, -71.5375),
        "Ayacucho": (-13.1587, -74.2236),
        "Cajamarca": (-7.1625, -78.5122),
        # "Callao": (-12.0560, -77.1336),
        "Cusco": (-13.5319, -71.9675),
        "Huancavelica": (-12.7828, -74.9770),
        "Huánuco": (-9.9278, -76.2422),
        "Ica": (-14.0678, -75.7288),
        "Huancayo": (-12.0656, -75.2040),
        "Trujillo": (-8.1120, -79.0288),
        "Chiclayo": (-6.7714, -79.8401),
        "Huacho": (-11.1075, -77.6056),
        "Iquitos": (-3.7437, -73.2516),
        "Puerto Maldonado": (-12.5970, -69.1896),
        "Moquegua": (-17.1938, -70.9356),
        "Cerro de Pasco": (-10.6904, -76.2520),
        "Piura": (-5.1945, -80.6328),
        "Puno": (-15.8402, -70.0219),
        "Moyobamba": (-6.0322, -76.9710),
        "Tacna": (-18.0114, -70.2464),
        "Tumbes": (-3.5669, -80.4515),
        "Pucallpa": (-8.3791, -74.5536),
    }

    # --- 2) Distancia haversine (km) ---
    def haversine_km(coord1, coord2):
        lat1, lon1 = coord1
        lat2, lon2 = coord2
        R = 6371.0  # radio medio Tierra en km
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = (
            math.sin(dphi / 2.0) ** 2
            + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

    # matriz de distancias
    dist = SuperDict()
    for i in cities:
        for j in cities:
            if i != j:
                dist[i, j] = Dist(i, j, round(haversine_km(cities[i], cities[j])))
    cities_2 = SuperDict(cities).kvapply(
        lambda k, v: City(city=k, lat=v[0], lon=v[1], weight=city_weights[k])
    )
    return Instance(
        Parameters(capacity=100, num_vehicles=10, depot="Huacho"), dist, cities_2
    )
