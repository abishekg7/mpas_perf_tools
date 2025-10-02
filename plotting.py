import matplotlib.pyplot as plt
import numpy as np


def shortern_timer_names(timers):
    timers_short = []
    for a in timers:
        b = a.split(r'_')
        timers_short.append('_'.join([d[0:4] for d in b]))
    return timers_short

def bar_chart_cpu_vs_gpu(timers, timings):
    
    
    x = np.arange(len(timers))  # the label locations
    width = 0.25  # the width of the bars
    multiplier = 0

    timers_short = shortern_timer_names(timers)
    # b=re.split(r'_',a)
    #timers_short ='_'.join([d[0:4] for d in b])

    fig, ax = plt.subplots(layout='constrained')


    for attribute, measurement in timings.items():
        offset = width * multiplier
        rects = ax.bar(x + offset, measurement, width, label=attribute)
        multiplier += 1


    speedup = [f"{(v2/v1):.1f}x" if v1 != 0 else "inf" for v1, v2 in zip(timings['GPU'], timings['CPU'])]


    ax.bar_label(rects, labels=speedup, padding=3)

    # Add some text for labels, title and custom x-axis tick labels, etc.
    ax.set_ylabel('Time (s)')
    ax.set_title('Total dycore kernel time [Global 30 km, 55 levels, 3600 time steps]')
    ax.set_xticks(x + width, timers_short)
    ax.legend(['GPU - 4 MPI tasks. 1 GPU/task','CPU - 128 MPI tasks'],loc='upper right', ncols=1)
    plt.xticks(rotation=45, ha='right')

    #plt.savefig('destination_path.eps', format='eps')
    #fig.savefig('myimage.png', format='png', dpi=900)
    fig.savefig('plot1.pdf', format='pdf', dpi=900)


def plot