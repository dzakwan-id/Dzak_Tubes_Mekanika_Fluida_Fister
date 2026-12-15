#!/usr/bin/env python3
"""Membuat CSV sintetis untuk menguji pipeline, bukan data eksperimen."""
from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

G = 981.0
H = 30.0
A = 300.0
INTERVAL = 5.0
BATAS = 0.5
KONFIRMASI = 2


def luas(d):
    return math.pi * d * d / 4.0


def tinggi_model(t, h0=20.0, cd=0.60, d_lubang=0.30, ada_bocor=True,
                 t_bocor=60.0, d_bocor=0.80, cd_bocor=0.60, h_min=0.5):
    k1 = cd * luas(d_lubang) / A * math.sqrt(G / 2.0)
    if not ada_bocor or t <= t_bocor:
        akar = math.sqrt(h0) - k1 * t
    else:
        k2 = (cd * luas(d_lubang) + cd_bocor * luas(d_bocor)) / A * math.sqrt(G / 2.0)
        akar_bocor = math.sqrt(h0) - k1 * t_bocor
        akar = akar_bocor - k2 * (t - t_bocor)
    return max(akar * akar, h_min) if akar > 0 else h_min


def tulis_csv(path, *, derau=0.10, seed=1, durasi=200.0, h0=20.0,
              cd=0.60, d_lubang=0.30, ada_bocor=True, t_bocor=60.0,
              d_bocor=0.80, cd_bocor=0.60):
    rng = random.Random(seed)
    rows = []
    previous_h = tinggi_model(0.0, h0, cd, d_lubang, ada_bocor, t_bocor, d_bocor, cd_bocor)
    alarm_count = 0
    alarm_status = 0
    t = 0.0
    while t <= durasi + 1e-9:
        h_true = tinggi_model(t, h0, cd, d_lubang, ada_bocor, t_bocor, d_bocor, cd_bocor)
        h = h_true + rng.uniform(-derau, derau) if derau else h_true
        turun = previous_h - h if t > 0 else 0.0
        event = int(t > 0 and turun > BATAS)
        alarm_count = alarm_count + 1 if event else 0
        if alarm_count >= KONFIRMASI:
            alarm_status = 1
        q = A * turun / INTERVAL if t > 0 else 0.0
        rows.append((t, h, A * h / 1000.0, q, event, alarm_status))
        previous_h = h
        t += INTERVAL

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# DATA SINTETIS dari model Torricelli - BUKAN data eksperimen",
        f"# metadata: H_cm={H}; A_cm2={A}; h0_cm={h0}; d_lubang_cm={d_lubang}; Cd={cd}; "
        f"ada_bocor={'ya' if ada_bocor else 'tidak'}; t_bocor_s={t_bocor}; d_bocor_cm={d_bocor}; Cd_bocor={cd_bocor}; "
        f"g_cm_s2={G}; derau_cm={derau}; interval_s={INTERVAL}",
        "waktu_s,tinggi_cm,volume_L,debit_mL_s,bocor,alarm_status",
    ]
    lines.extend(f"{t:.2f},{h:.6f},{v:.6f},{q:.6f},{event},{status}" for t, h, v, q, event, status in rows)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keluar", default="data_sintetis.csv")
    parser.add_argument("--derau", type=float, default=0.10)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--durasi", type=float, default=200.0)
    parser.add_argument("--h0", type=float, default=20.0)
    parser.add_argument("--cd", type=float, default=0.60)
    parser.add_argument("--d-lubang", type=float, default=0.30)
    parser.add_argument("--t-bocor", type=float, default=60.0)
    parser.add_argument("--d-bocor", type=float, default=0.80)
    parser.add_argument("--cd-bocor", type=float, default=0.60)
    parser.add_argument("--tanpa-bocor", action="store_true")
    args = parser.parse_args()
    n = tulis_csv(args.keluar, derau=args.derau, seed=args.seed, durasi=args.durasi,
                   h0=args.h0, cd=args.cd, d_lubang=args.d_lubang,
                   ada_bocor=not args.tanpa_bocor, t_bocor=args.t_bocor,
                   d_bocor=args.d_bocor, cd_bocor=args.cd_bocor)
    print(f"ditulis: {args.keluar} ({n} baris data sintetis; bukan eksperimen)")


if __name__ == "__main__":
    main()
