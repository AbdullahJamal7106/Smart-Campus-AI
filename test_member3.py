# test_search_nav.py - tests for the Search & Navigation module (output for the report)
# Run from the project folder: python test_search_nav.py

from modules.search_nav import (
    CAMPUS_COORDINATES, HEURISTIC_SCALE, UNWEIGHTED_CAMPUS_GRAPH, WEIGHTED_CAMPUS_GRAPH,
    a_star_search, bidirectional_search, breadth_first_search, calculate_path_cost,
    compare_all_algorithms, depth_first_search, depth_limited_search, find_route,
    get_all_locations, get_graph_summary, get_straight_line_distance, get_walking_cost,
    greedy_best_first_search, heuristic_estimate, is_heuristic_available, iterative_deepening_search,
    normalize_location_name, print_comparison_table, print_search_result,
    recursive_best_first_search, uniform_cost_search,
)


def print_title(title):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


# Every (source, destination) pair with different locations: 13 x 12 = 156
def all_location_pairs():
    return [(source, destination) for source in get_all_locations()
            for destination in get_all_locations() if source != destination]


def count_pairs(condition):
    return sum(1 for source, destination in all_location_pairs() if condition(source, destination))


def test_campus_graph():
    print_title("TEST 1 - Campus Graph")

    summary = get_graph_summary()
    print(f"Total locations : {summary['total_locations']}")
    print(f"Total roads     : {summary['total_roads']}")
    print(f"Most connected  : {summary['most_connected_location']} ({summary['most_connected_road_count']} roads)")

    print("\nWeighted neighbors of Main_Gate  :", WEIGHTED_CAMPUS_GRAPH["Main_Gate"])
    print("Unweighted neighbors of Main_Gate:", UNWEIGHTED_CAMPUS_GRAPH["Main_Gate"])

    print("\nName normalization:")
    for typed_name in ["ai lab", " main-gate ", "SCIENCE BLOCK"]:
        print(f"  '{typed_name}' -> {normalize_location_name(typed_name)[0]}")

    print("\nPath cost Main_Gate -> Bus_Stop -> Medical_Center:",
          calculate_path_cost(["Main_Gate", "Bus_Stop", "Medical_Center"]))
    print("Straight-line distance Main_Gate -> AI_Lab:", round(get_straight_line_distance("Main_Gate", "AI_Lab"), 2))

    print("\nInvalid input handling:")
    for raw_name in ["", "Mars"]:
        _, error = normalize_location_name(raw_name)
        print(f"  {raw_name!r} -> {error}")
    print(f"  Direct road Main_Gate -> AI_Lab -> {get_walking_cost('Main_Gate', 'AI_Lab')} (no road)")


def test_bfs_and_ucs():
    print_title("TEST 2 - BFS vs UCS")

    for source, destination in [("Exam_Hall", "Hostel"), ("Admin_Block", "Cafeteria")]:
        print_search_result(breadth_first_search(source, destination))
        print_search_result(uniform_cost_search(source, destination))

    print("\nOn all 156 routes:")
    print(f"  UCS cheaper than BFS : {count_pairs(lambda s, d: uniform_cost_search(s, d)['total_cost'] < breadth_first_search(s, d)['total_cost'])}/156")


def test_a_star_and_policy():
    print_title("TEST 3 - A* Heuristic and Search Policy")

    admissible = all(heuristic_estimate(s, d) <= uniform_cost_search(s, d)["total_cost"] + 1e-9
                     for s, d in all_location_pairs())
    print(f"Heuristic scale factor : {HEURISTIC_SCALE:.4f}")
    print(f"Heuristic admissible   : {admissible}")

    print("\nOn all 156 routes:")
    print(f"  A* same cost as UCS      : {count_pairs(lambda s, d: a_star_search(s, d)['total_cost'] == uniform_cost_search(s, d)['total_cost'])}/156")
    ucs_checked = sum(uniform_cost_search(s, d)["nodes_explored"] for s, d in all_location_pairs())
    a_star_checked = sum(a_star_search(s, d)["nodes_explored"] for s, d in all_location_pairs())
    print(f"  Locations checked by UCS : {ucs_checked}")
    print(f"  Locations checked by A*  : {a_star_checked} ({(1 - a_star_checked / ucs_checked):.0%} fewer)")

    print(f"\nHeuristic available (auto-detected): {is_heuristic_available()}")
    print("Policy selector on Exam_Hall -> Hostel:")
    for preference, heuristic_available, label in [("shortest_walk", None, "auto"),
                                                   ("fewest_roads", None, "auto"),
                                                   ("shortest_walk", False, "simulated missing")]:
        result = find_route("Exam_Hall", "Hostel", preference, heuristic_available)
        print(f"  {preference:<14} heuristic={label:<18} -> {result['algorithm']:<4} cost={result['total_cost']}")

    print("\nInvalid input handling:")
    print(f"  route_preference='flying' -> {find_route('Library', 'AI_Lab', 'flying')['error']}")


def test_dfs_dls_ids():
    print_title("TEST 4 - DFS, DLS, IDS")

    print_search_result(depth_first_search("Main_Gate", "AI_Lab"))
    print_search_result(depth_limited_search("Main_Gate", "AI_Lab", depth_limit=2))
    print_search_result(depth_limited_search("Main_Gate", "AI_Lab", depth_limit=3))
    print_search_result(iterative_deepening_search("Main_Gate", "AI_Lab"))

    print("\nOn all 156 routes:")
    print(f"  DFS longer than BFS : {count_pairs(lambda s, d: depth_first_search(s, d)['hops'] > breadth_first_search(s, d)['hops'])}/156")
    print(f"  IDS same as BFS     : {count_pairs(lambda s, d: iterative_deepening_search(s, d)['hops'] == breadth_first_search(s, d)['hops'])}/156")

    print("\nInvalid input handling:")
    print(f"  depth_limit=-1 -> {depth_limited_search('Library', 'AI_Lab', -1)['error']}")


def test_bidirectional_greedy_rbfs():
    print_title("TEST 5 - Bidirectional, Greedy, RBFS")

    print_search_result(bidirectional_search("Library", "Main_Gate"))
    print_search_result(greedy_best_first_search("Library", "Main_Gate"))
    print_search_result(recursive_best_first_search("Library", "Main_Gate"))

    print("\nOn all 156 routes:")
    print(f"  Bidirectional same roads as BFS : {count_pairs(lambda s, d: bidirectional_search(s, d)['hops'] == breadth_first_search(s, d)['hops'])}/156")
    print(f"  Greedy costlier than UCS        : {count_pairs(lambda s, d: greedy_best_first_search(s, d)['total_cost'] > uniform_cost_search(s, d)['total_cost'])}/156")
    print(f"  RBFS same cost as UCS           : {count_pairs(lambda s, d: recursive_best_first_search(s, d)['total_cost'] == uniform_cost_search(s, d)['total_cost'])}/156")


def test_directions_and_comparison():
    print_title("TEST 6 - Walking Directions and Algorithm Comparison")

    route = find_route("Library", "Main_Gate")
    print(f"Directions for {route['source']} -> {route['destination']} ({route['algorithm']}):")
    for line in route["directions"]:
        print(f"  {line}")

    for source, destination in [("Main_Gate", "AI_Lab"), ("Library", "Main_Gate")]:
        print(f"\nComparison: {source} -> {destination} (DLS depth limit 3)")
        comparison_rows, _ = compare_all_algorithms(source, destination)
        print_comparison_table(comparison_rows)


if __name__ == "__main__":
    print(f"Testing on {len(CAMPUS_COORDINATES)} locations and {len(all_location_pairs())} routes")
    test_campus_graph()
    test_bfs_and_ucs()
    test_a_star_and_policy()
    test_dfs_dls_ids()
    test_bidirectional_greedy_rbfs()
    test_directions_and_comparison()
    print("\nAll tests completed.")