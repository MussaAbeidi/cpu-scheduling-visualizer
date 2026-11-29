from src.models import Process, GanttSegment, TickSnapshot, SimulationResult


# Mock data for testing the GUI and interface independently before engine.py is ready
def get_mock_result(algorithm="FCFS"):
    
    p1 = Process(pid="P1", arrival_time=0, burst_time=4)
    p1.remaining_time = 0
    p1.state = "TERMINATED"
    p1.start_time = 0
    p1.finish_time = 4

    p2 = Process(pid="P2", arrival_time=0, burst_time=2)
    p2.remaining_time = 0
    p2.state = "TERMINATED"
    p2.start_time = 0
    p2.finish_time = 2

    p3 = Process(pid="P3", arrival_time=1, burst_time=3)
    p3.remaining_time = 0
    p3.state = "TERMINATED"
    p3.start_time = 2
    p3.finish_time = 5

    segments = [
        GanttSegment(core_id=0, pid="P1", start_time=0, end_time=4),
        GanttSegment(core_id=0, pid="IDLE", start_time=4, end_time=5),
        GanttSegment(core_id=1, pid="P2", start_time=0, end_time=2),
        GanttSegment(core_id=1, pid="P3", start_time=2, end_time=5),
    ]

    snapshots = [
        TickSnapshot(tick=0, running={0: "P1", 1: "P2"}, ready_queue=[], terminated=[]),
        TickSnapshot(tick=1, running={0: "P1", 1: "P2"}, ready_queue=["P3"], terminated=[]),
        TickSnapshot(tick=2, running={0: "P1", 1: "P3"}, ready_queue=[], terminated=["P2"]),
        TickSnapshot(tick=3, running={0: "P1", 1: "P3"}, ready_queue=[], terminated=["P2"]),
        TickSnapshot(tick=4, running={0: None, 1: "P3"}, ready_queue=[], terminated=["P2", "P1"]),
        TickSnapshot(tick=5, running={0: None, 1: None}, ready_queue=[], terminated=["P2", "P1", "P3"]),
    ]

    # Hand calculated metrics matching the keys of Ebi's src/metrics.py file
    metrics = {
        "avg_wait": 1 / 3, 
        "avg_turnaround": 10 / 3, 
        "avg_prop_fairness": 10 / 9,
        "max_prop_fairness": 4 / 3,
        "cpu_utilization": 0.9,
        "throughput": 0.6,
        "context_switches": 3.0,
    }

    return SimulationResult(
        algorithm=algorithm,
        num_cores=2,
        segments=segments,
        snapshots=snapshots,
        processes=[p1, p2, p3],
        metrics=metrics,
        context_switches=3,
    )