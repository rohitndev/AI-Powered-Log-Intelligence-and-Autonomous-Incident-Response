"""LSTM sequence anomaly detector (PyTorch).

Models *normal log event sequences* — not just volumes — using an LSTM
auto-encoder. The reconstruction error of each 5-minute window sequence is
the anomaly score; subtle behavioural drift (e.g. missing periodic events)
that precedes failures produces a rising reconstruction error before the
outage, giving the ~30-minute advance warning.

If PyTorch is not installed the detector degrades gracefully to a
nearest-neighbour reconstruction baseline so the pipeline still runs.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def torch_available() -> bool:
    try:
        import torch  # noqa: F401
        return True
    except Exception:
        return False


class LSTMSequenceDetector:
    def __init__(self, cfg: dict):
        l = cfg["models"]["lstm"]
        self.enabled = l.get("enabled", True)
        self.hidden_size = l.get("hidden_size", 32)
        self.num_layers = l.get("num_layers", 1)
        self.epochs = l.get("epochs", 15)
        self.lr = l.get("learning_rate", 0.01)
        self.percentile = l.get("anomaly_percentile", 95)
        self.backend = "lstm" if (self.enabled and torch_available()) else "fallback"
        self._model = None
        self._mean = None
        self._std = None
        self.threshold_ = None

    # ── normalisation ────────────────────────────────────────────────
    def _normalise(self, seqs: np.ndarray, fit: bool) -> np.ndarray:
        if fit:
            flat = seqs.reshape(-1, seqs.shape[-1])
            self._mean = flat.mean(axis=0)
            self._std = flat.std(axis=0) + 1e-6
        return (seqs - self._mean) / self._std

    # ── training ─────────────────────────────────────────────────────
    def fit(self, train_seqs: np.ndarray) -> "LSTMSequenceDetector":
        if len(train_seqs) == 0:
            return self
        x = self._normalise(train_seqs, fit=True)
        if self.backend == "lstm":
            self._fit_torch(x)
            errs = self._errors_torch(x)
        else:
            self._train_ref = x
            errs = self._errors_fallback(x)
        self.threshold_ = float(np.percentile(errs, self.percentile))
        return self

    def _fit_torch(self, x: np.ndarray) -> None:
        import torch
        import torch.nn as nn

        seq_len, n_feat = x.shape[1], x.shape[2]

        class LSTMAutoEncoder(nn.Module):
            def __init__(self, n_feat, hidden, layers, seq_len):
                super().__init__()
                self.seq_len = seq_len
                self.encoder = nn.LSTM(n_feat, hidden, layers, batch_first=True)
                self.decoder = nn.LSTM(hidden, hidden, layers, batch_first=True)
                self.output = nn.Linear(hidden, n_feat)

            def forward(self, x):
                _, (h, _) = self.encoder(x)
                latent = h[-1].unsqueeze(1).repeat(1, self.seq_len, 1)
                dec, _ = self.decoder(latent)
                return self.output(dec)

        torch.manual_seed(42)
        model = LSTMAutoEncoder(n_feat, self.hidden_size, self.num_layers, seq_len)
        opt = torch.optim.Adam(model.parameters(), lr=self.lr)
        loss_fn = nn.MSELoss()
        tensor = torch.tensor(x, dtype=torch.float32)

        model.train()
        for _ in range(self.epochs):
            opt.zero_grad()
            out = model(tensor)
            loss = loss_fn(out, tensor)
            loss.backward()
            opt.step()
        model.eval()
        self._model = model

    # ── scoring ──────────────────────────────────────────────────────
    def _errors_torch(self, x: np.ndarray) -> np.ndarray:
        import torch

        with torch.no_grad():
            tensor = torch.tensor(x, dtype=torch.float32)
            recon = self._model(tensor).numpy()
        return ((recon - x) ** 2).mean(axis=(1, 2))

    def _errors_fallback(self, x: np.ndarray) -> np.ndarray:
        # Reconstruction error == distance to nearest training sequence.
        ref = self._train_ref.reshape(len(self._train_ref), -1)
        q = x.reshape(len(x), -1)
        errs = np.empty(len(q))
        for i, row in enumerate(q):
            errs[i] = np.min(((ref - row) ** 2).mean(axis=1))
        return errs

    def score(self, seqs: np.ndarray, window_starts: pd.Series) -> pd.DataFrame:
        if len(seqs) == 0 or self._mean is None:
            # Not enough data to have trained — emit a no-anomaly frame so the
            # rest of the pipeline (consensus voting) still works.
            return pd.DataFrame(
                {"window_start": [], "lstm_score": [], "lstm_anomaly": []}
            ).astype({"lstm_anomaly": bool})
        x = self._normalise(seqs, fit=False)
        errs = self._errors_torch(x) if self.backend == "lstm" else self._errors_fallback(x)
        # Sequence i spans windows [i, i+L); label it at the window it ends on.
        seq_len = seqs.shape[1]
        end_starts = window_starts.iloc[seq_len - 1 : seq_len - 1 + len(errs)]
        out = pd.DataFrame(
            {
                "window_start": end_starts.to_numpy(),
                "lstm_score": errs,
                "lstm_anomaly": errs > (self.threshold_ or np.inf),
            }
        )
        return out
