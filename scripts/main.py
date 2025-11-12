from scripts.model import vrp_ortools, tsp_cpsat
from scripts.data import get_data, Parameters, Instance, city_weights, Route, Location
from scripts.map import make_map
from pytups import SuperDict, TupList


def scenario0(instance: Instance):
    # we solve a simple TSP
    tour = tsp_cpsat(instance)
    tour_f = TupList(Location(location=n) for n in tour)
    route = SuperDict({1: Route(locations=tour_f)})
    return route


def scenario1(instance: Instance):
    # we solve a VRP with capacity 10, weights=1 and depot=Lima
    instance.parameters = Parameters(capacity=10, num_vehicles=4, depot="Lima")
    for city in instance.cities.values():
        city.weight = 1
    return vrp_ortools(instance)


def scenario2(instance: Instance):
    # we solve a VRP with capacity 10, weights=1 and depot=Trujillo
    instance.parameters = Parameters(capacity=10, num_vehicles=4, depot="Trujillo")
    for city in instance.cities.values():
        city.weight = 1

    return vrp_ortools(instance)


def scenario3(instance: Instance):
    # we solve a VRP with capacity 20, specific weights and depot=Lima
    instance.parameters = Parameters(capacity=20, num_vehicles=4, depot="Lima")
    for city in instance.cities.values():
        if city.city == instance.parameters.depot:
            city.weight = 0
        else:
            city.weight = city_weights[city.city]
    return vrp_ortools(instance)


def scenario4(instance: Instance):
    # we solve a VRP with capacity 20, specific weights and depot=Cusco
    instance.parameters = Parameters(capacity=20, num_vehicles=4, depot="Cusco")
    for city in instance.cities.values():
        if city.city == instance.parameters.depot:
            city.weight = 0
        else:
            city.weight = city_weights[city.city]
    return vrp_ortools(instance)


# def route_distance(route, instance):


if __name__ == "__main__":
    instance = get_data()
    # scenarios = [scenario5]
    scenarios = [scenario0, scenario1, scenario2, scenario3, scenario4]
    for i, my_func in enumerate(scenarios):
        name = f"solucion_enunciado_{i}"
        route = my_func(instance)
        m = make_map(
            route,
            instance.cities,
            map_name=f"{name}.html",
        )
        print(f"**Enunciado {i}**:")
        for r in route.values():
            print([loc.location for loc in r.locations])
