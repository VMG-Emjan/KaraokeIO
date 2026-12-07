"""Demucs htdemucs ile vokal / müzik ayırma, bu bilgisayarda. GPU (CUDA) varsa onda, yoksa CPU'da.

Ölçüm (Aşama 0, 2026-11-30, 4 dk ses): CUDA (RTX 4060) 10 sn, CPU 275–354 sn. CPU'da overlap 0,1 (GPU'da 0,25):
hesap ~%15 azalır. İlerleme demucs'un tqdm çağrısından alınır, iptal aynı yerden.
"""
from __future__ import annotations

import threading
import time
import types

import numpy as np

MODEL = "htdemucs"
_model = None
_kilit = threading.Lock()


class Iptal(Exception):
    pass


def cihaz() -> dict:
    import torch
    if torch.cuda.is_available():
        return {"cihaz": "cuda", "ad": torch.cuda.get_device_name(0), "torch": torch.__version__}
    return {"cihaz": "cpu", "ad": "", "torch": torch.__version__}


def _yukle():
    global _model
    with _kilit:
        if _model is None:
            import torch
            from demucs.pretrained import get_model
            torch.backends.mha.set_fastpath_enabled(True)
            m = get_model(MODEL)
            m.eval()
            _model = m
    return _model


def ayir(x: np.ndarray, ilerleme=lambda oran, kalan: None, iptal=lambda: False) -> tuple[np.ndarray, np.ndarray]:
    """x: (2, örnek) float32, 44,1 kHz. Dönüş: (vokal, müzik), ikisi de (2, örnek). müzik = davul + bas + öteki."""
    import torch
    from demucs import apply as A

    model = _yukle()
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    overlap = 0.25 if dev == "cuda" else 0.1
    t0 = time.time()

    class _Izle:
        """demucs'un tqdm.tqdm(futures, ...) çağrısının yerine: her parçada ilerleme bildirir, iptal bakar."""
        def __init__(self, it, **kw):
            self.it = list(it)

        def __iter__(self):
            n = len(self.it)
            for i, f in enumerate(self.it):
                if iptal():
                    raise Iptal()
                yield f
                gecen = time.time() - t0
                oran = (i + 1) / n
                ilerleme(oran, gecen / oran - gecen if oran > 0 else None)

    eski = A.tqdm
    A.tqdm = types.SimpleNamespace(tqdm=_Izle)
    try:
        wav = torch.from_numpy(x)
        ref = wav.mean(0)
        ort, sap = ref.mean(), ref.std() + 1e-8
        with torch.no_grad():
            out = A.apply_model(model, ((wav - ort) / sap)[None], device=dev, shifts=0, split=True,
                                overlap=overlap, progress=True)[0]
        out = (out * sap + ort).cpu().numpy()
    finally:
        A.tqdm = eski
        if dev == "cuda":
            torch.cuda.empty_cache()
    i = list(model.sources).index("vocals")
    vokal = out[i]
    muzik = out.sum(axis=0) - vokal
    return vokal.astype(np.float32), muzik.astype(np.float32)
