"""
test_engine_and_basic.py - Proves the engine and FCFS / SJF / SRTF are correct (Part A).

Three kinds of tests live here:
  1. Unit tests: call one function or scheduler method directly, no full run,
     so a failure points straight at that piece of code.
  2. Hand-verified schedules: we worked the Gantt chart out on paper first,
     then check run_simulation produces exactly that.
  3. Rule checks: things that must be true for ANY correct schedule, checked
     across every algorithm on 1, 2 and 4 cores, plus bad-input checks.

Every check prints what we EXPECTED and what the code ACTUALLY produced.

Run from the project root with:
    Note: pytest must be installed in the same Python environment that runs this code.
    python3 -m pytest -v -s     (-s shows the expected/actual printout for every test)
    python3 -m pytest -v        (printout is shown only for tests that fail)
"""

import pytest

from src.engine import count_context_switch, record_gantt_tick, run_simulation
from src.models import IDLE, NEW, TERMINATED, Process
from src.schedulers.fcfs import FCFSScheduler
from src.schedulers.sjf import SJFScheduler
from src.schedulers.srtf import SRTFScheduler


# ---------------------------------------------------------------------------
# Printing helpers: every check shows expected vs actual before it asserts
# ---------------------------------------------------------------------------

def print_test_title(title):
    """A header line so each test's printout is easy to find in the terminal."""
    print()
    print(f"=== {title} ===")


def check(what, expected, actual):
    """
    Print the expected and actual values, then assert they are equal.

    Printing BEFORE the assert means the values are shown even when the
    check fails, which is when you need them most.
    """
    if expected == actual:
        verdict = "PASS"
    else:
        verdict = "FAIL"
    print(f"  {what}")
    print(f"      expected: {expected}")
    print(f"      actual:   {actual}")
    print(f"      -> {verdict}")
    assert actual == expected


def print_expected_error(what, expected_error):
    """Print what error we expect, before running the code that should raise it."""
    print(f"  {what}")
    print(f"      expected: {expected_error}")


def print_actual_error(error_info):
    """Print the error the code really raised (only reached if it did raise)."""
    print(f"      actual:   {error_info.type.__name__}: {error_info.value}")
    print("      -> PASS")


# ---------------------------------------------------------------------------
# Test-data helpers: small functions so each test reads like a sentence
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
    """
    Rules that every correct schedule must follow, no matter the algorithm.

    Each rule builds a summary (a dict or a list of problems) so it can be
    printed as ONE expected/actual line instead of dozens.
    """
    # Rule 1: every process ran for exactly its burst time, no more, no less.
    expected_ticks = {}
    for original in original_processes:
        expected_ticks[original.pid] = original.burst_time
    actual_ticks = {}
    for segment in result.segments:
        if segment.pid == IDLE:
            continue
        if segment.pid not in actual_ticks:
            actual_ticks[segment.pid] = 0
        actual_ticks[segment.pid] += segment.end_time - segment.start_time
    check("Rule 1: ticks each process ran (should equal its burst)", expected_ticks, actual_ticks)

    # Rule 2: every process finished and its times make sense.
    unfinished_or_bad_times = []
    for original in original_processes:
        proc = find_process(result, original.pid)
        finished = proc.state == TERMINATED and proc.remaining_time == 0
        times_ok = (proc.start_time is not None
                    and proc.finish_time is not None
                    and proc.start_time >= proc.arrival_time
                    and proc.finish_time - proc.arrival_time >= proc.burst_time)
        if not finished or not times_ok:
            unfinished_or_bad_times.append(proc.pid)
    check("Rule 2: processes not finished or with impossible times", [], unfinished_or_bad_times)

    # Rule 3: nothing runs before it arrives.
    ran_too_early = []
    for segment in result.segments:
        if segment.pid != IDLE:
            if segment.start_time < find_process(result, segment.pid).arrival_time:
                ran_too_early.append((segment.pid, segment.start_time))
    check("Rule 3: (pid, start) of bars that start before arrival", [], ran_too_early)

    # Rule 4: one process is never on two cores during the same tick.
    on_two_cores = []
    for snapshot in result.snapshots:
        running_pids = []
        for pid in snapshot.running.values():
            if pid is None:
                continue
            if pid in running_pids:
                on_two_cores.append((pid, snapshot.tick))
            running_pids.append(pid)
    check("Rule 4: (pid, tick) where a process is on two cores", [], on_two_cores)


# ---------------------------------------------------------------------------
# 1. Scheduler unit tests (no engine)
# ---------------------------------------------------------------------------

def test_fcfs_serves_in_the_order_processes_were_added():
    print_test_title("FCFS serves in the order processes were added")
    scheduler = FCFSScheduler()
    scheduler.on_arrival(Process("P1", 0, 5), 0)
    scheduler.on_arrival(Process("P2", 0, 3), 0)
    scheduler.on_arrival(Process("P3", 0, 1), 0)
    served = []
    for i in range(3):
        served.append(scheduler.select_next(0).pid)
    check("order served", ["P1", "P2", "P3"], served)


def test_fcfs_ready_pids_are_listed_oldest_first():
    # The GUI draws the queue from this list, so the front of the line must come first.
    print_test_title("FCFS ready queue is listed oldest first")
    scheduler = FCFSScheduler()
    scheduler.on_arrival(Process("P1", 0, 5), 0)
    scheduler.on_arrival(Process("P2", 0, 3), 0)
    check("get_ready_pids()", ["P1", "P2"], scheduler.get_ready_pids())


def test_fcfs_empty_queue_returns_none():
    print_test_title("FCFS empty queue returns None")
    check("select_next() on empty queue", None, FCFSScheduler().select_next(0))


def test_sjf_picks_shortest_even_when_it_is_not_first_in_the_list():
    print_test_title("SJF picks shortest even when it is not first in the list")
    scheduler = SJFScheduler()
    scheduler.on_arrival(Process("LONG", 0, 9), 0)
    scheduler.on_arrival(Process("MED", 0, 5), 0)
    scheduler.on_arrival(Process("SHORT", 0, 1), 0)
    served = []
    for i in range(3):
        served.append(scheduler.select_next(0).pid)
    check("order served", ["SHORT", "MED", "LONG"], served)


def test_sjf_tie_on_length_goes_to_earlier_arrival():
    print_test_title("SJF tie on length goes to earlier arrival")
    scheduler = SJFScheduler()
    scheduler.on_arrival(Process("LATE", 5, 4), 5)
    scheduler.on_arrival(Process("EARLY", 2, 4), 5)
    check("first process served", "EARLY", scheduler.select_next(5).pid)


def test_sjf_ready_pids_are_in_pick_order():
    print_test_title("SJF ready queue is listed in pick order")
    scheduler = SJFScheduler()
    scheduler.on_arrival(Process("P1", 0, 5), 0)
    scheduler.on_arrival(Process("P2", 0, 3), 0)
    scheduler.on_arrival(Process("P3", 0, 1), 0)
    check("get_ready_pids()", ["P3", "P2", "P1"], scheduler.get_ready_pids())
    # Listing the queue must not remove anyone from it.
    check("queue size after listing it twice", 3, len(scheduler.get_ready_pids()))


def test_sjf_empty_queue_returns_none():
    print_test_title("SJF empty queue returns None")
    check("select_next() on empty queue", None, SJFScheduler().select_next(0))


def test_srtf_preempts_when_a_waiting_job_has_less_work_left():
    print_test_title("SRTF preempts when a waiting job has less work left")
    scheduler = SRTFScheduler()
    running = Process("RUN", 0, 5)
    scheduler.on_arrival(Process("TINY", 1, 1), 1)
    check("should_preempt(RUN with 5 left, TINY with 1 waiting)",
          True, bool(scheduler.should_preempt(running, 1)))


def test_srtf_does_not_preempt_when_nobody_is_waiting():
    print_test_title("SRTF does not preempt when nobody is waiting")
    check("should_preempt with empty queue",
          False, bool(SRTFScheduler().should_preempt(Process("RUN", 0, 5), 1)))


def test_srtf_does_not_preempt_when_waiting_job_is_longer():
    print_test_title("SRTF does not preempt when waiting job is longer")
    scheduler = SRTFScheduler()
    scheduler.on_arrival(Process("BIG", 1, 9), 1)
    check("should_preempt(RUN with 5 left, BIG with 9 waiting)",
          False, bool(scheduler.should_preempt(Process("RUN", 0, 5), 1)))


# ---------------------------------------------------------------------------
# 1b. Unit tests for SJF/SRTF helper methods (goes_before, find_shortest, job_length)
# ---------------------------------------------------------------------------

def test_goes_before_shorter_job_wins():
    print_test_title("goes_before: shorter job wins")
    scheduler = SJFScheduler()
    check("goes_before(SHORT burst 2, LONG burst 9)",
          True, scheduler.goes_before(Process("SHORT", 5, 2), Process("LONG", 0, 9)))
    check("goes_before(LONG burst 9, SHORT burst 2)",
          False, scheduler.goes_before(Process("LONG", 0, 9), Process("SHORT", 5, 2)))


def test_goes_before_same_length_earlier_arrival_wins():
    print_test_title("goes_before: same length, earlier arrival wins")
    scheduler = SJFScheduler()
    check("goes_before(EARLY arrives 1, LATE arrives 3)",
          True, scheduler.goes_before(Process("EARLY", 1, 4), Process("LATE", 3, 4)))
    check("goes_before(LATE arrives 3, EARLY arrives 1)",
          False, scheduler.goes_before(Process("LATE", 3, 4), Process("EARLY", 1, 4)))


def test_find_shortest_on_empty_list_returns_none():
    print_test_title("find_shortest on an empty list returns None")
    check("find_shortest([])", None, SJFScheduler().find_shortest([]))


def test_sjf_measures_jobs_by_burst_time():
    print_test_title("SJF measures jobs by burst_time")
    proc = Process("P1", 0, 7)
    proc.remaining_time = 2     # pretend it has already run for 5 ticks
    check("SJF job_length (burst 7, remaining 2)", 7, SJFScheduler().job_length(proc))


def test_srtf_measures_jobs_by_remaining_time():
    print_test_title("SRTF measures jobs by remaining_time")
    proc = Process("P1", 0, 7)
    proc.remaining_time = 2
    check("SRTF job_length (burst 7, remaining 2)", 2, SRTFScheduler().job_length(proc))


# ---------------------------------------------------------------------------
# 1c. Unit tests for engine helper functions
# ---------------------------------------------------------------------------

def test_first_process_on_a_core_is_not_a_context_switch():
    print_test_title("First process on a core is not a context switch")
    last_pid_on_core = [None]
    check("switches counted (nothing -> P1)", 0, count_context_switch(0, "P1", last_pid_on_core))
    check("last_pid_on_core afterwards", ["P1"], last_pid_on_core)


def test_switching_to_a_different_process_is_a_context_switch():
    print_test_title("Switching to a different process is a context switch")
    last_pid_on_core = ["P1"]
    check("switches counted (P1 -> P2)", 1, count_context_switch(0, "P2", last_pid_on_core))


def test_resuming_the_same_process_is_not_a_context_switch():
    print_test_title("Resuming the same process is not a context switch")
    last_pid_on_core = ["P1"]
    check("switches counted (P1 -> P1)", 0, count_context_switch(0, "P1", last_pid_on_core))


def test_gantt_bar_is_stretched_while_the_same_process_runs():
    print_test_title("Gantt bar is stretched while the same process runs")
    open_segments = [None]
    segments = []
    record_gantt_tick(0, "P1", 0, open_segments, segments)
    record_gantt_tick(0, "P1", 1, open_segments, segments)
    record_gantt_tick(0, "P1", 2, open_segments, segments)
    check("number of bars after 3 ticks of P1", 1, len(segments))
    check("the bar (pid, start, end)", ("P1", 0, 3),
          (segments[0].pid, segments[0].start_time, segments[0].end_time))


def test_gantt_new_bar_starts_when_the_process_changes():
    print_test_title("Gantt starts a new bar when the process changes")
    open_segments = [None]
    segments = []
    record_gantt_tick(0, "P1", 0, open_segments, segments)
    record_gantt_tick(0, IDLE, 1, open_segments, segments)
    check("number of bars after P1 then IDLE", 2, len(segments))
    check("second bar (pid, start, end)", (IDLE, 1, 2),
          (segments[1].pid, segments[1].start_time, segments[1].end_time))


# ---------------------------------------------------------------------------
# 2. Hand-verified schedules through the engine
# ---------------------------------------------------------------------------

def test_fcfs_runs_in_arrival_order():
    print_test_title("FCFS runs the textbook workload in arrival order")
    result = run_simulation(make_textbook_workload(), FCFSScheduler(), num_cores=1)
    check("Gantt bars on core 0",
          [("P1", 0, 7), ("P2", 7, 11), ("P3", 11, 12), ("P4", 12, 16)], bars_on_core(result, 0))
    check("context switches", 3, result.context_switches)


def test_fcfs_uses_arrival_time_not_list_order():
    # P1 is listed first but arrives later, so P2 must run first.
    print_test_title("FCFS uses arrival time, not list order")
    processes = [Process("P1", 5, 5), Process("P2", 3, 3)]
    result = run_simulation(processes, FCFSScheduler(), num_cores=1)
    check("Gantt bars on core 0",
          [(IDLE, 0, 3), ("P2", 3, 6), ("P1", 6, 11)], bars_on_core(result, 0))


def test_sjf_picks_shortest_when_core_frees_up():
    # At tick 7, P2(4), P3(1), P4(4) are waiting -> P3 first, then the P2/P4 tie
    # goes to P2 because it arrived earlier.
    print_test_title("SJF picks the shortest job when the core frees up")
    result = run_simulation(make_textbook_workload(), SJFScheduler(), num_cores=1)
    check("Gantt bars on core 0",
          [("P1", 0, 7), ("P3", 7, 8), ("P2", 8, 12), ("P4", 12, 16)], bars_on_core(result, 0))
    check("context switches", 3, result.context_switches)


def test_srtf_preempts_when_shorter_job_arrives():
    # t=2: P2 (4 left) beats P1 (5 left).  t=4: P3 (1) beats P2 (2).
    # t=5: P2 (2) runs, then P4 (4), then P1 (5) last.
    print_test_title("SRTF preempts when a shorter job arrives")
    result = run_simulation(make_textbook_workload(), SRTFScheduler(), num_cores=1)
    check("Gantt bars on core 0",
          [("P1", 0, 2), ("P2", 2, 4), ("P3", 4, 5), ("P2", 5, 7), ("P4", 7, 11), ("P1", 11, 16)],
          bars_on_core(result, 0))
    check("context switches", 5, result.context_switches)
    check("P1 finish_time", 16, find_process(result, "P1").finish_time)
    check("P2 finish_time", 7, find_process(result, "P2").finish_time)


def test_srtf_does_not_preempt_on_a_tie():
    # P2 arrives with 3 left while P1 also has 3 left: P1 should keep the core.
    print_test_title("SRTF does not preempt on a tie")
    processes = [Process("P1", 0, 4), Process("P2", 1, 3)]
    result = run_simulation(processes, SRTFScheduler(), num_cores=1)
    check("Gantt bars on core 0", [("P1", 0, 4), ("P2", 4, 7)], bars_on_core(result, 0))
    check("context switches", 1, result.context_switches)


def test_start_time_is_first_dispatch_not_resume():
    # P1 is preempted at 2 and resumes at 11; start_time must stay 0.
    print_test_title("start_time is the first dispatch, not the resume")
    result = run_simulation(make_textbook_workload(), SRTFScheduler(), num_cores=1)
    check("P1 start_time", 0, find_process(result, "P1").start_time)


# ---------------------------------------------------------------------------
# Engine behaviour: idle gaps, ties, multi-core
# ---------------------------------------------------------------------------

def test_idle_gap_is_recorded_when_nothing_is_ready():
    print_test_title("Idle gap is recorded when nothing is ready")
    processes = [Process("P1", 0, 2), Process("P2", 5, 1)]
    result = run_simulation(processes, FCFSScheduler(), num_cores=1)
    check("Gantt bars on core 0",
          [("P1", 0, 2), (IDLE, 2, 5), ("P2", 5, 6)], bars_on_core(result, 0))


def test_core_is_idle_before_first_arrival():
    print_test_title("Core is idle before the first arrival")
    result = run_simulation([Process("P1", 3, 2)], FCFSScheduler(), num_cores=1)
    check("Gantt bars on core 0", [(IDLE, 0, 3), ("P1", 3, 5)], bars_on_core(result, 0))
    check("context switches", 0, result.context_switches)


def test_simultaneous_arrivals_keep_input_order_in_fcfs():
    print_test_title("Simultaneous arrivals keep input order in FCFS")
    processes = [Process("B", 0, 1), Process("A", 0, 1), Process("C", 0, 1)]
    result = run_simulation(processes, FCFSScheduler(), num_cores=1)
    check("Gantt bars on core 0",
          [("B", 0, 1), ("A", 1, 2), ("C", 2, 3)], bars_on_core(result, 0))


def test_two_cores_fcfs_hand_verified():
    # All arrive at 0. Core 0 takes P1, core 1 takes P2.
    # t=2 core 1 frees -> P3.  t=3 core 0 frees -> P4.  Core 0 idles 4..6.
    print_test_title("Two cores, FCFS, hand-verified")
    processes = [Process("P1", 0, 3), Process("P2", 0, 2), Process("P3", 0, 4), Process("P4", 0, 1)]
    result = run_simulation(processes, FCFSScheduler(), num_cores=2)
    check("Gantt bars on core 0", [("P1", 0, 3), ("P4", 3, 4), (IDLE, 4, 6)], bars_on_core(result, 0))
    check("Gantt bars on core 1", [("P2", 0, 2), ("P3", 2, 6)], bars_on_core(result, 1))
    check("context switches", 2, result.context_switches)


def test_more_cores_than_processes_leaves_extra_cores_idle():
    print_test_title("More cores than processes leaves extra cores idle")
    processes = [Process("P1", 0, 3), Process("P2", 0, 2)]
    result = run_simulation(processes, FCFSScheduler(), num_cores=4)
    check("Gantt bars on core 2", [(IDLE, 0, 3)], bars_on_core(result, 2))
    check("Gantt bars on core 3", [(IDLE, 0, 3)], bars_on_core(result, 3))


def test_srtf_two_cores_runs_the_tiny_job_immediately():
    print_test_title("SRTF on two cores runs the tiny job immediately")
    processes = [Process("LONG", 0, 6), Process("MED", 0, 4), Process("TINY", 1, 1)]
    result = run_simulation(processes, SRTFScheduler(), num_cores=2)
    running_at_tick_1 = list(result.snapshots[1].running.values())
    check("is TINY running at tick 1?", True, "TINY" in running_at_tick_1)
    check_schedule_is_valid(result, processes)


# ---------------------------------------------------------------------------
# Snapshots (what the GUI's playback view reads)
# ---------------------------------------------------------------------------

def test_snapshots_have_one_frame_per_tick_plus_final():
    print_test_title("Snapshots: one frame per tick plus a final frame")
    result = run_simulation(make_textbook_workload(), FCFSScheduler(), num_cores=1)
    check("number of snapshots (16 ticks + 1)", 17, len(result.snapshots))
    check("terminated list in the final snapshot",
          ["P1", "P2", "P3", "P4"], result.snapshots[-1].terminated)


def test_snapshot_shows_ready_queue_in_pick_order():
    print_test_title("Snapshot shows the ready queue in pick order")
    processes = [Process("P1", 0, 5), Process("P2", 0, 3), Process("P3", 0, 1)]
    result = run_simulation(processes, SJFScheduler(), num_cores=1)
    first = result.snapshots[0]
    check("running at tick 0 (shortest dispatched)", {0: "P3"}, first.running)
    check("ready queue at tick 0 (next shortest first)", ["P2", "P1"], first.ready_queue)


def test_old_snapshots_are_not_changed_by_later_ticks():
    print_test_title("Old snapshots are not changed by later ticks")
    result = run_simulation(make_textbook_workload(), FCFSScheduler(), num_cores=1)
    check("terminated list in snapshot 0", [], result.snapshots[0].terminated)


def test_result_has_algorithm_name_and_metrics_dict():
    print_test_title("Result has algorithm name, core count and a metrics dict")
    result = run_simulation(make_textbook_workload(), SJFScheduler(), num_cores=2)
    check("result.algorithm", "SJF", result.algorithm)
    check("result.num_cores", 2, result.num_cores)
    check("is result.metrics a dict?", True, isinstance(result.metrics, dict))


# ---------------------------------------------------------------------------
# 3. Rule checks across every algorithm and core count
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("algorithm", ["FCFS", "SJF", "SRTF"])
@pytest.mark.parametrize("num_cores", [1, 2, 4])
def test_every_schedule_follows_the_rules(algorithm, num_cores):
    print_test_title(f"Rule checks: {algorithm} on {num_cores} core(s)")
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
    print_test_title("The caller's process list is not modified")
    processes = make_textbook_workload()
    run_simulation(processes, SRTFScheduler(), num_cores=1)

    states = []
    remaining = []
    finish_times = []
    for proc in processes:
        states.append(proc.state)
        remaining.append(proc.remaining_time)
        finish_times.append(proc.finish_time)

    check("states after the run", [NEW, NEW, NEW, NEW], states)
    check("remaining_time after the run (equal to burst)", [7, 4, 1, 4], remaining)
    check("finish_time after the run", [None, None, None, None], finish_times)


def test_same_list_can_be_run_twice():
    print_test_title("The same list can be run twice")
    processes = make_textbook_workload()
    first = run_simulation(processes, FCFSScheduler(), num_cores=1)
    second = run_simulation(processes, FCFSScheduler(), num_cores=1)
    check("second run's Gantt bars equal the first run's",
          bars_on_core(first, 0), bars_on_core(second, 0))


def test_zero_burst_is_rejected():
    print_test_title("Burst time 0 is rejected")
    print_expected_error("run with burst_time = 0", "ValueError mentioning 'burst time'")
    with pytest.raises(ValueError, match="burst time") as error:
        run_simulation([Process("P1", 0, 0)], FCFSScheduler())
    print_actual_error(error)


def test_negative_arrival_is_rejected():
    print_test_title("Negative arrival time is rejected")
    print_expected_error("run with arrival_time = -1", "ValueError mentioning 'negative'")
    with pytest.raises(ValueError, match="negative") as error:
        run_simulation([Process("P1", -1, 3)], FCFSScheduler())
    print_actual_error(error)


def test_zero_cores_is_rejected():
    print_test_title("Zero cores is rejected")
    print_expected_error("run with num_cores = 0", "ValueError mentioning 'core'")
    with pytest.raises(ValueError, match="core") as error:
        run_simulation(make_textbook_workload(), FCFSScheduler(), num_cores=0)
    print_actual_error(error)


def test_empty_process_list_is_rejected():
    print_test_title("Empty process list is rejected")
    print_expected_error("run with no processes", "ValueError")
    with pytest.raises(ValueError) as error:
        run_simulation([], FCFSScheduler())
    print_actual_error(error)


def test_max_ticks_stops_a_runaway_simulation():
    print_test_title("max_ticks stops a runaway simulation")
    print_expected_error("burst 50 with max_ticks = 10", "RuntimeError")
    with pytest.raises(RuntimeError) as error:
        run_simulation([Process("P1", 0, 50)], FCFSScheduler(), max_ticks=10)
    print_actual_error(error)
