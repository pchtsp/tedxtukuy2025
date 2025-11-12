# tsp_peru_pulp.py
import pulp
from pytups import SuperDict
from ortools.sat.python import cp_model
from ortools.constraint_solver import pywrapcp
from collections import defaultdict
from scripts.data import Instance, Route, Location


def solve_mip(instance: Instance):
    dist = instance.dist
    cities = instance.cities
    nodes = cities.keys_tl()
    N = len(nodes)
    # --- 3) Modelo PuLP (MTZ formulation) ---
    prob = pulp.LpProblem("TSP_Peru_Capitals", pulp.LpMinimize)

    # variables x[i,j] binarias: 1 si vamos de i a j
    arco: SuperDict[tuple[str, str], pulp.LpVariable] = pulp.LpVariable.dicts(
        "arco", dist.keys_tl(), lowBound=0, upBound=1, cat=pulp.LpInteger
    )
    arco = SuperDict(arco)
    # for i, j in zip(solution, solution[1:]):
    #     prob += arco[i, j] == 1
    # variables continuas u[i] para MTZ (ordenamiento), rango 0..N-1
    orden = pulp.LpVariable.dicts(
        "orden", nodes, lowBound=0, upBound=N, cat=pulp.LpContinuous
    )
    orden = SuperDict(orden)
    # Objetivo: minimizar distancia total
    prob += pulp.lpSum(dist[i, j].distance * arco[i, j] for i, j in dist)

    # Restricciones de grado: exactamente 1 salida y 1 entrada por nodo
    for i in nodes:
        prob += pulp.lpSum(arco[i, j] for j in nodes if j != i) == 1, f"out_{i}"
        prob += pulp.lpSum(arco[j, i] for j in nodes if j != i) == 1, f"in_{i}"

    # MTZ subtour elimination:
    # para todas i != j: u[i] - u[j] + N*x[i][j] <= N-1
    # fijamos u de un nodo (por ejemplo primer nodo) a 0 para estabilidad (opcional)
    first = nodes[0]
    prob += orden[first] == 0, "u_first_zero"

    for i, j in dist:
        if j == first:
            continue
        # j needs to be bigger than i if there's an arc
        # prob += orden[j] - orden[i] >= 1 - N * (1 - arco[i, j]), f"mtz_{i}_{j}"
        prob += orden[i] - orden[j] + 1 <= (N - 1) * (1 - arco[i, j]), f"mtz_{i}_{j}"

    # Resolver
    prob.solve(pulp.PULP_CBC_CMD(msg=True))
    print(arco.vapply(pulp.value).vfilter(lambda v: v > 0))
    print(orden.vapply(pulp.value))

    # # --- 4) Recuperar la ruta ---
    # construir diccionario de sucesores
    succ = (
        arco.vapply(pulp.value)
        .vfilter(lambda v: v == 1)
        .keys_tl()
        .to_dict(is_list=False)
    )
    cur = first
    tour = [first]
    while True:
        cur = succ[cur]
        tour.append(cur)
        if cur == first:
            break

    # calcular distancia total
    total_km = sum(dist[(a, b)].distance for a, b in zip(tour, tour[1:]))
    # salida
    print("Ruta encontrada (orden):")
    for i, t in enumerate(tour, 1):
        print(f"{i}. {t}")
    print(f"\nDistancia total (km): {total_km:.1f}")


def tsp_cpsat(instance: Instance):
    dist = instance.dist
    cities = instance.cities
    nodes = cities.keys_tl()
    prob = cp_model.CpModel()
    dist_pos = SuperDict()
    for pos, key in enumerate(nodes):
        for pos2, key2 in enumerate(nodes):
            if pos != pos2:
                dist_pos[pos, pos2] = dist[key, key2].distance

    arco = dist_pos.kvapply(lambda k, v: prob.NewBoolVar(f"arco_{k}"))
    my_arcs = arco.kvapply(lambda k, v: (*k, v)).values_tl()
    prob.AddCircuit(my_arcs)
    prob.minimize(cp_model.LinearExpr.sum((arco * dist_pos).values_tl()))
    solver = cp_model.CpSolver()
    solver.parameters.log_search_progress = True
    solver.Solve(prob)
    succ = (
        arco.vapply(solver.Value)
        .vfilter(lambda v: v == 1)
        .keys_tl()
        .to_dict(is_list=False)
    )
    first = 0
    cur = first
    tour = [nodes[first]]
    while True:
        cur = succ[cur]
        tour.append(nodes[cur])
        if cur == first:
            break

    # calcular distancia total
    total_km = sum(dist[a, b].distance for a, b in zip(tour, tour[1:]))
    # salida
    print("Ruta encontrada (orden):")
    for i, t in enumerate(tour, 1):
        print(f"{i}. {t}")
    print(f"\nDistancia total (km): {total_km:.1f}")
    return tour


def vrp_ortools(instance: Instance) -> SuperDict[int, Route]:
    dist = instance.dist
    cities = instance.cities
    parameters = instance.parameters
    nodes = cities.keys_tl()
    weights = [cities[node].weight for node in nodes]
    num_veh = parameters.num_vehicles
    depot = nodes.index(parameters.depot)
    depots = [depot] * num_veh
    manager = pywrapcp.RoutingIndexManager(len(nodes), num_veh, depots, depots)
    routing_parameters = pywrapcp.DefaultRoutingModelParameters()
    routing = pywrapcp.RoutingModel(manager, routing_parameters)
    # MAX DRIVEN DISTANCE PER DRIVER

    # Add Kilometer constraint.
    # this controls the number of kilometers to drive
    weight_callback_index = routing.RegisterUnaryTransitVector(weights)
    W_DIMENSION_NAME = "WEIGHTS"
    routing.AddDimensionWithVehicleCapacity(
        weight_callback_index,
        0,  # null capacity slack
        [parameters.capacity] * num_veh,  # drivers max kilometers to drive
        True,  # start cumul to zero
        W_DIMENSION_NAME,
    )

    # TIME WINDOWS AND DRIVER AVAILABILITY
    cost_matrix = [
        [dist[c1, c2].distance if c2 != c1 else 0 for c2 in nodes] for c1 in nodes
    ]
    cost_callback_index = routing.RegisterTransitMatrix(cost_matrix)
    routing.SetArcCostEvaluatorOfAllVehicles(cost_callback_index)
    search_parameters = pywrapcp.DefaultRoutingSearchParameters()

    search_parameters.time_limit.seconds = 20
    search_parameters.log_search = True

    solution = routing.SolveWithParameters(search_parameters)
    print(f"Objective: {solution.ObjectiveValue()}")
    cap_dimension = routing.GetDimensionOrDie(W_DIMENSION_NAME)

    result = defaultdict(Route)
    for rout_id in range(num_veh):
        if not routing.IsVehicleUsed(solution, rout_id):
            print(f"Driver {rout_id} was not used")
            continue
        index = routing.Start(rout_id)
        plan_output = f"Route for driver {rout_id}:\n"
        while not routing.IsEnd(index):
            node = manager.IndexToNode(index)
            index = solution.Value(routing.NextVar(index))
            result[rout_id].locations.append(Location(location=nodes[node]))
        cap_var = cap_dimension.CumulVar(index)
        node = manager.IndexToNode(index)
        result[rout_id].locations.append(Location(location=nodes[node]))
        plan_output += f"Weight of the route: {solution.Min(cap_var)}km\n"
    return SuperDict(result)
