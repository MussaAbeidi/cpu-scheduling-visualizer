import pytest

from src.models import Process
from src.runner import VALID_ALGORITHMS, run_single_algorithm, run_batch_comparison
from src.visualizer import build_gantt_chart, build_comparison_chart
from src.workloads import get_workload

# checks that running one valid algorithm returns the SimulationResult object
def test_run_single_algorithm():
    processes = get_workload("short_heavy", num_tasks=5)
    result = run_single_algorithm(processes, "FCFS", num_cores=2, quantum=2)

    # assert checks if the following statement is true, if true, then it passes
    assert result.algorithm == "FCFS" 
    assert len(result.segments) > 0
    assert len(result.snapshots) > 0
    assert "avg_prop_fairness" in result.metrics
    for p in result.processes:
        assert p.finish_time is not None

# checking that the batch comparison returns one result per selected algorithm
def test_run_batch_comparison():
    processes = get_workload("mixed", num_tasks=8)
    results = run_batch_comparison(processes, VALID_ALGORITHMS, num_cores=2, quantum=2)

    assert list(results.keys()) == VALID_ALGORITHMS
    for name in VALID_ALGORITHMS:
        assert results[name].algorithm == name
        assert "avg_wait" in results[name].metrics

# checks that running a batch does not modify our original Process objects in any way used for future once all parts are merged
def test_process_unchanged():
    original = [
        Process(pid="P1", arrival_time=0, burst_time=5),
        Process(pid="P2", arrival_time=1, burst_time=3),
    ]

    run_batch_comparison(original, ["FCFS", "RR"], num_cores=2, quantum=2)

    # original processes should still be untouched in their starting state and not modified or changed in any way
    assert original[0].remaining_time == 5
    assert original[0].state == "NEW"
    assert original[0].finish_time is None
    assert original[1].remaining_time == 3
    assert original[1].state == "NEW"
    assert original[1].finish_time is None


# checks that both visualizer functions ended up building non empty plotly figures
def test_visualizer_charts_build_cleanly():
    processes = get_workload("mixed", num_tasks=6)
    results = run_batch_comparison(processes, ["FCFS", "RR", "CFS", "Lottery"], num_cores=2)

    gantt_figure = build_gantt_chart(results["FCFS"])
    comparison_figure = build_comparison_chart(results, "avg_wait", "Average Wait Time (Ticks)")

    # fig.data holds the bars added to the chart and we are checking if there is at least on thing on this chart
    assert len(gantt_figure.data) > 0
    assert len(comparison_figure.data) > 0


# The following tests are expected to have a error
def test_invalid_algorithm():
    sample_test = [Process(pid="P1", arrival_time=0, burst_time=4)]
    with pytest.raises(ValueError):
        run_single_algorithm(sample_test, "NOT_REAL", num_cores=2)

def test_invalid_number_of_cores():
    sample_test = [Process(pid="P1", arrival_time=0, burst_time=4)]
    with pytest.raises(ValueError):
        run_single_algorithm(sample_test, "FCFS", num_cores=0)

def test_invalid_quantum():
    sample_test = [Process(pid="P1", arrival_time=0, burst_time=4)]
    with pytest.raises(ValueError):
        run_single_algorithm(sample_test, "RR", num_cores=2, quantum=0)

def test_empty_processes():
    with pytest.raises(ValueError):
        run_single_algorithm([], "FCFS", num_cores=2)

def test_empty_batch_list():
    sample_test = [Process(pid="P1", arrival_time=0, burst_time=4)]
    with pytest.raises(ValueError):
        run_batch_comparison(sample_test, [], num_cores=2)

