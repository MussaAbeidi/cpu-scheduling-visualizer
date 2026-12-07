# Detailed Functionality Document
**Course:** COMP 3659 — Operating Systems (Fall 2026)  
**Project:** Programming Project 2 — CPU Scheduling Algorithm Visualizer  
**Team Members:** Mussa Abeidi, Ebi Obuma, Parth Satikumar  


## 1. Purpose & Project Overview

Our CPU Scheduling Algorithm Visualizer is an interactive Python application built using Streamlit for us to be able to demonstrate how an operating system (OS) schedules process across a variable amount of CPU cores. We do this by using Gantt charts, showcasing a live process lifecycle viewer, and comparing an algorithm against another on specific metrics. Additionally, we showcase how processes move from the different states. From creation (**New**), into the **Ready Queue**, onto a CPU core (**Running**), and finally to **Terminated**.

The goal for this project was to make the theoretical concepts we learned in OS such as context switching, multi-core parallelism, scheduling fairness algorithms visible and experiment with which makes it much easier to understand it. Since Python handles the low-level memory management for us, we put more of a focus towards building a modular tick based simulation engine and supporting a variety of scheduling algorithm and comparing them across varied workloads.



## 2. Core System Functionality

### 2.1 User Adjustable Settings and Workload Presets

Our application provides a interactive web interface built using Streamlit and Plotly (specific files: `app.py`, `src/visualizer.py`). As opposed to testing on a stingle static settings, we have added sidebar settings for the user to be able to change and test CPU visualizer. We have added:

* **Scheduling Algorithm:** Select a specific algorithm and/or multiple for when you are comparing them.
* **Number of CPU Cores:** You can change the number of cores from `1` to `8` cores to demonstrate both single-core concurrency and multi-core parallelism.
* **Workload Presets (Task Lengths & Arrival Patterns):** We also make it so that rather than manually typicing burst times for every task, the user can pick from four presets:
  * `short_heavy`: Heavy amount of short CPU bursts (1–5 ticks) arriving over ticks 0–20.
  * `long_heavy`: Heavy amount of long CPU bursts (10–30 ticks) arriving over ticks 0–20.
  * `mixed`: 70% short, higher-priority tasks (burst 1–4, `nice = -5`, `tickets = 20`) and 30% long, lower-priority tasks (burst 15–30, `nice = 5`, `tickets = 5`).
  * `staggered`: Bursty arrivals in waves of 3 tasks every 10 ticks (burst 2–12).
* **Number of Tasks:** Can be adjusted from `0.5` to `10` tasks per simulation.
* **Time Quantum:** Can be adjusted from `1` to `10` ticks when using algorithms that require the quantum value (Round Robin and Lottery).
* **Execution Playback Speed:** Can be adjusted from `1` to `10` ticks per second for the step-by-step lifecycle animation.

### 2.2 Core Scheduling Algorithms
All six algorithms plug into the same simulation engine through one shared interface (`src/schedulers/base.py`). Every scheduler answers the same five questions: `on_arrival` (store a ready process), `select_next` (pick who runs on a free core), `should_preempt` (should the running process be removed), `on_tick_run` (bookkeeping after each tick of work) and `get_ready_pids` (the ready queue in pick order, for the GUI). Because the engine only calls these five methods, it never needs to know which algorithm it is running.

* **First Come, First Served (FCFS)** (`fcfs.py`): Non-preemptive. Processes are served in the order they entered the ready queue, using a `deque` so adding and removing from either end is O(1). Once a process starts, it runs until it finishes.
* **Shortest Job First (SJF)** (`sjf.py`): Non-preemptive. When a core becomes free, the waiting process with the smallest burst time runs. Ties go to the process that arrived first, then to the lower PID, so results are always repeatable.
* **Shortest Remaining Time First (SRTF / PSJF)** (`srtf.py`): The preemptive version of SJF. It reuses SJF's code but ranks processes by `remaining_time`. Every tick, if a waiting process has strictly less work left than the running one, the running process is sent back to the ready queue. On a tie, the running process keeps the core to avoid a pointless context switch.
* **Round Robin (RR)** (`rr.py`): Processes wait in a first-in, first-out deque and take turns running for one time quantum. When a process uses up its quantum and another process is waiting, it is preempted and sent to the back of the queue. If no one is waiting, it keeps the core to avoid a pointless context switch.
* **Completely Fair Scheduler** (`cfs.py`): Each process has a virtual runtime that grows by 1024 / weight every tick it runs, where weight = 1024 / 1.25^nice, so higher-priority processes (lower nice) gain virtual runtime more slowly and get more CPU time. A min-heap always picks the lowest virtual runtime next. A running process is only preempted after a minimum granularity (default 2 ticks), and new arrivals start at the lowest virtual runtime in the queue so they cannot starve older processes.
* **Lottery Scheduling** (`lottery.py`, optional feature, see Section 3): Each process holds tickets, and a free core picks its next process by random draw weighted by ticket count, so each process's share of the CPU matches its share of the tickets over time. The winner runs for one time quantum before a new draw. Draws use a fixed seed, so the same workload always produces the same schedule.

### 2.3 Simulation Engine

The engine (`src/engine.py`) is a discrete, tick-based simulation of multi-core CPU scheduling. Time advances in whole ticks; tick *t* represents the interval from *t* to *t + 1*. Every tick, the engine performs the same five steps:

1. **Admit:** processes whose arrival time has come move from **New** to **Ready** and are handed to the scheduler. Tasks arriving at the same tick are admitted in input order.
2. **Preempt and dispatch:** for each core, the scheduler is asked whether the running process should be preempted (it goes back to **Ready**). Any free core then asks the scheduler for its next process, which moves to **Running**.
3. **Snapshot:** the state of every core, the ready queue and the terminated list is recorded for the Process Lifecycle Viewer.
4. **Execute:** every busy core performs one unit of work. A process whose remaining time reaches 0 moves to **Terminated**, and its core is freed.
5. **Advance:** the tick increases by 1 until every process has terminated.

Key design decisions:
* **Algorithm-independent:** the engine never contains algorithm-specific logic. All decisions come from the scheduler through the five-method interface, so new algorithms can be added without changing the engine.
* **Multi-core:** each core is a slot holding one process or nothing. Cores are checked in order each tick, so a preempted task may resume on a different core (migration).
* **Gantt chart recording:** each core's work is recorded as segments. Consecutive ticks of the same process are merged into one bar, and empty cores are recorded as `IDLE` bars.
* **Context switches:** counted when a core starts a process different from the last one it ran. A core's very first process is not counted.
* **Timing fields:** `start_time` is set only on a process's first dispatch, so it is not overwritten when the process resumes after preemption; `finish_time` is `tick + 1`.
* **Safety:** inputs are validated before the run (at least 1 core and 1 process, burst time ≥ 1, no negative arrival times); the caller's process list is deep-copied so it is never modified; and a `max_ticks` limit (100,000) stops a faulty scheduler from looping forever.
* **Output:** each run returns one `SimulationResult` containing the Gantt segments, one snapshot per tick (plus a final one), the finished processes, the context-switch count and the metrics from `src/metrics.py`.

### 2.4 Visualizations & Output Views
Our GUI showcases three seperate tabs:


* **Tab 1 Simulator:** This tab displays the top level summary metrics, showcases a color coded multi-core Gantt chart with hover tooltips, and the **Process Lifecycle Viewer**. Additionally, users can either chose a specific tick they wish to see and the states each process is in or let it play out live so the user can see the progression from start to end.

* **Tab 2 Compare Algorithms:** This tab runs all of the algorithms chosen by the user on the same exact workload (which has been seperated and isolated through the use of `copy.deepcopy` and fresh scheduler instances in `src/runner.py`) to prevent data from one process going onto the next one. Then it will display a comparison table of the algorithms.

* **Tab 3 Process Details:** This tab will showcase a per-process breakdown table (PID, Arrival, Burst, Nice, Tickets, Start, Finish, Turnaround, Wait, Proportional Fairness). Additionally, it has a CSV download option, to be able to download it.

### 2.5 Summary Metrics & Fairness Definition
Metrics are calculated in `src/metrics.py` at the end of every run:

* **Turnaround Time:** Calculted as `finish_time - arrival_time`. Total time from the moment it arrives to when it finishes.

* **Wait Time:** Calculated as `turnaround_time - burst_time`. The time it takes waiting for the CPU to run the task.

* **Proportional Fairness (Slowdown):** Calculated as `turnaround_time / burst_time`. Both the average and the max were calculated and showcased.
* **Response Time Assumption:** Because simulated tasks are purely CPU-bound with no interactive I/O replies, **response time is treated as equal to turnaround time**, and proportional fairness serves as our primary fairness indicator across mixed job lengths.
* **CPU Utilization & Context Switches:** CPU utilization measures the percentage of total available core-ticks spent executing processes rather than sitting `IDLE`. As for context switches, it counts how many times a core switches from one PID to a different PID.


## 3. Optional Additional Features

For things that were listed outside of our scope (concept memo), it will be listed in a seperate section. These features are:


* **Lottery Scheduling (`src/schedulers/lottery.py`):** 
We implemented lottery scheduling as our sixth algorithm. It is a proportional-share scheduler: instead of always picking the process at the front of a queue, it picks the next process by random draw.

* **Multi Algorithm Comparison Dashboard & CSV Export:** We added the ability to compare multiple algorithms all against each other to give the users a better understanding of the CPU scheduling. As well as having the ability to download a a CSV file of the per process breakdown that we made on Tab 3 of our GUI.

### Time-Permitting Optional Features Not Yet Gotten To: 

* **Multithreading within Scheduled Tasks:** This feature has not been implemented as our simulated unit is modeled as a single threaded process that uses one core at a time.
* **Configurable Serial vs. Parallel Task Portions:** As an addition to multithreading, we wanted to add this feature. However, this was not implemented as we wanted to spend the time making sure our main algorithms + our additional one (lottery) worked correctly and cleanly.



## 4. Known Limitations

* **No Waiting / Blocked State (CPU-Bound Only):** We do not have or track a **WAITING** state for when there is. an I/O interrupt or lock waits. Thisis because our simulator models only CPU-bound bursts with no interrupts so only the other four states are shown (**New, Ready, Running, Terminated**) are needed.
* **Zero-Cost Context Switches & No Core Affinity:** For context switches, they are counted and displayed as a metric, however switching processes does not consume any extra ticks and a preempted task can resume on any core that is free without cost.

* **Live View:** When clicking on the **View Live** replay in Tab 1, if the user were to change any sidebar setting slider mid run, it would re run the app as that is a part of Streamlit's execution model. Where if a user interacts with an interactable feature it reruns the code from top to bottom. 