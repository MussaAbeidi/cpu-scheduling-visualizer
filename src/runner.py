import copy

from src.engine import run_simulation
from src.schedulers.cfs import CFSScheduler
from src.schedulers.fcfs import FCFSScheduler
from src.schedulers.lottery import LotteryScheduler
from src.schedulers.rr import RoundRobinScheduler
from src.schedulers.sjf import SJFScheduler
from src.schedulers.srtf import SRTFScheduler  

VALID_ALGORITHMS = ["FCFS", "CFS", "RR", "Lottery", "SJF", "SRTF"]

# turns an algorithm name string into a brand-new scheduler object
def make_scheduler(algorithm, quantum=2):
    if algorithm == "FCFS":
        return FCFSScheduler()
    elif algorithm == "RR":
        return RoundRobinScheduler(quantum=quantum)
    elif algorithm == "CFS":
        return CFSScheduler()
    elif algorithm == "Lottery":
        return LotteryScheduler(quantum=quantum)
    elif algorithm == "SJF":
        return SJFScheduler()
    elif algorithm == "SRTF":
        return SRTFScheduler()
    else:
        raise ValueError(f"valid algorithms: {VALID_ALGORITHMS}")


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
    scheduler = make_scheduler(algorithm, quantum)

    return run_simulation(fresh_processes, scheduler, num_cores=num_cores)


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