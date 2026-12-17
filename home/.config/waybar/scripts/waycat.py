#!/usr/bin/env python3
"""CPU animation for https://github.com/CarloCattano/waycat's Waycat.ttf."""
import signal
import time

def sample():
    with open('/proc/stat') as stats:
        ticks = list(map(int, stats.readline().split()[1:9]))
    return sum(ticks), ticks[3] + ticks[4]

def animate():
    previous, idle = sample()
    quiet = 0
    while True:
        total, current_idle = sample()
        elapsed = total - previous
        load = max(0, min(1, 1 - (current_idle - idle) / elapsed)) if elapsed > 0 else 0
        previous, idle = total, current_idle
        quiet = quiet + 1 if load < 0.02 else 0
        sleeping = quiet >= 4
        frames = 'GHIJKLMN' if sleeping else 'ABCDE'
        delay = 0.25 if sleeping else max(0.05, 1 / (4 + 100 * load))
        for frame in frames:
            print(frame, flush=True)
            time.sleep(delay)

if __name__ == '__main__':
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    animate()
