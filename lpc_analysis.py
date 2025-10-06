"""
LPC (Linear Predictive Coding) Analysis Module
Contains functions for LPC analysis, LSP conversion, and formant extraction
"""

import numpy as np
from numpy.polynomial import polynomial as P


def levinson_1d(r, order):
    """Levinson-Durbin recursion, to efficiently solve symmetric linear systems
    with toeplitz structure.

    Parameters
    ---------
    r : array-like
        input array to invert (since the matrix is symmetric Toeplitz, the
        corresponding pxp matrix is defined by p items only). Generally the
        autocorrelation of the signal for linear prediction coefficients
        estimation. The first item must be a non zero real.

    Notes
    ----
    This implementation is in python, hence unsuitable for any serious
    computation. Use it as educational and reference purpose only.

    Levinson is a well-known algorithm to solve the Hermitian toeplitz
    equation:

                       _          _
        -R[1] = R[0]   R[1]   ... R[p-1]    a[1]
         :      :      :          :      *  :
         :      :      :          _      *  :
        -R[p] = R[p-1] R[p-2] ... R[0]      a[p]
                       _
    with respect to a (  is the complex conjugate). Using the special symmetry
    in the matrix, the inversion can be done in O(p^2) instead of O(p^3).
    """
    r = np.atleast_1d(r)
    if r.ndim > 1:
        raise ValueError("Only rank 1 are supported for now.")

    n = r.size
    if n < 1:
        raise ValueError("Cannot operate on empty array !")
    elif order > n - 1:
        raise ValueError("Order should be <= size-1")

    if not np.isreal(r[0]):
        raise ValueError("First item of input must be real.")
    elif not np.isfinite(1 / r[0]):
        raise ValueError("First item should be != 0")

    # Estimated coefficients
    a = np.empty(order + 1, r.dtype)
    # temporary array
    t = np.empty(order + 1, r.dtype)
    # Reflection coefficients
    k = np.empty(order, r.dtype)

    a[0] = 1.0
    e = r[0]

    for i in range(1, order + 1):
        acc = r[i]
        for j in range(1, i):
            acc += a[j] * r[i - j]
        k[i - 1] = -acc / e
        a[i] = k[i - 1]

        for j in range(order):
            t[j] = a[j]

        for j in range(1, i):
            a[j] += k[i - 1] * np.conj(t[i - j])

        e *= 1 - k[i - 1] * np.conj(k[i - 1])

    return a, e, k


def lsp_to_lpc(lsp):
    """Convert line spectral pairs to LPC"""
    ps = np.concatenate((lsp[:, 0], -lsp[::-1, 0], [np.pi]))
    qs = np.concatenate((lsp[:, 1], [0], -lsp[::-1, 1]))

    p = np.cos(ps) - np.sin(ps) * 1.0j
    q = np.cos(qs) - np.sin(qs) * 1.0j

    p = np.real(P.polyfromroots(p))
    q = -np.real(P.polyfromroots(q))

    a = 0.5 * (p + q)
    return a[:-1]


def lpc_to_lsp(lpc):
    """Convert LPC to line spectral pairs"""
    l = len(lpc) + 1
    a = np.zeros((l,))
    a[0:-1] = lpc
    p = np.zeros((l,))
    q = np.zeros((l,))
    for i in range(l):
        j = l - i - 1
        p[i] = a[i] + a[j]
        q[i] = a[i] - a[j]

    ps = np.sort(np.angle(np.roots(p)))
    qs = np.sort(np.angle(np.roots(q)))
    lsp = np.vstack([ps[: len(ps) // 2], qs[: len(qs) // 2]]).T
    return lsp


def lpc_to_formants(lpc, sr):
    """Convert LPC to formants directly"""

    # extract roots, get angle and radius
    roots = np.roots(lpc)

    pos_roots = roots[np.imag(roots) >= 0]
    if len(pos_roots) < len(roots) // 2:
        pos_roots = list(pos_roots) + [0] * (len(roots) // 2 - len(pos_roots))
    if len(pos_roots) > len(roots) // 2:
        pos_roots = pos_roots[: len(roots) // 2]

    w = np.angle(pos_roots)
    a = np.abs(pos_roots)

    order = np.argsort(w)
    w = w[order]
    a = a[order]

    freqs = w * (sr / (2 * np.pi))
    bws = -0.5 * (sr / (2 * np.pi)) * np.log(a)

    # exclude DC and sr/2 frequencies
    return freqs, bws


def lpc(wave, order):
    """Compute LPC of the waveform. 
    a: the LPC coefficients
    e: the total error
    k: the reflection coefficients
    
    Typically only a is required.
    """
    import scipy.signal
    # only use right half of autocorrelation, normalised by total length
    autocorr = scipy.signal.correlate(wave, wave)[len(wave) -1:] / np.sqrt(len(wave))
    a, e, k = levinson_1d(autocorr, order)
    return a, e, k


def get_lsp(wave, frame_len, order, sr=44100, overlap=None):
    """Get the LSP and envelope of the given wave form.    
    Parameters:
    wave:  Signal to analyse, as a 1D matrix
    frame_len: Length of analysis window, in samples
    order: Order of the LPC analysis performed
    sr: Sample rate, in Hz        
    """
    overlap = overlap or frame_len // 2
    times, env, lsps = [], [], []
    for i in range(0, len(wave), overlap):        
        wave_slice = wave[i : i + frame_len]
        if len(wave_slice) == frame_len:
            # compute LPC
            a, error, reflection = lpc(wave_slice, order)
            # use LSP (freq from mean angle, bw from spacing)                        
            lsps.append(lpc_to_lsp(a))
            times.append(i / float(sr))
            env.append(np.sqrt(np.mean(wave_slice ** 2)))

    return np.array(times), np.array(lsps), np.array(env)


def formants_from_lsp(lsps, sr):
    """Convert LSP positions to frequencies and bandwidth.     
    The average of the pair position is used as the frequency.
    The spacing is used as the bandwidth.
    Parameters:
        lsps: (t, bands, 2) tensor of line spectral pairs
        sr: sampling rate
    
    """
    fr = sr / (2*np.pi)
    c,s = np.cos(lsps), np.sin(lsps)        
    freqs = -np.arctan2(np.mean(s, axis=-1), np.mean(c, axis=-1)) * fr    
    diff = np.diff(lsps, axis=-1)[..., 0]
    bws = -0.5 * np.minimum((2 * np.pi) - abs(diff), abs(diff)) * fr    
    return freqs, bws
