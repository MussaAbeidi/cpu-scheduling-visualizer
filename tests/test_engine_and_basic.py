"""
test_engine_and_basic.py - Proves the engine and FCFS / SJF / SRTF are correct (Part A).

Three kinds of tests live here:
  1. Scheduler unit tests: call one scheduler's methods directly, no engine,
     so a failure points straight at that scheduler.
  2. Hand-verified schedules: we worked the Gantt chart out on paper first,
     then check run_simulation produces exactly that.
  3. Rule checks: things that must be true for ANY correct schedule, checked
     across every algorithm on 1, 2 and 4 cores, plus bad-input checks.

Run from the project root with:  python3 -m pytest -v
"""

import pytest

from src.engine import run_simulation
from src.models import IDLE, NEW, TERMINATED, Process
from src.schedulers.fcfs import FCFSScheduler
from src.schedulers.sjf import SJFScheduler
from src.schedulers.srtf import SRTFScheduler


# ---------------------------------------------------------------------------
# Helpers: small functions so each test reads like a sentence
# ---------------------------------------------------------------------------

def make_textbook_workload():
    """The classic 4-process example used in most OS textbooks. A new list every call."""
    return [
        Process(pid="P1", arrival_time=0, burst_time=7),
        Process(pid="P2", arrival_time=2, burst_time=4),
        Process(pid="P3", arrival_time=4, burst_time=1),
        Process(pid="P4", arrival_time=5, burst_time=4),
    ]


def bars_on_core(result, core_id):
    """Turn one core's Gantt segments into (pid, start, end) tuples that are easy to compare."""
    bars = []
    for segment in result.segments:
        if segment.core_id == core_id:
            bars.append((segment.pid, segment.start_time, segment.end_time))
    return bars


def find_process(result, pid):
    """Look up a finished process in the result by its pid."""
    for proc in result.processes:
        if proc.pid == pid:
            return proc
    raise AssertionError(f"{pid} is missing from the result")


def make_scheduler(name):
    """Build a FRESH scheduler each time, because a scheduler holds its own queue."""
    if name == "FCFS":
        return FCFSScheduler()
    if name == "SJF":
        return SJFScheduler()
    if name == "SRTF":
        return SRTFScheduler()
    raise ValueError(f"Unknown scheduler {name}")


def check_schedule_is_valid(result, original_processes):
    """Rules that every correct schedule must follow, no matter the algorithm."""
    # Rule 1: every process ran for exactly its burst time, no more, no less.
    ticks_ran = {}
    for segment in result.segments:
        if segment.pid == IDLE:
            continue
        if segment.pid not in ticks_ran:
            ticks_ran[segment.pid] = 0
        ticks_ran[segment.pid] += segment.end_time - segment.start_time

    for original in original_processes:
        proc = find_process(result, original.pid)
        assert ticks_ran[proc.pid] == original.burst_time
        # Rule 2: every process finished and its times make sense.
        assert proc.state == TERMINATED
        assert proc.remaining_time == 0
        assert proc.start_time >= proc.arrival_time
        assert proc.finish_time - proc.arrival_time >= proc.burst_time

    # Rule 3: nothing runs before it arrives.
    for segment in result.segments:
        if segment.pid != IDLE:
            assert segment.start_time >= find_process(result, segment.pid).arrival_time

    # Rule 4: one process is never on two cores during the same tick.
    for snapshot in result.snapshots:
        running_pids = []
        for pid in snapshot.running.values():
            if pid is not None:
                assert pid not in running_pids, f"{pid} on two cores at tick {snapshot.tick}"
                running_pids.append(pid)


# ---------------------------------------------------------------------------
# 1. Scheduler unit tests (no engine)
# ---------------------------------------------------------------------------

def test_fcfs_serves_in_the_order_processes_were_added():
    scheduler = FCFSScheduler()
    scheduler.on_arrival(Process("P1", 0, 5), 0)
    scheduler.on_arrival(Process("P2", 0, 3), 0)
    scheduler.on_arrival(Process("P3", 0, 1), 0)
    assert scheduler.select_next(0).pid == "P1"
    assert scheduler.select_next(0).pid == "P2"
    assert scheduler.select_next(0).pid == "P3"


def test_fcfs_ready_pids_are_listed_oldest_first():
    # The GUI draws the queue from this list, so the front of the line must come first.
    scheduler = FCFSScheduler()
    scheduler.on_arrival(Process("P1", 0, 5), 0)
    scheduler.on_arrival(Process("P2", 0, 3), 0)
    assert scheduler.get_ready_pids() == ["P1", "P2"]


def test_fcfs_empty_queue_returns_none():
    assert FCFSScheduler().select_next(0) is None


def test_sjf_picks_shortest_even_when_it_is_not_first_in_the_list():
    scheduler = SJFScheduler()
    scheduler.on_arrival(Process("LONG", 0, 9), 0)
    scheduler.on_arrival(Process("MED", 0, 5), 0)
    scheduler.on_arrival(Process("SHORT", 0, 1), 0)
    assert scheduler.select_next(0).pid == "SHORT"
    assert scheduler.select_next(0).pid == "MED"
    assert scheduler.select_next(0).pid == "LONG"


def test_sjf_tie_on_length_goes_to_earlier_arrival():
    scheduler = SJFScheduler()
    scheduler.on_arrival(Process("LATE", 5, 4), 5)
    scheduler.on_arrival(Process("EARLY", 2, 4), 5)
    assert scheduler.select_next(5).pid == "EARLY"


def test_sjf_ready_pids_are_in_pick_order():
    scheduler = SJFScheduler()
    scheduler.on_arrival(Process("P1", 0, 5), 0)
    scheduler.on_arrival(Process("P2", 0, 3), 0)
    scheduler.on_arrival(Process("P3", 0, 1), 0)
    assert scheduler.get_ready_pids() == ["P3", "P2", "P1"]
    # Listing the queue must not remove anyone from it.
    assert len(scheduler.get_ready_pids()) == 3


def test_sjf_empty_queue_returns_none():
    assert SJFScheduler().select_next(0) is None


def test_srtf_preempts_when_a_waiting_job_has_less_work_left():
    scheduler = SRTFScheduler()
    running = Process("RUN", 0, 5)
    scheduler.on_arrival(Process("TINY", 1, 1), 1)
    assert scheduler.should_preempt(running, 1)


def test_srtf_does_not_preempt_when_nobody_is_waiting():
    assert not SRTFScheduler().should_preempt(Process("RUN", 0, 5), 1)


def test_srtf_does_not_preempt_when_waiting_job_is_longer():
    scheduler = SRTFScheduler()
    scheduler.on_arrival(Process("BIG", 1, 9), 1)
    assert not scheduler.should_preempt(Process("RUN", 0, 5), 1)


# ---------------------------------------------------------------------------
# 2. Hand-verified schedules through the engine
# ---------------------------------------------------------------------------

def test_fcfs_runs_in_arrival_order():
    result = run_simulation(make_textbook_workload(), FCFSScheduler(), num_cores=1)
    assert bars_on_core(result, 0) == [("P1", 0, 7), ("P2", 7, 11), ("P3", 11, 12), ("P4", 12, 16)]
    assert result.context_switches == 3


def test_fcfs_uses_arrival_time_not_list_order():
    # P1 is listed first but arrives later, so P2 must run first.
    processes = [Process("P1", 5, 5), Process("P2", 3, 3)]
    result = run_simulation(processes, FCFSScheduler(), num_cores=1)
    assert bars_on_core(result, 0) == [(IDLE, 0, 3), ("P2", 3, 6), ("P1", 6, 11)]


def test_sjf_picks_shortest_when_core_frees_up():
    # At tick 7, P2(4), P3(1), P4(4) are waiting -> P3 first, then the P2/P4 tie
    # goes to P2 because it arrived earlier.
    result = run_simulation(make_textbook_workload(), SJFScheduler(), num_cores=1)
    assert bars_on_core(result, 0) == [("P1", 0, 7), ("P3", 7, 8), ("P2", 8, 12), ("P4", 12, 16)]
    assert result.context_switches == 3


def test_srtf_preempts_when_shorter_job_arrives():
    # t=2: P2 (4 left) beats P1 (5 left).  t=4: P3 (1) beats P2 (2).
    # t=5: P2 (2) runs, then P4 (4), then P1 (5) last.
    result = run_simulation(make_textbook_workload(), SRTFScheduler(), num_cores=1)
    assert bars_on_core(result, 0) == [
        ("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 5), ("P2", 5, 7), ("P4", 7, 11), ("P1", 11, 16),
    ]
    assert result.context_switches == 5
    assert find_process(result, "P1").finish_time == 16
    assert find_process(result, "P2").finish_time == 7


def test_srtf_does_not_preempt_on_a_tie():
    # P2 arrives with 3 left while P1 also has 3 left: P1 should keep the core.
    processes = [Process("P1", 0, 4), Process("P2", 1, 3)]
    result = run_simulation(processes, SRTFScheduler(), num_cores=1)
    assert bars_on_core(result, 0) == [("P1", 0, 4), ("P2", 4, 7)]
    assert result.context_switches == 1


def test_start_time_is_first_dispatch_not_resume():
    # P1 is preempted at 2 and resumes at 11; start_time must stay 0.
    result = run_simulation(make_textbook_workload(), SRTFScheduler(), num_cores=1)
    assert find_process(result, "P1").start_time == 0


# ---------------------------------------------------------------------------
# Engine behaviour: idle gaps, ties, multi-core
# ---------------------------------------------------------------------------

def test_idle_gap_is_recorded_when_nothing_is_ready():
    processes = [Process("P1", 0, 2), Process("P2", 5, 1)]
    result = run_simulation(processes, FCFSScheduler(), num_cores=1)
    assert bars_on_core(result, 0) == [("P1", 0, 2), (IDLE, 2, 5), ("P2", 5, 6)]


def test_core_is_idle_before_first_arrival():
    result = run_simulation([Process("P1", 3, 2)], FCFSScheduler(), num_cores=1)
    assert bars_on_core(result, 0) == [(IDLE, 0, 3), ("P1", 3, 5)]
    assert result.context_switches == 0


def test_simultaneous_arrivals_keep_input_order_in_fcfs():
    processes = [Process("B", 0, 1), Process("A", 0, 1), Process("C", 0, 1)]
    result = run_simulation(processes, FCFSScheduler(), num_cores=1)
    assert bars_on_core(result, 0) == [("B", 0, 1), ("A", 1, 2), ("C", 2, 3)]


def test_two_cores_fcfs_hand_verified():
    # All arrive at 0. Core 0 takes P1, core 1 takes P2.
    # t=2 core 1 frees -> P3.  t=3 core 0 frees -> P4.  Core 0 idles 4..6.
    processes = [Process("P1", 0, 3), Process("P2", 0, 2), Process("P3", 0, 4), Process("P4", 0, 1)]
    result = run_simulation(processes, FCFSScheduler(), num_cores=2)
    assert bars_on_core(result, 0) == [("P1", 0, 3), ("P4", 3, 4), (IDLE, 4, 6)]
    assert bars_on_core(result, 1) == [("P2", 0, 2), ("P3", 2, 6)]
    assert result.context_switches == 2


def test_more_cores_than_processes_leaves_extra_cores_idle():
    processes = [Process("P1", 0, 3), Process("P2", 0, 2)]
    result = run_simulation(processes, FCFSScheduler(), num_cores=4)
    assert bars_on_core(result, 2) == [(IDLE, 0, 3)]
    assert bars_on_core(result, 3) == [(IDLE, 0, 3)]


def test_srtf_two_cores_runs_the_tiny_job_immediately():
    processes = [Process("LONG", 0, 6), Process("MED", 0, 4), Process("TINY", 1, 1)]
    result = run_simulation(processes, SRTFScheduler(), num_cores=2)
    assert "TINY" in result.snapshots[1].running.values()
    check_schedule_is_valid(result, processes)


# ---------------------------------------------------------------------------
# Snapshots (what the GUI's playback view reads)
# ---------------------------------------------------------------------------

def test_snapshots_have_one_frame_per_tick_plus_final():
    result = run_simulation(make_textbook_workload(), FCFSScheduler(), num_cores=1)
    assert len(result.snapshots) == 16 + 1
    assert result.snapshots[-1].terminated == ["P1", "P2", "P3", "P4"]


def test_snapshot_shows_ready_queue_in_pick_order():
    processes = [Process("P1", 0, 5), Process("P2", 0, 3), Process("P3", 0, 1)]
    result = run_simulation(processes, SJFScheduler(), num_cores=1)
    first = result.snapshots[0]
    assert first.running == {0: "P3"}          # the shortest one was dispatched
    assert first.ready_queue == ["P2", "P1"]   # next shortest first


def test_old_snapshots_are_not_changed_by_later_ticks():
    result = run_simulation(make_textbook_workload(), FCFSScheduler(), num_cores=1)
    assert result.snapshots[0].terminated == []


def test_result_has_algorithm_name_and_metrics_dict():
    result = run_simulation(make_textbook_workload(), SJFScheduler(), num_cores=2)
    assert result.algorithm == "SJF"
    assert result.num_cores == 2
    assert isinstance(result.metrics, dict)


# ---------------------------------------------------------------------------
# 3. Rule checks across every algorithm and core count
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("algorithm", ["FCFS", "SJF", "SRTF"])
@pytest.mark.parametrize("num_cores", [1, 2, 4])
def test_every_schedule_follows_the_rules(algorithm, num_cores):
    processes = make_textbook_workload() + [
        Process("P5", 0, 3), Process("P6", 9, 2), Process("P7", 9, 6), Process("P8", 20, 1),
    ]
    result = run_simulation(processes, make_scheduler(algorithm), num_cores=num_cores)
    check_schedule_is_valid(result, processes)


# ---------------------------------------------------------------------------
# Safety: inputs are protected and bad inputs are rejected
# ---------------------------------------------------------------------------

def test_callers_process_list_is_not_modified():
    # The batch runner reuses one list for all algorithms, so this must hold.
    processes = make_textbook_workload()
    run_simulation(processes, SRTFScheduler(), num_cores=1)
    for proc in processes:
        assert proc.remaining_time == proc.burst_time
        assert proc.state == NEW
        assert proc.finish_time is None


def test_same_list_can_be_run_twice():
    processes = make_textbook_workload()
    first = run_simulation(processes, FCFSScheduler(), num_cores=1)
    second = run_simulation(processes, FCFSScheduler(), num_cores=1)
    assert bars_on_core(first, 0) == bars_on_core(second, 0)


def test_zero_burst_is_rejected():
    with pytest.raises(ValueError):
        run_simulation([Process("P1", 0, 0)], FCFSScheduler())


def test_negative_arrival_is_rejected():
    with pytest.raises(ValueError):
        run_simulation([Process("P1", -1, 3)], FCFSScheduler())


def test_zero_cores_is_rejected():
    with pytest.raises(ValueError):
        run_simulation(make_textbook_workload(), FCFSScheduler(), num_cores=0)


def test_duplicate_pid_is_rejected():
    with pytest.raises(ValueError):
        run_simulation([Process("P1", 0, 2), Process("P1", 1, 2)], FCFSScheduler())


def test_pid_named_idle_is_rejected():
    with pytest.raises(ValueError):
        run_simulation([Process(IDLE, 0, 2)], FCFSScheduler())


def test_empty_process_list_is_rejected():
    with pytest.raises(ValueError):
        run_simulation([], FCFSScheduler())


def test_max_ticks_stops_a_runaway_simulation():
    with pytest.raises(RuntimeError):
        run_simulation([Process("P1", 0, 50)], FCFSScheduler(), max_ticks=10)
