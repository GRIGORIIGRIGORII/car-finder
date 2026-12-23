"""Map the original animation and sound cues to six equal shots."""
from bisect import bisect_right

FPS = 30
SHOT = 5
CUES = (0, 7, 13, 23, 31, 39, 45)
CUTS = range(SHOT, SHOT * (len(CUES) - 1), SHOT)
DURATION = CUTS.stop


def animation_time(seconds):
    index = int(seconds // SHOT)
    fraction = (seconds % SHOT) / SHOT
    start, end = CUES[index:index + 2]
    return index, start + fraction * (end - start)


def sound_time(cue):
    index = bisect_right(CUES, cue) - 1
    start, end = CUES[index:index + 2]
    return SHOT * (index + (cue - start) / (end - start))
