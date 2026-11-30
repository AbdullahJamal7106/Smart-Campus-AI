# search_nav.py - Member 3: Search & Navigation Module

import math
import heapq
from collections import deque


# ---------------- Campus Map Data ----------------

# location -> (x, y)
CAMPUS_COORDINATES = {
    "Main_Gate":        (0, 4),
    "Parking":          (2, 4),
    "Admin_Block":      (3, 5),
    "Student_Services": (6, 5),
    "Exam_Hall":        (8, 5),
    "Seminar_Room":     (10, 4),
    "Library":          (6, 2),
    "AI_Lab":           (9, 2),
    "Science_Block":    (7, 1),
    "Cafeteria":        (4, 1),
    "Bus_Stop":         (0, 1),
    "Medical_Center":   (1, 1),
    "Hostel":           (2, 0),
}

# (location_a, location_b, walking_cost)
CAMPUS_CONNECTIONS = [
    ("Main_Gate",        "Admin_Block",      4),
    ("Main_Gate",        "Parking",          2),
    ("Main_Gate",        "Bus_Stop",         1),
    ("Main_Gate",        "Hostel",           5),
    ("Admin_Block",      "Student_Services", 1),
    ("Admin_Block",      "Exam_Hall",        2),
    ("Student_Services", "Library",          2),
    ("Exam_Hall",        "Seminar_Room",     1),
    ("Exam_Hall",        "Science_Block",    3),
    ("Seminar_Room",     "Science_Block",    2),
    ("Parking",          "Bus_Stop",         2),
    ("Parking",          "Science_Block",    3),
    ("Library",          "AI_Lab",           3),
    ("Library",          "Cafeteria",        2),
    ("AI_Lab",           "Science_Block",    1),
    ("Cafeteria",        "Science_Block",    3),
    ("Cafeteria",        "Hostel",           2),
    ("Bus_Stop",         "Medical_Center",   2),
    ("Medical_Center",   "Hostel",           3),
]


# ---------------- Graph Building ----------------

# Returns an error message if the map data is wrong, otherwise None
def validate_graph_structure(coordinates, connections):
    seen_roads = set()

    for connection in connections:
        if len(connection) != 3:
            return f"Connection {connection} must have 3 values."

        location_a, location_b, walking_cost = connection

        if location_a not in coordinates or location_b not in coordinates:
            return f"Road {location_a}-{location_b} uses an unknown location."
        if location_a == location_b:
            return f"'{location_a}' cannot connect to itself."
        if not isinstance(walking_cost, (int, float)) or walking_cost <= 0:
            return f"Road {location_a}-{location_b} has invalid cost '{walking_cost}'."

        road_key = frozenset((location_a, location_b))
        if road_key in seen_roads:
            return f"Road {location_a}-{location_b} is listed twice."
        seen_roads.add(road_key)

    return None


# {location: {neighbor: cost}}
def build_weighted_graph(coordinates=CAMPUS_COORDINATES, connections=CAMPUS_CONNECTIONS):
    weighted_graph = {location: {} for location in coordinates}
    for location_a, location_b, walking_cost in connections:
        weighted_graph[location_a][location_b] = walking_cost
        weighted_graph[location_b][location_a] = walking_cost

    return weighted_graph


# {location: [neighbors]}, sorted so BFS/DFS output is consistent
def build_unweighted_graph(coordinates=CAMPUS_COORDINATES, connections=CAMPUS_CONNECTIONS):
    unweighted_graph = {location: [] for location in coordinates}
    for location_a, location_b, _ in connections:
        unweighted_graph[location_a].append(location_b)
        unweighted_graph[location_b].append(location_a)

    for location in unweighted_graph:
        unweighted_graph[location].sort()

    return unweighted_graph


GRAPH_ERROR = validate_graph_structure(CAMPUS_COORDINATES, CAMPUS_CONNECTIONS)
if GRAPH_ERROR:
    print(f"Warning - campus map data problem: {GRAPH_ERROR}")

WEIGHTED_CAMPUS_GRAPH = build_weighted_graph()
UNWEIGHTED_CAMPUS_GRAPH = build_unweighted_graph()


# ---------------- Location Helpers ----------------

def get_all_locations():
    return sorted(CAMPUS_COORDINATES.keys())


# Validation functions return (value, error_message); error_message is None when input is valid

# "ai lab" -> ("AI_Lab", None)
def normalize_location_name(raw_location_name):
    if not isinstance(raw_location_name, str) or raw_location_name.strip() == "":
        return None, "Location name cannot be empty."

    comparison_key = raw_location_name.strip().replace("-", "_").replace(" ", "_").lower()
    while "__" in comparison_key:
        comparison_key = comparison_key.replace("__", "_")

    for official_name in CAMPUS_COORDINATES:
        if official_name.lower() == comparison_key:
            return official_name, None

    return None, (f"'{raw_location_name}' is not a campus location. "
                  f"Valid locations: {', '.join(get_all_locations())}")


# Returns (source, destination, error_message)
def validate_route_request(raw_source, raw_destination):
    source, error = normalize_location_name(raw_source)
    if error:
        return None, None, f"Source: {error}"

    destination, error = normalize_location_name(raw_destination)
    if error:
        return None, None, f"Destination: {error}"

    if source == destination:
        return None, None, f"Source and destination are both '{source}'."

    return source, destination, None


# None if there is no direct road
def get_walking_cost(location_a, location_b):
    return WEIGHTED_CAMPUS_GRAPH.get(location_a, {}).get(location_b)


# None if the path is empty or uses a road that does not exist
def calculate_path_cost(path):
    if not path:
        return None

    total_cost = 0
    for step_index in range(len(path) - 1):
        road_cost = get_walking_cost(path[step_index], path[step_index + 1])
        if road_cost is None:
            return None
        total_cost += road_cost

    return total_cost


def get_straight_line_distance(location_a, location_b):
    x1, y1 = CAMPUS_COORDINATES[location_a]
    x2, y2 = CAMPUS_COORDINATES[location_b]

    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


def get_graph_summary():
    most_connected = max(UNWEIGHTED_CAMPUS_GRAPH, key=lambda loc: len(UNWEIGHTED_CAMPUS_GRAPH[loc]))

    return {
        "total_locations": len(CAMPUS_COORDINATES),
        "total_roads": len(CAMPUS_CONNECTIONS),
        "most_connected_location": most_connected,
        "most_connected_road_count": len(UNWEIGHTED_CAMPUS_GRAPH[most_connected]),
    }


# ---------------- Search Algorithms ----------------

def build_search_result(algorithm_name, source, destination, path, explored_order):
    path_found = path is not None

    return {
        "algorithm": algorithm_name,
        "source": source,
        "destination": destination,
        "path_found": path_found,
        "path": path if path_found else [],
        "hops": len(path) - 1 if path_found else None,
        "total_cost": calculate_path_cost(path) if path_found else None,
        "nodes_explored": len(explored_order),
        "explored_order": explored_order,
        "error": None,
    }


# Same shape as a normal result, used when the input was invalid
def build_error_result(algorithm_name, error_message):
    return {
        "algorithm": algorithm_name,
        "source": None,
        "destination": None,
        "path_found": False,
        "path": [],
        "hops": None,
        "total_cost": None,
        "nodes_explored": 0,
        "explored_order": [],
        "error": error_message,
    }


# BFS: fewest roads (unweighted)
def breadth_first_search(raw_source, raw_destination):
    source, destination, error = validate_route_request(raw_source, raw_destination)
    if error:
        return build_error_result("BFS", error)

    frontier = deque([source])
    parent_of = {source: None}
    explored_order = []

    while frontier:
        current_location = frontier.popleft()
        explored_order.append(current_location)

        for neighbor in UNWEIGHTED_CAMPUS_GRAPH[current_location]:
            if neighbor in parent_of:
                continue

            parent_of[neighbor] = current_location

            # Goal test on generation is safe for BFS
            if neighbor == destination:
                path = reconstruct_path(parent_of, destination)
                return build_search_result("BFS", source, destination, path, explored_order)

            frontier.append(neighbor)

    return build_search_result("BFS", source, destination, None, explored_order)


def reconstruct_path(parent_of, destination):
    path = []
    current_location = destination

    while current_location is not None:
        path.append(current_location)
        current_location = parent_of[current_location]

    path.reverse()
    return path


# UCS: cheapest path (weighted)
def uniform_cost_search(raw_source, raw_destination):
    source, destination, error = validate_route_request(raw_source, raw_destination)
    if error:
        return build_error_result("UCS", error)

    # (cost, tie_breaker, location)
    tie_breaker = 0
    frontier = [(0, tie_breaker, source)]
    best_cost_to = {source: 0}
    parent_of = {source: None}
    expanded = set()
    explored_order = []

    while frontier:
        current_cost, _, current_location = heapq.heappop(frontier)

        if current_location in expanded:
            continue
        expanded.add(current_location)
        explored_order.append(current_location)

        # Goal test on expansion guarantees the cheapest path
        if current_location == destination:
            path = reconstruct_path(parent_of, destination)
            return build_search_result("UCS", source, destination, path, explored_order)

        for neighbor, walking_cost in WEIGHTED_CAMPUS_GRAPH[current_location].items():
            new_cost = current_cost + walking_cost

            if neighbor not in expanded and new_cost < best_cost_to.get(neighbor, float("inf")):
                best_cost_to[neighbor] = new_cost
                parent_of[neighbor] = current_location
                tie_breaker += 1
                heapq.heappush(frontier, (new_cost, tie_breaker, neighbor))

    return build_search_result("UCS", source, destination, None, explored_order)


# ---------------- A* Heuristic ----------------

def has_valid_coordinates():
    for coordinate in CAMPUS_COORDINATES.values():
        if not isinstance(coordinate, tuple) or len(coordinate) != 2:
            return False
        if not all(isinstance(value, (int, float)) for value in coordinate):
            return False
    return True


# Plain Euclidean overestimates here (Admin_Block-Student_Services: distance 3, cost 1),
# so it is scaled by the smallest cost/distance ratio to stay admissible.
def calculate_heuristic_scale():
    if not has_valid_coordinates():
        return None

    ratios = []
    for location_a, location_b, walking_cost in CAMPUS_CONNECTIONS:
        distance = get_straight_line_distance(location_a, location_b)
        if distance > 0:
            ratios.append(walking_cost / distance)

    if not ratios:
        return None
    return min(ratios)


HEURISTIC_SCALE = calculate_heuristic_scale()


# Falls back to 0 (behaves like UCS) if no heuristic can be built
def heuristic_estimate(location, destination):
    if HEURISTIC_SCALE is None:
        return 0
    return HEURISTIC_SCALE * get_straight_line_distance(location, destination)


# A*: cheapest path using f = g + h
def a_star_search(raw_source, raw_destination):
    source, destination, error = validate_route_request(raw_source, raw_destination)
    if error:
        return build_error_result("A*", error)

    tie_breaker = 0
    frontier = [(heuristic_estimate(source, destination), tie_breaker, 0, source)]
    best_cost_to = {source: 0}
    parent_of = {source: None}
    expanded = set()
    explored_order = []

    while frontier:
        _, _, current_cost, current_location = heapq.heappop(frontier)

        if current_location in expanded:
            continue
        expanded.add(current_location)
        explored_order.append(current_location)

        if current_location == destination:
            path = reconstruct_path(parent_of, destination)
            return build_search_result("A*", source, destination, path, explored_order)

        for neighbor, walking_cost in WEIGHTED_CAMPUS_GRAPH[current_location].items():
            new_cost = current_cost + walking_cost

            if neighbor not in expanded and new_cost < best_cost_to.get(neighbor, float("inf")):
                best_cost_to[neighbor] = new_cost
                parent_of[neighbor] = current_location
                f_score = new_cost + heuristic_estimate(neighbor, destination)
                tie_breaker += 1
                heapq.heappush(frontier, (f_score, tie_breaker, new_cost, neighbor))

    return build_search_result("A*", source, destination, None, explored_order)


# ---------------- Search Policy ----------------

ROUTE_PREFERENCES = ("shortest_walk", "fewest_roads")


def is_heuristic_available():
    return has_valid_coordinates() and HEURISTIC_SCALE is not None


# fewest_roads -> BFS, shortest_walk -> A* (UCS if coordinates are missing)
# Returns (algorithm_name, search_function, reason, error_message)
def select_search_algorithm(route_preference="shortest_walk", heuristic_available=None):
    if not isinstance(route_preference, str) or route_preference.strip().lower() not in ROUTE_PREFERENCES:
        return None, None, None, f"Unknown route preference '{route_preference}'. Use 'shortest_walk' or 'fewest_roads'."

    route_preference = route_preference.strip().lower()
    if heuristic_available is None:
        heuristic_available = is_heuristic_available()

    if route_preference == "fewest_roads":
        return "BFS", breadth_first_search, "Fewest roads requested, so BFS is used on the unweighted graph.", None

    if heuristic_available:
        return "A*", a_star_search, "Shortest walk requested and coordinates are available, so A* finds the cheapest path efficiently.", None
    return "UCS", uniform_cost_search, "Shortest walk requested but coordinates are missing, so UCS is used as the fallback.", None


# Main entry point used by other modules
def find_route(raw_source, raw_destination, route_preference="shortest_walk", heuristic_available=None):
    _, search_function, reason, error = select_search_algorithm(route_preference, heuristic_available)
    if error:
        return build_error_result("Auto", error)

    result = search_function(raw_source, raw_destination)
    if result["error"]:
        return result

    result["policy_reason"] = reason
    result["directions"] = generate_walking_directions(result["path"])
    return result


# ---------------- Demo Algorithms ----------------

# DFS: goes deep first, not optimal
def depth_first_search(raw_source, raw_destination):
    source, destination, error = validate_route_request(raw_source, raw_destination)
    if error:
        return build_error_result("DFS", error)

    stack = [source]
    parent_of = {source: None}
    visited = set()
    explored_order = []

    while stack:
        current_location = stack.pop()
        if current_location in visited:
            continue
        visited.add(current_location)
        explored_order.append(current_location)

        if current_location == destination:
            path = reconstruct_path(parent_of, destination)
            return build_search_result("DFS", source, destination, path, explored_order)

        for neighbor in reversed(UNWEIGHTED_CAMPUS_GRAPH[current_location]):
            if neighbor not in visited:
                parent_of[neighbor] = current_location
                stack.append(neighbor)

    return build_search_result("DFS", source, destination, None, explored_order)


def _recursive_depth_limited(current_location, destination, depth_left, current_path, explored_order):
    explored_order.append(current_location)

    if current_location == destination:
        return list(current_path), False

    if depth_left == 0:
        return None, True

    cutoff_reached = False
    for neighbor in UNWEIGHTED_CAMPUS_GRAPH[current_location]:
        # Skip locations already on the path to avoid loops
        if neighbor in current_path:
            continue

        current_path.append(neighbor)
        found_path, child_cutoff = _recursive_depth_limited(
            neighbor, destination, depth_left - 1, current_path, explored_order)
        current_path.pop()

        if found_path is not None:
            return found_path, False
        cutoff_reached = cutoff_reached or child_cutoff

    return None, cutoff_reached


def validate_depth_limit(depth_limit):
    if isinstance(depth_limit, bool) or not isinstance(depth_limit, int) or depth_limit < 0:
        return None, "Depth limit must be a whole number 0 or greater."
    return depth_limit, None


# DLS: DFS with a depth limit
def depth_limited_search(raw_source, raw_destination, depth_limit=3):
    source, destination, error = validate_route_request(raw_source, raw_destination)
    if error:
        return build_error_result("DLS", error)

    depth_limit, error = validate_depth_limit(depth_limit)
    if error:
        return build_error_result("DLS", error)

    explored_order = []
    path, cutoff_reached = _recursive_depth_limited(source, destination, depth_limit, [source], explored_order)

    result = build_search_result("DLS", source, destination, path, explored_order)
    result["depth_limit"] = depth_limit
    result["cutoff_reached"] = cutoff_reached
    return result


# IDS: DLS with limit 0, 1, 2, ... until found
def iterative_deepening_search(raw_source, raw_destination):
    source, destination, error = validate_route_request(raw_source, raw_destination)
    if error:
        return build_error_result("IDS", error)

    max_depth = len(CAMPUS_COORDINATES) - 1
    explored_order = []

    for depth_limit in range(max_depth + 1):
        path, cutoff_reached = _recursive_depth_limited(source, destination, depth_limit, [source], explored_order)

        if path is not None:
            result = build_search_result("IDS", source, destination, path, explored_order)
            result["depth_found"] = depth_limit
            return result
        if not cutoff_reached:
            break

    return build_search_result("IDS", source, destination, None, explored_order)


def _expand_bidirectional_layer(frontier, own_parent, own_depth, other_parent, explored_order):
    meeting_points = []

    for _ in range(len(frontier)):
        current_location = frontier.popleft()
        explored_order.append(current_location)

        for neighbor in UNWEIGHTED_CAMPUS_GRAPH[current_location]:
            if neighbor in own_parent:
                continue
            own_parent[neighbor] = current_location
            own_depth[neighbor] = own_depth[current_location] + 1
            frontier.append(neighbor)

            if neighbor in other_parent:
                meeting_points.append(neighbor)

    return meeting_points


# Bidirectional: BFS from both ends until they meet
def bidirectional_search(raw_source, raw_destination):
    source, destination, error = validate_route_request(raw_source, raw_destination)
    if error:
        return build_error_result("Bidirectional", error)

    forward_frontier, backward_frontier = deque([source]), deque([destination])
    forward_parent, backward_parent = {source: None}, {destination: None}
    forward_depth, backward_depth = {source: 0}, {destination: 0}
    explored_order = []

    while forward_frontier and backward_frontier:
        meeting_points = _expand_bidirectional_layer(
            forward_frontier, forward_parent, forward_depth, backward_parent, explored_order)

        if not meeting_points:
            meeting_points = _expand_bidirectional_layer(
                backward_frontier, backward_parent, backward_depth, forward_parent, explored_order)

        if meeting_points:
            # Keep the shortest path if several meetings happen in one layer
            best_meeting = min(meeting_points, key=lambda loc: forward_depth[loc] + backward_depth[loc])

            path = reconstruct_path(forward_parent, best_meeting)
            current_location = backward_parent[best_meeting]
            while current_location is not None:
                path.append(current_location)
                current_location = backward_parent[current_location]

            result = build_search_result("Bidirectional", source, destination, path, explored_order)
            result["meeting_point"] = best_meeting
            return result

    return build_search_result("Bidirectional", source, destination, None, explored_order)


# Greedy: uses only h, fast but not optimal
def greedy_best_first_search(raw_source, raw_destination):
    source, destination, error = validate_route_request(raw_source, raw_destination)
    if error:
        return build_error_result("Greedy", error)

    tie_breaker = 0
    frontier = [(heuristic_estimate(source, destination), tie_breaker, source)]
    parent_of = {source: None}
    visited = set()
    explored_order = []

    while frontier:
        _, _, current_location = heapq.heappop(frontier)
        if current_location in visited:
            continue
        visited.add(current_location)
        explored_order.append(current_location)

        if current_location == destination:
            path = reconstruct_path(parent_of, destination)
            return build_search_result("Greedy", source, destination, path, explored_order)

        for neighbor in WEIGHTED_CAMPUS_GRAPH[current_location]:
            if neighbor not in visited and neighbor not in parent_of:
                parent_of[neighbor] = current_location
                tie_breaker += 1
                heapq.heappush(frontier, (heuristic_estimate(neighbor, destination), tie_breaker, neighbor))

    return build_search_result("Greedy", source, destination, None, explored_order)


def _recursive_best_first(current_location, destination, path_cost, node_f, f_limit, current_path, explored_order):
    explored_order.append(current_location)

    if current_location == destination:
        return list(current_path), node_f

    # [f, g, location]; f never drops below the parent's f
    successors = []
    for neighbor, walking_cost in WEIGHTED_CAMPUS_GRAPH[current_location].items():
        if neighbor in current_path:
            continue
        new_cost = path_cost + walking_cost
        successors.append([max(new_cost + heuristic_estimate(neighbor, destination), node_f), new_cost, neighbor])

    if not successors:
        return None, float("inf")

    while True:
        successors.sort(key=lambda item: (item[0], item[2]))
        best = successors[0]

        if best[0] > f_limit:
            return None, best[0]

        alternative_f = successors[1][0] if len(successors) > 1 else float("inf")

        current_path.append(best[2])
        found_path, best[0] = _recursive_best_first(
            best[2], destination, best[1], best[0], min(f_limit, alternative_f), current_path, explored_order)
        current_path.pop()

        if found_path is not None:
            return found_path, best[0]


# RBFS: optimal like A*, uses less memory
def recursive_best_first_search(raw_source, raw_destination):
    source, destination, error = validate_route_request(raw_source, raw_destination)
    if error:
        return build_error_result("RBFS", error)

    explored_order = []
    path, _ = _recursive_best_first(
        source, destination, 0, heuristic_estimate(source, destination), float("inf"), [source], explored_order)

    return build_search_result("RBFS", source, destination, path, explored_order)


# ---------------- Directions and Comparison ----------------
def get_compass_direction(location_a, location_b):
    x1, y1 = CAMPUS_COORDINATES[location_a]
    x2, y2 = CAMPUS_COORDINATES[location_b]

    angle = math.degrees(math.atan2(y2 - y1, x2 - x1)) % 360
    compass_points = ["east", "north-east", "north", "north-west", "west", "south-west", "south", "south-east"]
    return compass_points[round(angle / 45) % 8]


def generate_walking_directions(path):
    if not path:
        return []
    if len(path) == 1:
        return [f"You are already at {path[0]}."]

    directions = [f"Start at {path[0]}."]
    for step_number in range(1, len(path)):
        previous_location, next_location = path[step_number - 1], path[step_number]
        if is_heuristic_available():
            heading = f"Walk {get_compass_direction(previous_location, next_location)}"
        else:
            heading = "Walk"
        directions.append(
            f"Step {step_number}: {heading} from {previous_location} to {next_location} "
            f"(cost {get_walking_cost(previous_location, next_location)})."
        )

    directions.append(
        f"You have arrived at {path[-1]}. Total: {len(path) - 1} roads, walking cost {calculate_path_cost(path)}."
    )
    return directions


ALGORITHM_REGISTRY = {
    "BFS":           (breadth_first_search,          "Operational"),
    "A*":            (a_star_search,                 "Operational"),
    "UCS":           (uniform_cost_search,           "Operational"),
    "DFS":           (depth_first_search,            "Demo"),
    "DLS":           (depth_limited_search,          "Demo"),
    "IDS":           (iterative_deepening_search,    "Demo"),
    "Bidirectional": (bidirectional_search,          "Demo"),
    "Greedy":        (greedy_best_first_search,      "Demo"),
    "RBFS":          (recursive_best_first_search,   "Demo"),
}


# Runs all 9 algorithms; returns (rows for a terminal/UI table, error_message)
def compare_all_algorithms(raw_source, raw_destination, depth_limit=3):
    source, destination, error = validate_route_request(raw_source, raw_destination)
    if error:
        return [], error

    depth_limit, error = validate_depth_limit(depth_limit)
    if error:
        return [], error

    cheapest_cost = uniform_cost_search(source, destination)["total_cost"]
    fewest_roads = breadth_first_search(source, destination)["hops"]

    comparison_rows = []
    for algorithm_name, (search_function, category) in ALGORITHM_REGISTRY.items():
        if algorithm_name == "DLS":
            result = search_function(source, destination, depth_limit)
        else:
            result = search_function(source, destination)

        comparison_rows.append({
            "algorithm": algorithm_name,
            "category": category,
            "path_found": result["path_found"],
            "path": " -> ".join(result["path"]) if result["path_found"] else "No path found",
            "hops": result["hops"],
            "total_cost": result["total_cost"],
            "nodes_explored": result["nodes_explored"],
            "cheapest_path": result["path_found"] and result["total_cost"] == cheapest_cost,
            "fewest_roads": result["path_found"] and result["hops"] == fewest_roads,
        })

    return comparison_rows, None


def print_comparison_table(comparison_rows):
    print(f"\n  {'Algorithm':<14}{'Type':<13}{'Roads':>6}{'Cost':>6}{'Explored':>10}  {'Cheapest':<9}{'Fewest':<7}")
    print("  " + "-" * 65)

    for row in comparison_rows:
        roads = row["hops"] if row["path_found"] else "-"
        cost = row["total_cost"] if row["path_found"] else "-"
        print(f"  {row['algorithm']:<14}{row['category']:<13}{roads:>6}{cost:>6}{row['nodes_explored']:>10}  "
              f"{'Yes' if row['cheapest_path'] else 'No':<9}{'Yes' if row['fewest_roads'] else 'No':<7}")


# ---------------- Terminal Interface ----------------
def print_search_result(result):
    if result["error"]:
        print(f"\n  Error: {result['error']}")
        return

    print(f"\n[{result['algorithm']}] {result['source']} -> {result['destination']}")

    if not result["path_found"]:
        message = "  No path found."
        if result.get("cutoff_reached"):
            message += f" Depth limit {result['depth_limit']} was too small."
        print(message)
        print(f"  Nodes explored : {result['nodes_explored']}")
        return

    print(f"  Path           : {' -> '.join(result['path'])}")
    print(f"  Hops (roads)   : {result['hops']}")
    print(f"  Walking cost   : {result['total_cost']}")
    print(f"  Nodes explored : {result['nodes_explored']}")
    if "depth_limit" in result:
        print(f"  Depth limit    : {result['depth_limit']}")
    if "meeting_point" in result:
        print(f"  Meeting point  : {result['meeting_point']}")
    if "depth_found" in result:
        print(f"  Found at depth : {result['depth_found']}")
    if "policy_reason" in result:
        print(f"  Policy reason  : {result['policy_reason']}")
    if result.get("directions"):
        print("  Directions     :")
        for line in result["directions"]:
            print(f"    {line}")


EXIT_WORDS = {"exit", "quit", "q", "stop"}


# Asks again until validator returns no error; returns None if the user types an exit word
def ask_until_valid(prompt, validator):
    while True:
        answer = input(prompt).strip()
        if answer.lower() in EXIT_WORDS:
            return None

        value, error = validator(answer)
        if error is None:
            return value
        print(f"  Error: {error} (try again)")


def validate_menu_choice(answer, options, label):
    if answer == "":
        return None, f"Please enter your {label}."
    if answer not in options:
        return None, f"Invalid {label} '{answer}', choose one of: {', '.join(options)}."
    return answer, None


def validate_depth_input(answer):
    if not answer.isdigit():
        return None, "Depth limit must be a whole number 0 or greater."
    return int(answer), None


def validate_destination_input(source, answer):
    _, destination, error = validate_route_request(source, answer)
    return destination, error


# Handles one full route request; returns False when the user wants to stop
def run_single_route(algorithm_options):
    print("\nAlgorithms: " + "  ".join(
        f"{number}) {name}" for number, (name, _) in algorithm_options.items()))

    choice = ask_until_valid("Choose algorithm : ",
                             lambda answer: validate_menu_choice(answer, algorithm_options, "algorithm"))
    if choice is None:
        return False
    algorithm_name, search_function = algorithm_options[choice]

    source = ask_until_valid("Source           : ", normalize_location_name)
    if source is None:
        return False

    destination = ask_until_valid("Destination      : ", lambda answer: validate_destination_input(source, answer))
    if destination is None:
        return False

    if algorithm_name == "Compare all":
        comparison_rows, _ = search_function(source, destination)
        print_comparison_table(comparison_rows)

    elif algorithm_name == "Auto (policy)":
        preference = ask_until_valid("Route type (1 = shortest walk, 2 = fewest roads): ",
                                     lambda answer: validate_menu_choice(answer, ["1", "2"], "route type"))
        if preference is None:
            return False
        route_preference = "shortest_walk" if preference == "1" else "fewest_roads"
        print_search_result(search_function(source, destination, route_preference))

    elif algorithm_name == "DLS":
        depth_limit = ask_until_valid("Depth limit      : ", validate_depth_input)
        if depth_limit is None:
            return False
        print_search_result(search_function(source, destination, depth_limit))

    else:
        print_search_result(search_function(source, destination))

    again = ask_until_valid("\nTry another route? (y/n): ",
                            lambda answer: validate_menu_choice(answer.lower(), ["y", "n"], "answer"))
    return again == "y"


def interactive_test(algorithm_options):
    print("\nTry your own route. Type 'exit' at any prompt to stop.")
    print(f"Locations: {', '.join(get_all_locations())}")

    while run_single_route(algorithm_options):
        pass

    print("Interactive test ended.")


if __name__ == "__main__":
    interactive_test({
        "1": ("BFS", breadth_first_search),
        "2": ("UCS", uniform_cost_search),
        "3": ("A*", a_star_search),
        "4": ("DFS", depth_first_search),
        "5": ("DLS", depth_limited_search),
        "6": ("IDS", iterative_deepening_search),
        "7": ("Bidirectional", bidirectional_search),
        "8": ("Greedy", greedy_best_first_search),
        "9": ("RBFS", recursive_best_first_search),
        "10": ("Auto (policy)", find_route),
        "11": ("Compare all", compare_all_algorithms),
    })