"""Bound interior silence in Pocket speech without time stretching syllables."""


def shorten_gaps(x, rate):
    import numpy as np

    window = rate // 100
    n = len(x) // window
    rms = np.sqrt(np.mean(x[:n*window].reshape(n, window)**2, axis=1))
    spoken = np.flatnonzero(rms > .002)
    chunks = []
    cursor = 0
    for a, b in zip(spoken, spoken[1:]):
        if b-a <= 80:
            continue
        # Retain 320 ms on either side, including weak consonants and breaths.
        left = (a+33)*window
        right = (b-32)*window
        ramp = np.linspace(0, 1, window)
        chunks.append(x[cursor:left-window])
        chunks.append(x[left-window:left]*(1-ramp) + x[right:right+window]*ramp)
        cursor = right+window
    chunks.append(x[cursor:])
    return np.concatenate(chunks)
