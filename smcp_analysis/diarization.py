"""
diarization.py — who spoke when, on onnxruntime + numpy only.

Built for VHF, which is half-duplex: one station transmits at a time and
releases the key before the other answers. So instead of the general-purpose
recipe (overlapping speakers, votes between windows) this one

  1. finds speech with pyannote segmentation-3.0, cutting at every pause and at
     every speaker change the network sees,
  2. takes one WeSpeaker voiceprint per piece of speech,
  3. clusters the voiceprints, weighting longer pieces more,
  4. smooths the sequence: changing speaker costs more after a short pause than
     after a long one, and after OVER or OUT it is staying that costs. That is
     what the prowords mean, and it is only a prior: a clear voiceprint wins.

Written out here rather than taken from a packaged library because Windows
Smart App Control blocks sherpa-onnx's unsigned DLL and pyannote.audio needs a
gated account token.

Models: pyannote segmentation-3.0 (MIT), WeSpeaker VoxCeleb CAM++-LM.
"""

from __future__ import annotations

import numpy as np

SR = 16000
WIN = 10 * SR
HOP = 5 * SR
# Segmentation output geometry, from the model's own metadata.
FRAME_SHIFT, FRAME_SIZE = 270, 991
# Powerset classes: silence, {1}, {2}, {3}, {1,2}, {1,3}, {2,3}
POWERSET = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1],
                     [1, 1, 0], [1, 0, 1], [0, 1, 1]], dtype=np.float32)
PAUSE_S = 0.2              # silence that separates two pieces of speech
MIN_PIECE_S = 0.25         # shorter pieces cannot be voiceprinted
# Shorter pieces give unreliable voiceprints: they are not used to count
# speakers, and a speaker needs at least MIN_SPEAKER_S of speech to be counted.
MIN_CLUSTER_S = 1.0
MIN_SPEAKER_S = 2.0
# Cosine distance below which two voiceprints count as one speaker.
THRESHOLD = 0.5
SWITCH_COST = 0.3          # cost of a speaker change with no pause at all...
SWITCH_DECAY_S = 0.5       # ...fading as the pause gets longer
STAY_COST = 0.15           # cost of the same speaker going on after OVER / OUT


def _mel_filters(n_fft=512, n_mels=80, low=20.0, high=SR / 2):
    mel = lambda f: 1127.0 * np.log(1.0 + f / 700.0)
    edges = np.linspace(mel(low), mel(high), n_mels + 2)
    bins = mel(np.arange(n_fft // 2) * SR / n_fft)
    up = (bins - edges[:-2, None]) / (edges[1:-1] - edges[:-2])[:, None]
    down = (edges[2:, None] - bins) / (edges[2:] - edges[1:-1])[:, None]
    return np.maximum(0.0, np.minimum(up, down)).astype(np.float32)


_MEL = _mel_filters()
_WINDOW = np.hanning(400) ** 0.85          # Kaldi "povey" window


def fbank(x):
    """Kaldi-compatible 80-bin log-mel features, mean-normalised."""
    x = np.asarray(x, dtype=np.float32) * 32768.0
    n = 1 + (len(x) - 400) // 160
    if n < 1:
        return np.zeros((0, 80), np.float32)
    frames = x[np.arange(400) + 160 * np.arange(n)[:, None]]
    frames = frames - frames.mean(axis=1, keepdims=True)
    frames = np.concatenate([frames[:, :1] * 0.03,
                             frames[:, 1:] - 0.97 * frames[:, :-1]], axis=1)
    power = np.abs(np.fft.rfft(frames * _WINDOW, 512)[:, :256]) ** 2
    feats = np.log(np.maximum(power @ _MEL.T, np.finfo(np.float32).eps))
    return (feats - feats.mean(axis=0)).astype(np.float32)


def cluster(emb, threshold=THRESHOLD, num=0):
    """Average-linkage agglomerative clustering on cosine distance."""
    n = len(emb)
    labels = np.arange(n)
    if n < 2:
        return labels
    d = 1.0 - emb @ emb.T
    np.fill_diagonal(d, np.inf)
    size = np.ones(n)
    for left in range(n, 1, -1):
        i, j = np.unravel_index(np.argmin(d), d.shape)
        if (num and left <= num) or (not num and d[i, j] > threshold):
            break
        merged = (d[i] * size[i] + d[j] * size[j]) / (size[i] + size[j])
        d[i], d[:, i] = merged, merged
        d[i, i] = np.inf
        d[j], d[:, j] = np.inf, np.inf
        size[i] += size[j]
        labels[labels == j] = i
    return np.unique(labels, return_inverse=True)[1]


def _pieces(samples, seg):
    """Speech cut at pauses and at speaker changes: [(start, end)] in seconds."""
    total = len(samples) // FRAME_SHIFT + 1
    track = np.zeros(total, dtype=np.int64)      # 0 = silence, else window*4 + local speaker
    centrality = np.full(total, np.inf)
    for w, start in enumerate(range(0, max(len(samples) - HOP, 1), HOP)):
        chunk = samples[start:start + WIN]
        logits = seg.run(None, {"x": np.pad(chunk, (0, WIN - len(chunk)))[None, None]})[0][0]
        act = POWERSET[logits.argmax(axis=-1)]
        local = np.where(act.any(axis=1), act.argmax(axis=1) + 1 + 4 * w, 0)
        first = round(start / FRAME_SHIFT)
        end = min(first + len(local), total)
        local = local[:end - first]
        # Each frame is read from the window it sits most centrally in.
        dist = np.abs(np.arange(first, end) - (first + WIN / FRAME_SHIFT / 2))
        better = dist < centrality[first:end]
        track[first:end][better] = local[better]
        centrality[first:end][better] = dist[better]

    out, offset = [], FRAME_SIZE / 2 / SR
    edges = np.flatnonzero(np.diff(track, prepend=0, append=0))
    for a, b in zip(edges[:-1], edges[1:]):
        if track[a] == 0:
            continue
        s, e = a * FRAME_SHIFT / SR + offset, b * FRAME_SHIFT / SR + offset
        if out and s - out[-1][1] < PAUSE_S and (
                out[-1][2] == track[a] or out[-1][2] // 4 != track[a] // 4):
            out[-1][1] = e                       # same local speaker, or a window seam
            out[-1][2] = track[a]
        else:
            out.append([s, e, track[a]])
    return [(s, e) for s, e, _ in out if e - s >= MIN_PIECE_S]


def _refine(vecs, weight, labels, gaps, handed_over):
    """Duration-weighted centroids, then the cheapest speaker sequence; repeat."""
    k = labels.max() + 1
    for _ in range(20):
        cent = np.stack([(vecs * (weight * (labels == c))[:, None]).sum(axis=0)
                         for c in range(k)])
        cent /= np.maximum(np.linalg.norm(cent, axis=1, keepdims=True), 1e-9)
        cost = 1.0 - vecs @ cent.T
        total, back = cost[0].copy(), []
        for i in range(1, len(vecs)):
            if handed_over[i]:
                move = STAY_COST * np.eye(k)
            else:
                move = SWITCH_COST * np.exp(-gaps[i] / SWITCH_DECAY_S) * (1 - np.eye(k))
            step = total[:, None] + move
            back.append(step.argmin(axis=0))
            total = step.min(axis=0) + cost[i]
        new = [int(total.argmin())]
        for b in reversed(back):
            new.append(int(b[new[-1]]))
        new = np.array(new[::-1])
        if len(np.unique(new)) < k or (new == labels).all():
            break                                # settled, or a speaker would vanish
        labels = new
    return labels


def diarize(samples, seg_path, emb_path, num_speakers=0, threshold=THRESHOLD,
            handovers=()):
    """-> [{"start", "end", "speaker"}] in seconds, sorted by start.

    `handovers`: times at which a spoken OVER or OUT ended (from the words)."""
    import onnxruntime as ort
    samples = np.asarray(samples, dtype=np.float32)
    pieces = _pieces(samples, ort.InferenceSession(
        str(seg_path), providers=["CPUExecutionProvider"]))
    if not pieces:
        return []
    emb = ort.InferenceSession(str(emb_path), providers=["CPUExecutionProvider"])
    vecs = []
    for s, e in pieces:
        v = emb.run(None, {"feats": fbank(samples[int(s * SR):int(e * SR)])[None]})[0][0]
        vecs.append(v / np.linalg.norm(v))
    vecs = np.stack(vecs)
    seconds = np.array([e - s for s, e in pieces])
    gaps = np.array([0.0] + [max(b[0] - a[1], 0.0) for a, b in zip(pieces, pieces[1:])])

    # A handover belongs to the pause it falls nearest to.
    handed_over = np.zeros(len(pieces), dtype=bool)
    starts = np.array([(a[1] + b[0]) / 2 for a, b in zip(pieces, pieces[1:])])
    for t in handovers:
        if len(starts):
            i = int(np.abs(starts - t).argmin())
            if abs(starts[i] - t) < 1.0:
                handed_over[i + 1] = True

    solid = seconds >= MIN_CLUSTER_S
    if solid.sum() < max(num_speakers, 1):
        solid[:] = True
    lab = cluster(vecs[solid], threshold, num_speakers)
    if not num_speakers:
        # Drop would-be speakers with next to no speech; keep at least one.
        amount = np.bincount(lab, weights=seconds[solid])
        keep = np.flatnonzero(amount >= min(MIN_SPEAKER_S, amount.max()))
    else:
        keep = np.arange(lab.max() + 1)
    cent = np.stack([vecs[solid][lab == c].mean(axis=0) for c in keep])
    cent /= np.linalg.norm(cent, axis=1, keepdims=True)
    labels = _refine(vecs, seconds, (vecs @ cent.T).argmax(axis=1), gaps, handed_over)
    return [{"start": float(s), "end": float(e), "speaker": int(c)}
            for (s, e), c in zip(pieces, labels)]
