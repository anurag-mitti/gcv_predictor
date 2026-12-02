"""
PyTorch CUDA Geochemical Feature Embedding Network (GFEN) with:
  1. Residual Gated Feature Interaction Blocks
  2. Physics-Residual Anchor Prediction (predicting delta over deterministic physics prior)
  3. Differentiable Physics Monotonicity Penalty (penalizing positive d(GCV)/d(Ash) or d(GCV)/d(Moisture))
  4. Optional Training-Time Multi-Task Auxiliary Distillation Head (predicting latent C, H, O
     when available in historical training rows; completely dropped at inference so inference
     remains 100% Proximate-Only!).
"""

from typing import Optional, Tuple
import numpy as np


def _import_torch():
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    return torch, nn, F


class GatedResidualBlock_Builder:
    @staticmethod
    def build(nn, F, dim: int, dropout: float = 0.12):
        class GatedResidualBlock(nn.Module):
            def __init__(self):
                super().__init__()
                self.norm = nn.LayerNorm(dim)
                self.fc1 = nn.Linear(dim, dim * 2)
                self.fc2 = nn.Linear(dim, dim)
                self.drop = nn.Dropout(dropout)

            def forward(self, x):
                h = self.norm(x)
                u, v = self.fc1(h).chunk(2, dim=-1)
                h = u * torch.sigmoid(v)  # SiLU/SwiGLU-style multiplicative gating
                h = self.drop(h)
                h = self.fc2(h)
                return x + h

        import torch
        return GatedResidualBlock()


def build_gfen_model(
    in_dim: int,
    hidden_dim: int = 128,
    embed_dim: int = 16,
    n_blocks: int = 3,
    dropout: float = 0.12,
    use_aux_head: bool = True,
):
    torch, nn, F = _import_torch()

    class GFENMultiTaskNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.input_proj = nn.Sequential(
                nn.Linear(in_dim, hidden_dim),
                nn.LayerNorm(hidden_dim),
                nn.SiLU(),
            )
            self.blocks = nn.ModuleList([
                GatedResidualBlock_Builder.build(nn, F, hidden_dim, dropout=dropout)
                for _ in range(n_blocks)
            ])
            self.embed_head = nn.Sequential(
                nn.LayerNorm(hidden_dim),
                nn.Linear(hidden_dim, embed_dim),
                nn.SiLU(),
            )
            self.delta_gcv_head = nn.Linear(embed_dim, 1)
            self.use_aux_head = use_aux_head
            if use_aux_head:
                # Predict latent Carbon, Hydrogen, Oxygen during training only
                self.aux_cho_head = nn.Sequential(
                    nn.Linear(embed_dim, 32),
                    nn.SiLU(),
                    nn.Linear(32, 3),
                )

        def forward(self, x: "torch.Tensor", anchor: "torch.Tensor", return_embed: bool = False):
            h = self.input_proj(x)
            for blk in self.blocks:
                h = blk(h)
            emb = self.embed_head(h)
            delta_gcv = self.delta_gcv_head(emb).squeeze(-1)
            pred_gcv = anchor + delta_gcv
            aux_cho = self.aux_cho_head(emb) if self.use_aux_head else None
            if return_embed:
                return pred_gcv, delta_gcv, aux_cho, emb
            return pred_gcv, delta_gcv, aux_cho

    return GFENMultiTaskNet()


def train_and_extract_gfen_embeddings(
    X_train_scaled: np.ndarray,
    anchor_train: np.ndarray,
    y_train: np.ndarray,
    sample_weights: np.ndarray,
    X_eval_sets: dict,
    anchor_eval_sets: dict,
    aux_cho_train: Optional[np.ndarray] = None,
    ash_idx: int = 2,
    moist_idx: int = 0,
    hidden_dim: int = 128,
    embed_dim: int = 16,
    n_blocks: int = 3,
    lr: float = 1.5e-3,
    epochs: int = 120,
    batch_size: int = 256,
    mono_weight: float = 15.0,
    aux_weight: float = 0.08,
    device_str: str = "cuda",
    seed: int = 42,
):
    """
    Trains GFEN on GPU (or CPU fallback) with Huber residual loss, domain sample weighting,
    explicit finite-difference monotonicity penalty on Ash & Moisture, and optional multi-task
    Ultimate C/H/O distillation. Returns (model, predictions_dict, embeddings_dict).
    """
    torch, nn, F = _import_torch()
    torch.manual_seed(seed)
    np.random.seed(seed)

    device = torch.device(device_str if (device_str == "cuda" and torch.cuda.is_available()) else "cpu")
    use_aux = aux_cho_train is not None
    model = build_gfen_model(
        in_dim=X_train_scaled.shape[1],
        hidden_dim=hidden_dim,
        embed_dim=embed_dim,
        n_blocks=n_blocks,
        use_aux_head=use_aux,
    ).to(device)

    X_t = torch.tensor(X_train_scaled, dtype=torch.float32)
    anc_t = torch.tensor(anchor_train, dtype=torch.float32)
    y_t = torch.tensor(y_train, dtype=torch.float32)
    w_t = torch.tensor(sample_weights, dtype=torch.float32)

    if use_aux:
        aux_mask_t = torch.tensor(~np.isnan(aux_cho_train).any(axis=1), dtype=torch.bool)
        aux_clean = np.nan_to_num(aux_cho_train, nan=0.0)
        aux_t = torch.tensor(aux_clean, dtype=torch.float32)
    else:
        aux_mask_t = torch.zeros(len(X_t), dtype=torch.bool)
        aux_t = torch.zeros((len(X_t), 3), dtype=torch.float32)

    ds = torch.utils.data.TensorDataset(X_t, anc_t, y_t, w_t, aux_t, aux_mask_t)
    loader = torch.utils.data.DataLoader(ds, batch_size=batch_size, shuffle=True)

    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=2e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)

    for ep in range(epochs):
        model.train()
        for xb, ab, yb, wb, auxb, mb in loader:
            xb, ab, yb, wb = xb.to(device), ab.to(device), yb.to(device), wb.to(device)
            opt.zero_grad()

            pred_gcv, delta_orig, aux_pred = model(xb, ab)
            # Weighted Huber loss normalized in 100 kcal/kg scale for stable gradients
            err = (pred_gcv - yb) / 100.0
            huber = F.huber_loss(err, torch.zeros_like(err), delta=1.5, reduction="none")
            loss = (huber * wb).mean()

            # Explicit finite-difference physics monotonicity penalty:
            # Increasing Ash or Moisture must never raise the neural residual delta_gcv
            if mono_weight > 0.0:
                xb_ash = xb.clone()
                xb_ash[:, ash_idx] += 0.35
                _, delta_ash, _ = model(xb_ash, ab)
                viol_ash = F.relu((delta_ash - delta_orig) / 100.0)

                xb_moist = xb.clone()
                xb_moist[:, moist_idx] += 0.35
                _, delta_moist, _ = model(xb_moist, ab)
                viol_moist = F.relu((delta_moist - delta_orig) / 100.0)

                loss = loss + mono_weight * (viol_ash.mean() + viol_moist.mean())

            # Multi-task Auxiliary C, H, O distillation during training only
            if use_aux and mb.any():
                auxb = auxb.to(device)
                mb = mb.to(device)
                aux_loss = F.smooth_l1_loss(aux_pred[mb] / 10.0, auxb[mb] / 10.0)
                loss = loss + aux_weight * aux_loss

            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
            opt.step()
        sched.step()

    model.eval()
    preds_out = {}
    embeds_out = {}
    with torch.no_grad():
        for k, X_arr in X_eval_sets.items():
            xt = torch.tensor(X_arr, dtype=torch.float32, device=device)
            at = torch.tensor(anchor_eval_sets[k], dtype=torch.float32, device=device)
            p_gcv, _, _, emb = model(xt, at, return_embed=True)
            preds_out[k] = p_gcv.cpu().numpy()
            embeds_out[k] = emb.cpu().numpy()

    return model.cpu(), preds_out, embeds_out
