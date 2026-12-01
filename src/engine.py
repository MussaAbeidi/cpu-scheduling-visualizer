"""
engine.py - This file implements the logic for a scheduling
    simulation loop. Progress is measured in "ticks" and 
    each of them is a point where metrics are updated. 


    Every tick, the engine does the same 5 steps in order:
        1. Admit processes whose arrival_time matches the current tick value.
        2. Ask the scheduler whether every running task must leave. And for 
            each free core, ask the scheduler which taskruns next.
        3. Refresh metrics for which task is running, waiting, done.
        4. Execute 1 unit of work.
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
from src.schedulers import BaseScheduler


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
        if proc.burst < 1:
            raise ValueError("Atleast 1 unit of burst time is needed!")
        if proc.arrival_time < 0:
            raise ValueError("Arrival time cannot be negative")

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

    next.proc_state = RUNNING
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


