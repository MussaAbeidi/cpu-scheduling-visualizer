import copy

from src.mock_data import get_mock_result

VALID_ALGORITHMS = ["FCFS", "SJF", "SRTF", "CFS", "RR", "Lottery"]

# running one scheduling algorithm after checking that the settings provided are valid
def run_single_algorithm(processes, algorithm, num_cores=1, quantum=2):
    if algorithm not in VALID_ALGORITHMS:
        raise ValueError(f"algorithm must be one of: {VALID_ALGORITHMS}")
    if num_cores < 1:
        raise ValueError("num_cores must be at least 1")
    if quantum < 1:
        raise ValueError("quantum must be at least 1")

    # deep copy so running one algorithm does not change the Process objects for the next one
    fresh_processes = copy.deepcopy(processes)

    # REPLACE LATER: once engine.py and schedulers merge
    return get_mock_result(algorithm)


# runs every chosen algorithm on the same workload and returns {algorithm_name: SimulationResult}
def run_batch_comparison(processes, algorithms, num_cores=1, quantum=2):
    if not algorithms:
        raise ValueError("At least one algorithm must be selected")

    all_results = {}
    for algo_name in algorithms:
        all_results[algo_name] = run_single_algorithm(
            processes,
            algo_name,
            num_cores,
            quantum,
        )

    return all_results