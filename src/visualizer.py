import plotly.graph_objects as go

# color for a task to choose from
COLOR_WHEEL = [
    "red",
    "orange",
    "yellow",
    "green",
    "blue",
    "indigo",
    "violet"
]
# if no task being used, grey default
IDLE_COLOR = "grey"

def build_gantt_chart(result):
    fig = go.Figure() # sets up the chart
    pid_colors = {} 
    seen = set() # using set to remove duplicates so no pid gets repeated in the legend

    for seg in result.segments:
        duration = seg.end_time - seg.start_time
        if duration <= 0:
            continue

        if seg.pid == "IDLE":
            color = IDLE_COLOR
        else:
            if seg.pid not in pid_colors:
                # then restart from the beginning of our color wheel if we have used up all colours
                color_index = len(pid_colors) % len(COLOR_WHEEL)
                pid_colors[seg.pid] = COLOR_WHEEL[color_index]
            color = pid_colors[seg.pid]

        # if pid has not been seen before add it to the legend
        show_in_legend = seg.pid not in seen
        seen.add(seg.pid)

        # when user hovers over segment, showcases clean information
        hover = (
            f"{seg.pid} (Core {seg.core_id})<br>" # <br> used to seperate the lines
            f"Tick {seg.start_time} to {seg.end_time} (duration: {duration})"
        )

        fig.add_trace(
            go.Bar(
                x=[duration],
                y=[f"Core {seg.core_id}"],
                base=[seg.start_time],
                orientation="h",
                name=seg.pid,
                legendgroup=seg.pid,
                showlegend=show_in_legend,
                text=[seg.pid],
                textposition="inside",
                insidetextanchor="middle",
                hovertext=[hover],
                hoverinfo="text",
                marker_color=color,
            )
        )

    # reversing the core labels, so that core 0 appears on the top rather than on the bottom
    core_labels = []
    for i in reversed(range(result.num_cores)):
        core_labels.append(f"Core {i}")

    fig.update_layout(
        title=f"CPU Scheduling Visualizer: {result.algorithm} ({result.num_cores} Cores)",
        barmode="overlay",
        xaxis_title="Time (Ticks)",
        yaxis_title="CPU Core",
        yaxis=dict(categoryorder="array", categoryarray=core_labels), # the top value in the graph is the last value given in core_labels, so reversing puts Core 0 at the top
        legend=dict(orientation="h", y=-0.5), # below graph (change to -VALUE to put below graph)
        height=max(260, 250 + result.num_cores * 60), # dynamically changing the size of the vertical space as more cores are added to ensure the graph doesn't become unreadable,
        margin=dict(t=64, b=90), # adds a margin to the top and bottom of the graph so that the title and legend don't get cut off
    )
    return fig

# results is dictionary of {algorithm_name: simulation_result}
# metric_key is the metrics we want to track
# y_label is used for title readibility for graph and y-axis 
def build_comparison_chart(results, metric_key, y_label):
    # index 0 is bar #1, index 1 is bar#2, and so forth
    names = [] # x-axis algorithm name (ex: "FCFS")
    values = [] # value of the metric (unrounded), which will be the height of bar as it's y-axis
    labels = [] # rounded text of metric placed above each bar for readability
    bar_colors = [] # colors using COLOR_WHEEL for each bar

    # enumarate is used to have a counter for COLOR WHEEL so that each bar can be colored properly
    for i, (algo_name, sim_result) in enumerate(results.items()):

        # get value of the metric that is requested
        val = sim_result.metrics[metric_key]

        # metrics.py stores cpu_utilization as 0.0 to 1.0, so converting to percent
        if metric_key == "cpu_utilization":
            val = val * 100
            labels.append(f"{val:.1f}%")
        else:
            labels.append(f"{val:.2f}")

        names.append(algo_name)
        values.append(val)
        bar_colors.append(COLOR_WHEEL[i % len(COLOR_WHEEL)])

    fig = go.Figure(
        go.Bar(
            x=names,
            y=values,
            text=labels,
            textposition="outside",
            cliponaxis=False,
            marker_color=bar_colors,
        )
    )

    fig.update_layout(
        title=f"Algorithm Comparison: {y_label}",
        xaxis_title="Algorithm",
        yaxis_title=y_label,
        height=380,
    )

    return fig