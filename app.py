import streamlit as st
import time 
import pandas as pd
from src.runner import VALID_ALGORITHMS, run_single_algorithm, run_batch_comparison
from src.visualizer import build_gantt_chart, build_comparison_chart
from src.workloads import PRESETS, get_workload
from src.models import GanttSegment,Process, SimulationResult

#set app to take the full width of the screen.
st.set_page_config(layout = "wide") #https://docs.streamlit.io/develop/api-reference/configuration/st.set_page_config


#for creating a list of processes in order of arrival time, so that the user sees P1, P2, P3 etc. in the Gantt chart and tables rather than random names like P7, P3, P1 etc. which is confusing
def arrival_time_of(proc):
    return proc.arrival_time

#returns a snapshot of the updated Gantt Chart at the selected tick after the run
def clip_result_to_tick(result, tick):
    visible_segments = []
    for seg in result.segments:
        if seg.start_time >= tick:
            continue
        end_time = seg.end_time
        if end_time > tick:
            end_time = tick #cut the segment off at the selected tick
        visible_segments.append(GanttSegment(core_id = seg.core_id, pid = seg.pid, start_time = seg.start_time, end_time = end_time))

    return SimulationResult(
        algorithm = result.algorithm,
        num_cores = result.num_cores,
        segments = visible_segments,
        snapshots = result.snapshots,
        processes = result.processes,
        metrics = result.metrics,
        context_switches = result.context_switches
    )   

#draw the Gantt chart up to the selected tick
def draw_gantt(result, up_to_tick, box, key):
    total_ticks = len(result.snapshots) - 1
    fig = build_gantt_chart(clip_result_to_tick(result, up_to_tick))
    fig.update_xaxes(range = [0, total_ticks]) #keep the x-axis a fixed length
    box.plotly_chart(fig, width = "stretch", key = key)


st.title("CPU Scheduling Algorithm Visualizer")

#resetting the app to its initial state, clearing all session state variables
def reset_app():
    all_keys = list (st.session_state.keys())
    for key in all_keys:
        del st.session_state[key]

# adding the side bar controls for the simulation settings
st.sidebar.header("Settings")
st.sidebar.button("Reset", on_click = reset_app) #https://docs.streamlit.io/develop/api-reference/widgets/st.button - for reset button behavior
mode = st.sidebar.radio("Task Input", ["Preset", "Manual"], key = "mode", horizontal = True)

algorithm = st.sidebar.selectbox(
    "Scheduling Algorithm", # title
    VALID_ALGORITHMS, # options
    key = "algorithm"
)


#at the entry point give the user an option to go with preset workload or enter it manually
if mode == "Preset":
    workload = st.sidebar.selectbox("Workload Presets", PRESETS, key = "workload")
    num_tasks = st.sidebar.slider("Number of Tasks", min_value = 3, max_value = 20, value = 10, key = "preset_num_tasks")
    processes = get_workload(workload, num_tasks = num_tasks)

else:
    num_tasks = st.sidebar.slider("Number of Tasks", min_value = 1, max_value = 10, value = 3, key = "manual_num_tasks")
    st.sidebar.caption("PIDs are given in order of arrival - the earliest task becomes P1")
    processes = []
    for i in range(num_tasks):
        with st.sidebar.expander(f"Task {i + 1}", expanded = (i == 0)):
            arrival = st.slider("Arrival Time", min_value = 0, max_value = 30, value = i * 2, key = f"arrival_{i}")
            burst = st.slider("Burst Time", min_value = 1, max_value = 20, value = 4, key = f"burst_{i}")
        processes.append(Process(f"T{i + 1}", arrival_time = arrival, burst_time = burst))


#nextfew lines renumber the processes in order of arrival time, so that the user sees P1, P2, P3 etc. in the Gantt chart and tables rather than random names like P7, P3, P1 etc. which is confusing
processes = sorted(processes, key = arrival_time_of)
numbered_processes = []
for i in range(len(processes)):
    p = processes[i]
    numbered_processes.append(Process(f"P{i + 1}", p.arrival_time, p.burst_time, p.nice, p.tickets))
processes = numbered_processes

#only offer as many cores as there are tasks, extra cores will always be idle
max_cores = min(8, len(processes))
if "num_cores" not in st.session_state:
    st.session_state["num_cores"] = min(2, max_cores)
if st.session_state["num_cores"] > max_cores:
    st.session_state["num_cores"] = max_cores #task count dropeed so pull down the core count to match
if max_cores == 1:
    num_cores = 1
    st.sidebar.write ("CPU cores: 1")
else:
    num_cores = st.sidebar.slider("CPU Cores", min_value = 1, max_value = max_cores, key = "num_cores")


# only showing the quantum slider when round robin is chosen
# declared quantum outside of if statement as it can be used for tab2 (comparison), and will crash if doesn't exist
quantum = 2
if algorithm in ["RR", "Lottery"]: # both RR and Lottery require a quantum value to be set
    quantum = st.sidebar.slider("Time Quantum (Ticks)", min_value = 1, max_value = 10, value = 2, key = "quantum") 

# this controls the speed (ticks per second) during the step by step animation that is playing
 #https://docs.streamlit.io/develop/api-reference/widgets/st.slider - for editing the min, max and step values for the slider, also need to use floats
speed = st.sidebar.slider("Playback Speed (Ticks/Sec)", min_value = 0.5, max_value = 10.0, step = 0.5, key = "speed")

# getting the real list of processes from workload.py based on the user's settings
#processes = get_workload(workload, num_tasks=num_tasks)

#st.caption(f"Live simulation ({algorithm}, {num_cores} cores, {workload}, {num_tasks} tasks)")
#result = run_single_algorithm(processes, algorithm, num_cores, quantum)

task_list = []
for p in processes:
    task_list.append((p.pid, p.arrival_time, p.burst_time))
current_settings = (algorithm, num_cores, quantum, tuple(task_list))

if st.sidebar.button("Run Simulation", type = "primary"): #https://docs.streamlit.io/develop/api-reference/widgets/st.button - styling the button
    #https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state - for storing the settings when Run Simulation is clicked, better UX
    st.session_state["result"] = run_single_algorithm(processes, algorithm, num_cores, quantum) 
    st.session_state["ran_with"] = current_settings
    st.session_state["ran_processes"] = processes
    st.session_state["ran_quantum"] = quantum
    st.session_state["needs_live_play"] = True #animate on click
    if "inspect_tick" in st.session_state:
        del st.session_state["inspect_tick"] #resetting the tick slider to 0 when the user clicks Run Simulation again, new run might have different total ticks

if "result" not in st.session_state: #this is the first session
    st.info("Choose your settings and click **Run Simulation** to get started.") #https://docs.streamlit.io/develop/api-reference/status/st.info - UI message
    st.stop() #https://docs.streamlit.io/develop/api-reference/execution-flow/st.stop - stops the rest of the code from running until the user clicks Run Simulation
result = st.session_state["result"]
if st.session_state["ran_with"] != current_settings:
    st.warning("Setting have been changed since the last run. Press **Run Simulation to update the results**")
st.caption(f"Showing: {result.algorithm}, {result.num_cores} cores, {len(result.processes)} tasks")



# drawing a one tick freeze-frame showing all 4 process states side by side
# process is needed in order to find out what pid is in the NEW state
def show_snapshot(snap, processes):
    st.subheader(f"Tick {snap.tick}")

    # collect pids currently on a core so we can figure out which tasks are still NEW
    running_pids = []
    for pid in snap.running.values():
        if pid is not None:
            running_pids.append(pid)

    new_pids = []
    for p in processes:
        # if not in RUNNING, READY or TERMINATED then it is in the NEW state
        if p.pid not in running_pids and p.pid not in snap.ready_queue and p.pid not in snap.terminated:
            new_pids.append(p.pid)

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.markdown("**New**")
        st.write(", ".join(new_pids) if new_pids else "None")

    with c2:
        st.markdown("**Ready**")
        st.write(", ".join(snap.ready_queue) if snap.ready_queue else "Empty")

    with c3:
        st.markdown("**Running**")
        for core_id, pid in snap.running.items():
            label = pid if pid is not None else "IDLE"
            st.write(f"Core {core_id}: {label}")

    with c4:
        st.markdown("**Terminated**")
        st.write(", ".join(snap.terminated) if snap.terminated else "None")

tab1, tab2, tab3 = st.tabs(["Simulator", "Compare Algorithms", "Process Details"])

with tab1:

    max_tick = len(result.snapshots) - 1

    play_clicked = st.button("View Live")
    play_now = play_clicked or st.session_state.get("needs_live_play", False)

    metrics_box = st.empty()
    gantt_box = st.empty()

    st.divider()
    st.subheader("Process Lifecycle Viewer") 

    if max_tick > 0:
        selected_tick = st.slider("Inspect Tick", min_value = 0, max_value = max_tick, value = max_tick, key = "inspect_tick")
    else:
        selected_tick = 0

    snapshot_box = st.empty()

    if play_now:
        st.session_state["needs_live_play"] = False #resetting the live play flag so that it doesn't keep playing on every rerun
        metrics_box.info("Live simulation in progress, please wait...")
        for snap in result.snapshots:
            #+1 so the bar for the tick being shown is already drawn
            draw_gantt(result, min(snap.tick + 1, max_tick), gantt_box, key = f"live_gantt_{snap.tick}")
            with snapshot_box.container():
                show_snapshot(snap, result.processes)
            time.sleep(1.0 / speed)

# placing the 4 main summary metrics side by side in one row for the user
with metrics_box.container():

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Average Turnaround Time", f"{result.metrics['avg_turnaround']:.2f} ticks")
    col2.metric("Average Wait Time", f"{result.metrics['avg_wait']:.2f} ticks")
    col3.metric("Average Proportional Fairness", f"{result.metrics['avg_prop_fairness']:.2f}")
    col4.metric("CPU Utilization", f"{result.metrics['cpu_utilization'] * 100:.1f}%")
    
    # Given for concept memo feedback
    st.caption("Proportional Fairness = Turnaround Time / Burst Time (1.0 is ideal). Response time equals turnaround time.")

draw_gantt(result, min(selected_tick + 1, max_tick), gantt_box, key = "inspected_gantt")
with snapshot_box.container():
        show_snapshot(result.snapshots[selected_tick], result.processes)


with tab2:
    st.subheader("Compare All Algorithms")

    selected_algorithms = st.multiselect(
        "Algorithms to Compare",
        VALID_ALGORITHMS,
        default=VALID_ALGORITHMS
    )

    # warning user if the user does not selecct at least one algorithm
    if not selected_algorithms:
        st.warning("Pick at least one algorithm to compare!")
    else:

        # running all the selected algorithms on the same tasks, cores and time slice
        algo_results = run_batch_comparison(st.session_state["ran_processes"], selected_algorithms, result.num_cores, st.session_state["ran_quantum"])

        # each dictionary in this list becomes one row in our comparison table
        table_rows = []
        for name, res in algo_results.items():
            table_rows.append({
                "Algorithm": name,
                "Average Turnaround": round(res.metrics["avg_turnaround"], 2),
                "Average Wait": round(res.metrics["avg_wait"], 2),
                "Average Proportional Fairness": round(res.metrics["avg_prop_fairness"], 2),
                "Max Proportional Fairness": round(res.metrics["max_prop_fairness"], 2),
                "CPU Utilization (%)": round(res.metrics["cpu_utilization"] * 100, 1),
                "Context Switches": int(res.metrics["context_switches"]),
            })

        # convert the list of rows into a pandas table and display it without the 0, 1, 2 index column
        comparison_table = pd.DataFrame(table_rows)
        st.dataframe(comparison_table, use_container_width=True, hide_index=True)


        # put the 4 comparison bar charts into a 2x2 grid (two rows of two columns) rather than having it all in one above each other which will get messy and is not clean for the user
        top_left, top_right = st.columns(2)
        with top_left:
            turnaround_chart = build_comparison_chart(algo_results, "avg_turnaround", "Average Turnaround Time (Ticks)")
            st.plotly_chart(turnaround_chart, use_container_width=True)
        with top_right:
            wait_chart = build_comparison_chart(algo_results, "avg_wait", "Average Wait Time (Ticks)")
            st.plotly_chart(wait_chart, use_container_width=True)
        bottom_left, bottom_right = st.columns(2)
        with bottom_left:
            fairness_chart = build_comparison_chart(algo_results, "avg_prop_fairness", "Average Proportional Fairness")
            st.plotly_chart(fairness_chart, use_container_width=True)
        with bottom_right:
            cpu_chart = build_comparison_chart(algo_results, "cpu_utilization", "CPU Utilization (%)")
            st.plotly_chart(cpu_chart, use_container_width=True)

with tab3:
    st.subheader(f"Per-Process Breakdown ({result.algorithm})")

    # turning each finished process object into one row for the table
    process_rows = []
    for p in result.processes:
        # skip any unfinished process so subtracting None doesn't crash the math
        if p.finish_time is None:
            continue

        turnaround = p.finish_time - p.arrival_time
        wait = turnaround - p.burst_time
        prop_fairness = turnaround / p.burst_time

        process_rows.append({
            "PID": p.pid,
            "Arrival": p.arrival_time,
            "Burst": p.burst_time,
            "Nice": p.nice,
            "Tickets": p.tickets,
            "Start": p.start_time,
            "Finish": p.finish_time,
            "Turnaround": turnaround,
            "Wait": wait,
            "Proportional Fairness": round(prop_fairness, 2),
        })

    process_table = pd.DataFrame(process_rows)
    st.dataframe(process_table, use_container_width=True, hide_index=True)

    # index=False stops pandas from adding an extra 0, 1, 2 column in the exported file
    csv_text = process_table.to_csv(index=False)
    st.download_button(
        label="Download Process Metrics (CSV)",
        data=csv_text,
        file_name=f"{result.algorithm.lower()}_processes.csv",
        mime="text/csv",
    )
