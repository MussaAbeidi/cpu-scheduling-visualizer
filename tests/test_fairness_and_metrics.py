"""
Tests for Part B: Round Robin, CFS, Lottery, metrics and workloads.

Run from the project's top folder with:
    python3 -m pytest tests/test_fairness_and_metrics.py -v
"""
import heapq
from collections import Counter

import pytest

from src.metrics import compute_metrics
from src.models import GanttSegment, Process
from src.schedulers.cfs import CFSScheduler, nice_to_weight
from src.schedulers.lottery import LotteryScheduler
from src.schedulers.rr import RoundRobinScheduler
from src.workloads import get_workload


# ---------------------------------------------------------------------------
# Helper: a tiny single-core stand-in for the engine.
# It puts preempted processes back WITH their state unchanged (for CFS that
# means keeping the same vruntime). Replace with Parth's run_simulation once
# the requeue question is settled.
# ---------------------------------------------------------------------------
def run_single_core(procs, sched, max_ticks=200):
    running = None
    timeline = []
    for tick in range(max_ticks):
        for p in procs:
            if p.arrival_time == tick:
                sched.on_arrive(p, tick)
        if running and running.remaining_time == 0:
            running.finish_time = tick
            running = None
        if running and sched.should_preempt(running, tick):
            if isinstance(sched, CFSScheduler):
                heapq.heappush(sched.ready, (running.vruntime, running.pid, running))
            else:
                sched.ready.append(running)
            running = None
        if running is None:
            running = sched.select_next(tick)
        if running is None:
            timeline.append("-")
            if all(p.finish_time is not None for p in procs):
                break
            continue
        timeline.append(running.pid)
        running.remaining_time -= 1
        sched.on_tick_run(running, tick)
    return timeline


# ===========================================================================
# metrics.py
# ===========================================================================
def test_metrics_one_core_hand_worked():
    p1 = Process("P1", arrival_time=0, burst_time=4)
    p2 = Process("P2", arrival_time=1, burst_time=2)
    p1.finish_time = 4
    p2.finish_time = 6
    segments = [
        GanttSegment(core_id=0, pid="P1", start_time=0, end_time=4),
        GanttSegment(core_id=0, pid="P2", start_time=4, end_time=6),
    ]
    m = compute_metrics([p1, p2], segments, num_cores=1, context_switches=1)

    assert m["avg_wait"] == pytest.approx(1.5)
    assert m["avg_turnaround"] == pytest.approx(4.5)
    assert m["avg_prop_fairness"] == pytest.approx(1.75)
    assert m["max_prop_fairness"] == pytest.approx(2.5)
    assert m["cpu_utilization"] == pytest.approx(1.0)
    assert m["throughput"] == pytest.approx(2 / 6)
    assert m["context_switches"] == pytest.approx(1.0)


def test_metrics_two_cores_counts_idle_time():
    p1 = Process("P1", arrival_time=0, burst_time=4)
    p2 = Process("P2", arrival_time=1, burst_time=2)
    p1.finish_time = 4
    p2.finish_time = 3
    segments = [
        GanttSegment(core_id=0, pid="P1", start_time=0, end_time=4),
        GanttSegment(core_id=1, pid="IDLE", start_time=0, end_time=1),
        GanttSegment(core_id=1, pid="P2", start_time=1, end_time=3),
        GanttSegment(core_id=1, pid="IDLE", start_time=3, end_time=4),
    ]
    m = compute_metrics([p1, p2], segments, num_cores=2, context_switches=0)

    assert m["avg_turnaround"] == pytest.approx(3.0)
    assert m["avg_wait"] == pytest.approx(0.0)
    assert m["cpu_utilization"] == pytest.approx(0.75)
    assert m["throughput"] == pytest.approx(0.5)


def test_metrics_has_all_required_keys():
    p = Process("P1", arrival_time=0, burst_time=1)
    p.finish_time = 1
    m = compute_metrics([p], [GanttSegment(0, "P1", 0, 1)], num_cores=1, context_switches=0)
    for key in ["avg_wait", "avg_turnaround", "avg_prop_fairness", "max_prop_fairness",
                "cpu_utilization", "throughput", "context_switches"]:
        assert key in m


def test_metrics_rejects_zero_burst():
    p = Process("P1", arrival_time=0, burst_time=0)
    p.finish_time = 1
    with pytest.raises(ValueError):
        compute_metrics([p], [GanttSegment(0, "P1", 0, 1)], num_cores=1, context_switches=0)


def test_metrics_rejects_unfinished_process():
    p = Process("P1", arrival_time=0, burst_time=3)      # finish_time stays None
    with pytest.raises(ValueError):
        compute_metrics([p], [GanttSegment(0, "P1", 0, 3)], num_cores=1, context_switches=0)


def test_metrics_rejects_empty_list_and_bad_cores():
    with pytest.raises(ValueError):
        compute_metrics([], [], num_cores=1, context_switches=0)
    p = Process("P1", arrival_time=0, burst_time=1)
    p.finish_time = 1
    with pytest.raises(ValueError):
        compute_metrics([p], [GanttSegment(0, "P1", 0, 1)], num_cores=0, context_switches=0)


# ===========================================================================
# workloads.py
# ===========================================================================
@pytest.mark.parametrize("preset", ["short_heavy", "long_heavy", "mixed", "staggered"])
def test_workload_returns_requested_count_sorted(preset):
    procs = get_workload(preset, num_tasks=12, seed=1)
    assert len(procs) == 12
    arrivals = [p.arrival_time for p in procs]
    assert arrivals == sorted(arrivals)


def test_workload_burst_ranges():
    assert all(1 <= p.burst_time <= 5 for p in get_workload("short_heavy", 50))
    assert all(10 <= p.burst_time <= 30 for p in get_workload("long_heavy", 50))


def test_workload_mixed_has_both_kinds_with_right_priorities():
    procs = get_workload("mixed", num_tasks=50, seed=42)
    interactive = [p for p in procs if p.burst_time <= 4]
    batch = [p for p in procs if p.burst_time >= 15]
    assert interactive and batch
    assert all(p.nice == -5 and p.tickets == 20 for p in interactive)
    assert all(p.nice == 5 and p.tickets == 5 for p in batch)


def test_workload_staggered_arrives_in_groups_of_three():
    procs = get_workload("staggered", num_tasks=7)
    assert [p.arrival_time for p in procs] == [0, 0, 0, 10, 10, 10, 20]


def test_workload_same_seed_same_output():
    a = get_workload("mixed", num_tasks=10, seed=7)
    b = get_workload("mixed", num_tasks=10, seed=7)
    assert [(p.pid, p.arrival_time, p.burst_time) for p in a] == \
           [(p.pid, p.arrival_time, p.burst_time) for p in b]


def test_workload_rejects_bad_input():
    with pytest.raises(ValueError):
        get_workload("banana")
    with pytest.raises(ValueError):
        get_workload("mixed", num_tasks=0)


# ===========================================================================
# Round Robin
# ===========================================================================
def test_rr_takes_turns_of_one_quantum():
    procs = [
        Process("P1", arrival_time=0, burst_time=5),
        Process("P2", arrival_time=0, burst_time=3),
        Process("P3", arrival_time=1, burst_time=1),
    ]
    timeline = run_single_core(procs, RoundRobinScheduler(quantum=2))
    assert timeline[:9] == ["P1", "P1", "P2", "P2", "P3", "P1", "P1", "P2", "P1"]


def test_rr_ready_pids_in_queue_order():
    sched = RoundRobinScheduler(quantum=2)
    for pid in ["A", "B", "C"]:
        sched.on_arrive(Process(pid, arrival_time=0, burst_time=3), 0)
    assert sched.get_ready_pids() == ["A", "B", "C"]


def test_rr_rejects_bad_quantum():
    with pytest.raises(ValueError):
        RoundRobinScheduler(quantum=0)


# ===========================================================================
# CFS
# ===========================================================================
def test_cfs_weights_match_formula():
    assert nice_to_weight(0) == pytest.approx(1024.0)
    assert nice_to_weight(5) == pytest.approx(1024 / 1.25 ** 5)
    assert nice_to_weight(-5) == pytest.approx(1024 / 1.25 ** -5)


def test_cfs_vruntime_grows_by_1024_over_weight():
    sched = CFSScheduler()
    p = Process("P1", arrival_time=0, burst_time=5, nice=0)
    sched.on_arrive(p, 0)
    sched.select_next(0)
    sched.on_tick_run(p, 0)
    assert p.vruntime == pytest.approx(1.0)


def test_cfs_lower_nice_gets_more_cpu():
    procs = [
        Process("P1", arrival_time=0, burst_time=8, nice=0),
        Process("P2", arrival_time=0, burst_time=4, nice=5),
    ]
    timeline = run_single_core(procs, CFSScheduler(min_granularity=2))
    assert timeline[:12] == ["P1", "P1", "P2", "P2", "P1", "P1", "P1", "P1", "P1", "P2", "P2", "P1"]
    # in the first 9 ticks, P1 (nice 0) runs 7 and P2 (nice 5) only 2
    first9 = timeline[:9]
    assert first9.count("P1") > first9.count("P2")


def test_cfs_new_arrival_starts_at_lowest_vruntime():
    sched = CFSScheduler()
    old = Process("OLD", arrival_time=0, burst_time=5)
    sched.on_arrive(old, 0)
    old.vruntime = 50.0                       # pretend it has run a lot
    sched.ready = [(50.0, "OLD", old)]
    new = Process("NEW", arrival_time=5, burst_time=5)
    sched.on_arrive(new, 5)
    assert new.vruntime == pytest.approx(50.0)  # not 0, so it can't starve OLD


def test_cfs_respects_min_granularity():
    sched = CFSScheduler(min_granularity=3)
    a = Process("A", arrival_time=0, burst_time=10)
    b = Process("B", arrival_time=0, burst_time=10)
    sched.on_arrive(a, 0)
    sched.on_arrive(b, 0)
    running = sched.select_next(0)            # A
    sched.on_tick_run(running, 0)             # A has run 1 tick; B's vruntime is lower
    assert sched.should_preempt(running, 1) is False


def test_cfs_rejects_bad_input():
    with pytest.raises(ValueError):
        nice_to_weight(20)
    with pytest.raises(ValueError):
        CFSScheduler(min_granularity=0)


# ===========================================================================
# Lottery
# ===========================================================================
def test_lottery_wins_are_proportional_to_tickets():
    sched = LotteryScheduler(seed=42)
    wins = Counter()
    for _ in range(10000):
        for pid, t in [("P1", 20), ("P2", 10), ("P3", 5)]:
            sched.on_arrive(Process(pid, arrival_time=0, burst_time=5, tickets=t), 0)
        wins[sched.select_next(0).pid] += 1
        sched.ready.clear()
    assert wins["P1"] / 10000 == pytest.approx(20 / 35, abs=0.02)
    assert wins["P2"] / 10000 == pytest.approx(10 / 35, abs=0.02)
    assert wins["P3"] / 10000 == pytest.approx(5 / 35, abs=0.02)


def test_lottery_same_seed_same_schedule():
    def run(seed):
        procs = [Process(f"P{i}", arrival_time=0, burst_time=4, tickets=10) for i in range(4)]
        return run_single_core(procs, LotteryScheduler(quantum=2, seed=seed))
    assert run(5) == run(5)


def test_lottery_rejects_bad_input():
    with pytest.raises(ValueError):
        LotteryScheduler(quantum=0)
    with pytest.raises(ValueError):
        LotteryScheduler().on_arrive(Process("P1", arrival_time=0, burst_time=1, tickets=0), 0)