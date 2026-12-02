"""
models.py - This file will act as the kernel that runs the jobs. 
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional

# Process states - constant, hence all caps
NEW = "NEW"
READY = "READY"
RUNNING = "RUNNING"
TERMINATED = "TERMINATED"
IDLE = "IDLE"

"""
Class for 1 singular process, used to initialize parameter for 
new processes and  modify current process's paramters as the task progresses.
"""
@dataclass
class Process:
    pid:str
    arrival_time:int
    burst_time: int
    nice: int = 0 #CFS priority index
    tickets: int = 10 #lottery
    remaining_time: int = field(init = False) #dont want to modify this value when creating object from this class
    vruntime: float = 0.0
    state: str = NEW #initialize new process state, new by default
    #Next 2 elements will be changed if the process runs. 
    #Hint to type = int; but can be nullable.
    start_time: Optional[int] = None 
    finish_time: Optional[int] = None 

    #automatically run when process is created
    def __post_init__(self) -> None:
        self.remaining_time = self.burst_time


"""
Coloured segment on the Gantt chart for 1 process.
"""
@dataclass
class GanttSegment:
    core_id: int #which core it is
    pid: str #process currently being run by this core
    start_time: int
    end_time: int

"""
Used for creating snapshot of the whole system at one tick.
"""
@dataclass
class TickSnapshot:
    tick: int
    running: Dict[int, Optional[str]] #stores core_pid: pid 
    ready_queue: List[str] #stores pid(s) in ascending order of future admittance
    terminated: List[str] #finished process pid(s)

"""
Everything one simulation run produces, handed to metrics and GUi
"""
@dataclass
class SimulationResult:
    algorithm: str
    num_cores: int
    segments: List[GanttSegment]
    snapshots: List[TickSnapshot]
    processes: List[Process]
    metrics: Dict[str, float]
    context_switches: int
