"""
engine.py - This file implements the logic for a scheduling
    simulation loop. Progress is measured in "ticks" and 
    each of them is a point where metrics are updated. 


    Every tick, the engine does the same 5 steps in order:
        1. Admit processes whose arrival_time matches the current tick value.
        2. Ask the scheduler whether every running task must leave. And for 
            each free core, ask the scheduler which taskruns next.
        3. Take a snapshot of the current state of execution.
        4. Execute 1 unit of work on every busy core.
        5. Progress the tick by 1.
"""

import copy 
from typing import List, Optional
from src.models import(
    IDLE,
    NEW,
    READY,
    RUNNING,
    TERMINATED,
    GanttSegment,
    Process,
    SimulationResult,
    TickSnapshot,
)
from src.schedulers.base import BaseScheduler
from src.metrics import compute_metrics


"""
Step 0: Input checking
"""

def validate_inputs(processes: List[Process], num_cores: int) -> None:
    """Stop bad input with a clear message instead of a confusing crash later"""
    if num_cores < 1:
        raise ValueError("Atleast 1 core is needed!")
    if len(processes) == 0:
        raise ValueError("Atleast 1 scheduled process is needed!")

    seen_pids = []

    for proc in processes:
        if proc.burst_time < 1:
            raise ValueError("Atleast 1 unit of burst time is needed!")
        if proc.arrival_time < 0:
            raise ValueError("Arrival time cannot be negative")
        if proc.pid == IDLE:
            raise ValueError("Process PID cannot be IDLE")
        if proc.pid in seen_pids:
            raise ValueError(f"Duplicate PID: {proc.pid}")
        seen_pids.append(proc.pid)

"""
Step 1: Admit processes whose arrival_time matches the current tick value.
"""
def admit_arrivals(processes: List[Process], scheduler: BaseScheduler, tick: int) -> None:
    """Move every process whose arrival time has come from NEW to READY"""
    for proc in processes:
        if proc.state == NEW and proc.arrival_time <= tick:
            proc.state = READY
            scheduler.on_arrival(proc, tick)


"""
Step 2a: Ask the scheduler whether every running task must leave. And for 
each free core, ask the scheduler which task runs next.
"""
def preempt_if_needed(cores: List[Optional[Process]], core_id: int,
                      scheduler: BaseScheduler, tick: int) -> None:
    """Send process back to ready queue if pre-emption needed"""
    running = cores[core_id]
    if running is None:
        return
    if scheduler.should_preempt(running, tick):
        running.state = READY
        scheduler.on_arrival(running, tick) #Reenter queue
        cores[core_id] = None

"""
Step 2b: Give a free core its next process
"""
def dispatch_if_idle(cores: List[Optional[Process]], core_id: int,
                     scheduler: BaseScheduler, tick:int,
                     last_pid_on_core: List[Optional[str]]) -> None:

    if cores[core_id] is not None: #All cores are busy
        return 0

    next_proc = scheduler.select_next(tick)
    if next_proc is None: #No next process in the queue
        return 0

    next_proc.state = RUNNING
    if next_proc.start_time is None:
        next_proc.start_time = tick
    cores[core_id] = next_proc

    return count_context_switch(core_id, next_proc.pid, last_pid_on_core)

def count_context_switch(core_id: int, new_pid: str,
                                last_pid_on_core: List[Optional[str]]) -> int:
    
    previous_pid = last_pid_on_core[core_id]
    last_pid_on_core[core_id] = new_pid
    if previous_pid is not None and previous_pid != new_pid:
        return 1
    return 0


"""
Step 3: Take a per-tick snapshot(data logging)
"""
def take_snapshot(tick: int, cores: List[Optional[Process]],
                  scheduler:BaseScheduler, terminated_pids: List[str]) -> TickSnapshot:

    """Record the state of every core"""
    running = {}
    for core_id in range(len(cores)): #Only keep busy cores in the snapshot
        if cores[core_id] is None:
            running[core_id] = None
        else:
            running[core_id] = cores[core_id].pid

    return TickSnapshot(
        tick = tick,
        running = running,
        ready_queue = scheduler.get_ready_pids(),
        terminated = list(terminated_pids)
    )


"""
Step 4a: Execute 1 tick and update the process's remaining time.
"""
def execute_one_tick(cores: List[Optional[Process]], tick:int, scheduler: BaseScheduler,
                     open_segments: List[Optional[GanttSegment]], 
                     segments: List[GanttSegment], terminated_pids: List[str]) -> None:

    for core_id in range(len(cores)):
        proc = cores[core_id]
        if proc is None:
            record_gantt_tick(core_id, IDLE, tick, open_segments, segments)
            continue

        proc.remaining_time -= 1
        scheduler.on_tick_run(proc, tick) #update scheduler's internal state for this process
        
        record_gantt_tick(core_id, proc.pid, tick, open_segments, segments)

        if proc.remaining_time == 0:
            proc.state = TERMINATED
            proc.finish_time = tick + 1
            terminated_pids.append(proc.pid)
            cores[core_id] = None


"""
Step 4b: Per-tick update of the Gantt chart.
"""
def record_gantt_tick(core_id: int, pid: str, tick:int,
                      open_segments: List[Optional[GanttSegment]],
                      segments: List[GanttSegment]) -> None:

    current_segment = open_segments[core_id]
    
    #same process is still running on this core, just extend the segment
    if current_segment is not None and current_segment.pid == pid:
        current_segment.end_time = tick + 1
        return

    #if a new process is running on this core, close the previous segment and start a new one
    new_segment = GanttSegment(core_id = core_id, pid = pid, start_time = tick, end_time = tick + 1)
    segments.append(new_segment)
    open_segments[core_id] = new_segment


"""
Step 5: Main loop, progress the tick by 1. Run one full simulation and return the result.
"""
def run_simulation(processes: List[Process], scheduler: BaseScheduler, num_cores: int = 1, max_ticks: int = 100000) -> SimulationResult:    

    validate_inputs(processes, num_cores)

    procs = copy.deepcopy(processes) #avoid modifying the original list of processes
    cores, last_pid_on_core, open_segments, segments, terminated_pids, snapshots = [],[],[],[],[],[]
    context_switches, tick = 0, 0
    for core_id in range(num_cores):
        cores.append(None)
        last_pid_on_core.append(None)
        open_segments.append(None)

    while len(terminated_pids) < len(procs):
        if tick > max_ticks:
            raise RuntimeError(f"Simulation exceeded {max_ticks} ticks. Possible infinite loop.")
        admit_arrivals(procs, scheduler, tick)
        for core_id in range(num_cores):
            preempt_if_needed(cores, core_id, scheduler, tick)
            context_switches += dispatch_if_idle(cores, core_id, scheduler, tick, last_pid_on_core)

        snapshots.append(take_snapshot(tick, cores, scheduler, terminated_pids))
        execute_one_tick(cores, tick, scheduler, open_segments, segments, terminated_pids)
        tick += 1

    #Last snapshot after all processes are terminated so that the GUI can show the final state of the system
    snapshots.append(take_snapshot(tick, cores, scheduler, terminated_pids))

    metrics = compute_metrics(procs, segments, num_cores, context_switches)

    return SimulationResult(
        algorithm = scheduler.name,
        num_cores = num_cores,
        segments = segments,
        snapshots = snapshots,
        processes = procs,
        #Next 2 lines are added to run tests because Ebi's metrics.py isnt merged onto this branch 
        metrics = metrics,
        context_switches = context_switches,
    )