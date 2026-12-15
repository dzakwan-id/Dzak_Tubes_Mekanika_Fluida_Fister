#!/usr/bin/env python3
"""
Pengolahan data tangki dan validasi model Torricelli.

Input CSV wajib memiliki kolom:
    waktu_s, tinggi_cm, volume_L, debit_mL_s, bocor
Kolom opsional:
    alarm_status

Metadata dapat diletakkan pada baris komentar CSV, misalnya:
# metadata: H_cm=30; A_cm2=300; h0_cm=20; d_lubang_cm=0.30;
# t_bocor_s=60; d_bocor_cm=0.80; Cd=0.60; Cd_bocor=0.60; ada_bocor=ya

Contoh:
python3 pengolahan.py data_sintetis.csv --keluar hasil
python3 pengolahan.py ulangan_*.csv --keluar hasil

Data sintetis selalu ditandai dan tidak boleh dilaporkan sebagai hasil eksperimen.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
from collections import defaultdict
from typing import Dict, Iterable, List, Tuple

import numpy as np
import pandas as pd

G_DEFAULT = 981.0
PARAMETER_DEFAULT = {
    "H_cm": 30.0,
    "A_cm2": 300.0,
    "D_tangki_cm": math.sqrt(4.0 * 300.0 / math.pi),
    "h0_cm": 20.0,
    "d_lubang_cm": 0.30,
    "Cd": 0.60,
    "ada_bocor": True,
    "t_bocor_s": 60.0,
    "d_bocor_cm": 0.80,
    "Cd_bocor": 0.60,
    "g_cm_s2": G_DEFAULT,
    "res_penggaris_cm": 0.1,
    "res_jangka_cm": 0.005,
    "akurasi_sensor_cm": 0.3,
}
NUMERIC_KEYS = {
    "H_cm", "A_cm2", "D_tangki_cm", "h0_cm", "d_lubang_cm", "Cd",
    "t_bocor_s", "d_bocor_cm", "Cd_bocor", "g_cm_s2",
    "res_penggaris_cm", "res_jangka_cm", "akurasi_sensor_cm",
}
ALIASES = {
    "H": "H_cm", "A": "A_cm2", "h0": "h0_cm", "h0_cm": "h0_cm",
    "d_lubang": "d_lubang_cm", "d_lubang_cm": "d_lubang_cm",
    "CD": "Cd", "Cd": "Cd", "cd": "Cd",
    "T_BOCOR": "t_bocor_s", "t_bocor": "t_bocor_s", "t_bocor_s": "t_bocor_s",
    "DIAM_BOCOR": "d_bocor_cm", "d_bocor": "d_bocor_cm", "d_bocor_cm": "d_bocor_cm",
    "CD_BOCOR": "Cd_bocor", "cd_bocor": "Cd_bocor",
    "LUAS": "A_cm2", "G": "g_cm_s2", "g": "g_cm_s2",
    "ada_bocor": "ada_bocor", "ADA_BOCOR": "ada_bocor",
}


def parse_bool(value):
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "ya", "yes", "on"}


def parse_metadata(path: str) -> Tuple[Dict[str, object], bool]:
    """Read numeric metadata from CSV comments without treating it as data."""
    values: Dict[str, object] = {}
    synthetic = False
    pattern = re.compile(r"([A-Za-z][A-Za-z0-9_]*)\s*=\s*([-+]?\d+(?:[.,]\d+)?|true|false|ya|tidak|yes|no)", re.I)
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if not line.lstrip().startswith("#"):
                continue
            if "SINTETIS" in line.upper():
                synthetic = True
            for raw_key, raw_value in pattern.findall(line):
                key = ALIASES.get(raw_key, raw_key)
                if key not in PARAMETER_DEFAULT:
                    continue
                value = raw_value.replace(",", ".")
                values[key] = parse_bool(value) if key == "ada_bocor" else float(value)
    return values, synthetic


def parameter_for_file(path: str, overrides: Dict[str, object]) -> Tuple[Dict[str, object], bool]:
    metadata, synthetic = parse_metadata(path)
    params = dict(PARAMETER_DEFAULT)
    params.update(metadata)
    params.update({k: v for k, v in overrides.items() if v is not None})
    if params.get("D_tangki_cm") and ("A_cm2" not in metadata) and ("A_cm2" not in overrides):
        params["A_cm2"] = math.pi * float(params["D_tangki_cm"]) ** 2 / 4.0
    params["ada_bocor"] = parse_bool(params["ada_bocor"])
    params["a_cm2"] = math.pi * float(params["d_lubang_cm"]) ** 2 / 4.0
    params["a_bocor_cm2"] = math.pi * float(params["d_bocor_cm"]) ** 2 / 4.0
    return params, synthetic


def baca_csv(path: str, overrides: Dict[str, object]) -> Tuple[pd.DataFrame, Dict[str, object], bool]:
    params, synthetic = parameter_for_file(path, overrides)
    df = pd.read_csv(path, comment="#")
    wajib = ["waktu_s", "tinggi_cm", "volume_L", "debit_mL_s", "bocor"]
    hilang = [kolom for kolom in wajib if kolom not in df.columns]
    if hilang:
        raise ValueError(f"Kolom tidak ada di {path}: {hilang}; header minimal: {','.join(wajib)}")
    keep = wajib + (["alarm_status"] if "alarm_status" in df.columns else [])
    df = df[keep].apply(pd.to_numeric, errors="coerce")
    sebelum = len(df)
    df = df.dropna(subset=wajib).reset_index(drop=True)
    if sebelum != len(df):
        print(f"[clean] {path}: dibuang {sebelum - len(df)} baris karena kolom wajib tidak numerik/kosong")
    if len(df) < 6:
        raise ValueError(f"Data terlalu sedikit di {path} ({len(df)} baris; perlu >= 6)")
    t = df["waktu_s"].to_numpy(float)
    if np.any(np.diff(t) <= 0):
        raise ValueError(f"Waktu pada {path} harus meningkat ketat tanpa duplikasi")
    return df, params, synthetic


def persegi(setengah_lebar: float) -> float:
    return float(setengah_lebar) / math.sqrt(3.0)


def olah(df: pd.DataFrame, params: Dict[str, object], jendela: int):
    t = df["waktu_s"].to_numpy(float)
    h_mentah = df["tinggi_cm"].to_numpy(float)
    if jendela < 1:
        raise ValueError("Jendela median harus >= 1")
    h = pd.Series(h_mentah).rolling(jendela, center=True, min_periods=jendela).median().to_numpy()
    h = np.where(np.isnan(h), h_mentah, h)
    h = np.clip(h, 0.0, None)
    area = float(params["A_cm2"])
    volume_l = area * h / 1000.0
    q = -area * np.gradient(h, t)
    return t, h_mentah, h, volume_l, q


def pilih_segmen(df: pd.DataFrame, params: Dict[str, object], t_min, t_max) -> np.ndarray:
    t = df["waktu_s"].to_numpy(float)
    mask = np.ones(len(df), dtype=bool)
    if t_min is not None:
        mask &= t >= t_min
    if t_max is not None:
        mask &= t <= t_max
    if t_min is None and t_max is None:
        if bool(params["ada_bocor"]) and params.get("t_bocor_s") is not None:
            mask &= t < float(params["t_bocor_s"])
        else:
            marker = df["alarm_status"] if "alarm_status" in df else df["bocor"]
            idx = np.where(marker.to_numpy(float) > 0)[0]
            if len(idx):
                mask[idx[0]:] = False
    return mask


def regresi(x: np.ndarray, y: np.ndarray) -> Tuple[float, float, float]:
    if len(x) < 3:
        raise ValueError("Regresi memerlukan minimal 3 titik")
    b, c = np.polyfit(x, y, 1)
    residual = y - (b * x + c)
    s = math.sqrt(float(np.sum(residual ** 2)) / max(len(x) - 2, 1))
    denominator = float(np.sum((x - x.mean()) ** 2))
    if denominator <= 0:
        raise ValueError("Waktu pada segmen regresi tidak bervariasi")
    return float(b), float(c), float(s / math.sqrt(denominator))


def cd_dari_k(k: float, params: Dict[str, object]) -> float:
    denominator = float(params["a_cm2"]) * math.sqrt(float(params["g_cm_s2"]) / 2.0)
    return float(k * float(params["A_cm2"]) / denominator) if denominator and k > 0 else float("nan")


def _k_for_time(time_s: float, cd_main: float, params: Dict[str, object]) -> float:
    area_out = float(params["a_cm2"]) * cd_main
    if bool(params["ada_bocor"]) and time_s >= float(params["t_bocor_s"]):
        area_out += float(params["a_bocor_cm2"]) * float(params["Cd_bocor"])
    return area_out / float(params["A_cm2"]) * math.sqrt(float(params["g_cm_s2"]) / 2.0)


def h_teori_piecewise(h0: float, t: np.ndarray, t0: float, cd_main: float, params: Dict[str, object]) -> np.ndarray:
    """Analytical Torricelli solution with an optional step change in outlet area."""
    t = np.asarray(t, dtype=float)
    result = np.empty_like(t)
    tb = float(params["t_bocor_s"])
    k1 = _k_for_time(t0, cd_main, {**params, "ada_bocor": False})
    use_leak = bool(params["ada_bocor"]) and tb > t0
    if not use_leak:
        root = np.sqrt(max(h0, 0.0)) - k1 * (t - t0)
        return np.clip(root, 0.0, None) ** 2
    root_at_tb = np.sqrt(max(h0, 0.0)) - k1 * (tb - t0)
    k2 = _k_for_time(tb, cd_main, params)
    before = t <= tb
    result[before] = np.clip(np.sqrt(max(h0, 0.0)) - k1 * (t[before] - t0), 0.0, None) ** 2
    result[~before] = np.clip(root_at_tb - k2 * (t[~before] - tb), 0.0, None) ** 2
    return result


def simulasi_rk4(h0: float, t: np.ndarray, t0: float, cd_main: float, params: Dict[str, object], langkah_maks=0.1) -> np.ndarray:
    """RK4 for dh/dt with the same piecewise outlet model as the analytical solution."""
    if langkah_maks <= 0:
        raise ValueError("langkah_maks harus positif")
    t = np.asarray(t, dtype=float)
    h = float(max(h0, 0.0))
    result = [h]

    def rhs(time_s, height):
        k = _k_for_time(time_s, cd_main, params)
        return -2.0 * k * math.sqrt(max(height, 0.0))

    for i in range(1, len(t)):
        total = float(t[i] - t[i - 1])
        nstep = max(1, int(math.ceil(total / langkah_maks)))
        dt = total / nstep
        time_s = float(t[i - 1])
        for _ in range(nstep):
            k1 = rhs(time_s, h)
            k2 = rhs(time_s + dt / 2.0, h + dt * k1 / 2.0)
            k3 = rhs(time_s + dt / 2.0, h + dt * k2 / 2.0)
            k4 = rhs(time_s + dt, h + dt * k3)
            h = max(h + dt * (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0, 0.0)
            time_s += dt
        result.append(h)
    return np.asarray(result)


def q_teori(h: np.ndarray, cd_main: float, params: Dict[str, object], bocor: bool) -> np.ndarray:
    area_cd = float(params["a_cm2"]) * cd_main
    if bocor:
        area_cd += float(params["a_bocor_cm2"]) * float(params["Cd_bocor"])
    return area_cd * np.sqrt(2.0 * float(params["g_cm_s2"]) * np.clip(h, 0.0, None))


def galat(model: np.ndarray, eksperimen: np.ndarray, denominator_min=1e-6) -> Dict[str, float]:
    model = np.asarray(model, dtype=float)
    eksperimen = np.asarray(eksperimen, dtype=float)
    valid = np.isfinite(model) & np.isfinite(eksperimen) & (np.abs(eksperimen) >= denominator_min)
    if not np.any(valid):
        return {"n_valid": 0, "rata2_persen": float("nan"), "maks_persen": float("nan"), "RMSE_cm": float("nan")}
    diff = model[valid] - eksperimen[valid]
    rel = np.abs(diff) / np.abs(eksperimen[valid]) * 100.0
    return {"n_valid": int(valid.sum()), "rata2_persen": float(rel.mean()), "maks_persen": float(rel.max()),
            "RMSE_cm": float(np.sqrt(np.mean(diff ** 2)))}


def konvergensi(h0, t, t0, cd, params, langkah=(1.0, 0.5, 0.1, 0.05)) -> Dict[str, object]:
    analytic = h_teori_piecewise(h0, t, t0, cd, params)
    rows = []
    for step in langkah:
        numeric = simulasi_rk4(h0, t, t0, cd, params, langkah_maks=step)
        diff = numeric - analytic
        rows.append({"langkah_maks_s": step, "galat_maks_cm": float(np.max(np.abs(diff))),
                     "RMSE_cm": float(np.sqrt(np.mean(diff ** 2)))})
    return {"langkah": rows, "galat_maks_terkecil_cm": rows[-1]["galat_maks_cm"]}


def tulis_dat(path: str, kolom: Iterable[str], data: Iterable[np.ndarray], catatan: Iterable[str]):
    with open(path, "w", encoding="utf-8") as handle:
        for note in catatan:
            handle.write(f"# {note}\n")
        handle.write("# " + " ".join(kolom) + "\n")
        np.savetxt(handle, np.column_stack(list(data)), fmt="%.8g")


def proses(path: str, args, overrides: Dict[str, object], folder: str) -> Dict[str, object]:
    os.makedirs(folder, exist_ok=True)
    nama = os.path.splitext(os.path.basename(path))[0]
    df, params, synthetic = baca_csv(path, overrides)
    t, h_raw, h, volume, q = olah(df, params, args.jendela)
    mask = pilih_segmen(df, params, args.t_min, args.t_max)
    idx = np.where(mask)[0]
    if len(idx) < 6:
        raise ValueError(f"{nama}: segmen fit hanya {len(idx)} titik; perlu >= 6")
    n_train = max(4, int(round(args.frac_latih * len(idx))))
    if n_train >= len(idx):
        n_train = len(idx) - 1
    train, test = idx[:n_train], idx[n_train:]
    if len(test) < 1:
        raise ValueError(f"{nama}: data uji kosong; kecilkan --frac-latih")

    slope, intercept, se_slope = regresi(t[train], np.sqrt(np.clip(h[train], 0.0, None)))
    k = -slope
    cd_fit = cd_dari_k(k, params)
    slope_all = regresi(t[idx], np.sqrt(np.clip(h[idx], 0.0, None)))[0]
    cd_all = cd_dari_k(-slope_all, params)
    i0 = int(idx[0])
    t_model = t[i0:]
    h_sim = simulasi_rk4(h[i0], t_model, t[i0], cd_fit, params, args.langkah_maks)
    h_teo = h_teori_piecewise(h[i0], t_model, t[i0], float(params["Cd"]), params)
    full_sim = np.full_like(t, np.nan); full_teo = np.full_like(t, np.nan)
    full_sim[i0:] = h_sim; full_teo[i0:] = h_teo

    u_k = abs(se_slope)
    uA_cd_reg = abs(cd_fit * u_k / k) if np.isfinite(cd_fit) and k != 0 else float("nan")
    uD = persegi(float(params["res_penggaris_cm"]) / 2.0)
    ud = persegi(float(params["res_jangka_cm"]) / 2.0)
    uH = persegi(float(params["res_penggaris_cm"]) / 2.0)
    uB_h = math.hypot(persegi(float(params["akurasi_sensor_cm"])), uH)
    fit_curve = np.polyval(np.polyfit(t[idx], h_raw[idx], min(2, len(idx) - 1)), t[idx])
    uA_h = float(np.std(h_raw[idx] - fit_curve, ddof=1)) if len(idx) > 1 else 0.0
    u_h = math.hypot(uA_h, uB_h)
    rel_geo = math.sqrt((2.0 * uD / float(params["D_tangki_cm"])) ** 2 + (2.0 * ud / float(params["d_lubang_cm"])) ** 2)
    uB_cd = abs(cd_fit) * rel_geo if np.isfinite(cd_fit) else float("nan")
    safe_h = np.maximum(h, 1e-9)
    uV = volume * np.sqrt((2.0 * uD / float(params["D_tangki_cm"])) ** 2 + (u_h / safe_h) ** 2)
    dt_local = np.maximum(np.gradient(t), 1e-12)
    uQ = np.sqrt((float(params["A_cm2"]) * math.sqrt(2.0) * u_h / (2.0 * dt_local)) ** 2 + (q * 2.0 * uD / float(params["D_tangki_cm"])) ** 2)

    prefix = os.path.join(folder, nama)
    notes = ["DATA SINTETIS - BUKAN data eksperimen" if synthetic else f"DATA EKSPERIMEN dari {path}"]
    notes.append("metadata=" + json.dumps({k: params[k] for k in PARAMETER_DEFAULT}, ensure_ascii=False))
    notes.append(f"Cd_fit={cd_fit:.8g}; Cd_acuan={params['Cd']}; jendela_median={args.jendela}")
    tulis_dat(prefix + "_ht.dat", ["t_s", "h_mentah_cm", "h_saring_cm", "u_h_cm", "h_sim_cm", "h_teori_cm"],
              [t, h_raw, h, np.full_like(t, u_h), full_sim, full_teo], notes)
    volume_sim = float(params["A_cm2"]) * full_sim / 1000.0
    volume_teo = float(params["A_cm2"]) * full_teo / 1000.0
    tulis_dat(prefix + "_vt.dat", ["t_s", "V_saring_L", "u_V_L", "V_sim_L", "V_teori_L"],
              [t, volume, uV, volume_sim, volume_teo], notes)
    alarm_col = df["alarm_status"].to_numpy(float) if "alarm_status" in df else df["bocor"].to_numpy(float)
    tulis_dat(prefix + "_qh_eksp.dat", ["h_saring_cm", "Q_eksp_mL_s", "u_Q_mL_s", "t_s", "bocor", "alarm_status"],
              [h, q, uQ, t, df["bocor"].to_numpy(float), alarm_col], notes)
    h_grid = np.linspace(max(float(h.min()), 0.1), max(float(h.max()), 0.1), 150)
    tulis_dat(prefix + "_qh_model.dat", ["h_cm", "Q_normal_fit", "Q_bocor_fit", "Q_normal_acuan", "Q_bocor_acuan"],
              [h_grid, q_teori(h_grid, cd_fit, params, False), q_teori(h_grid, cd_fit, params, True),
               q_teori(h_grid, float(params["Cd"]), params, False), q_teori(h_grid, float(params["Cd"]), params, True)], notes)

    test_sim = galat(full_sim[test], h[test])
    test_teo = galat(full_teo[test], h[test])
    convergence = konvergensi(h[i0], t_model, t[i0], cd_fit, params)
    alarm_times = t[alarm_col > 0]
    return {
        "berkas": path, "sintetis": synthetic, "n_baris": int(len(df)),
        "metadata": {k: params[k] for k in PARAMETER_DEFAULT},
        "segmen_fit_t_s": [float(t[idx[0]]), float(t[idx[-1]])],
        "n_latih": int(len(train)), "n_uji": int(len(test)),
        "k_sqrt_cm_per_s": float(k), "u_k": float(u_k),
        "Cd_fit_latih": float(cd_fit), "Cd_fit_semua_segmen": float(cd_all),
        "uA_Cd_regresi": float(uA_cd_reg), "uB_Cd_geometri": float(uB_cd),
        "galat_uji_sim": test_sim, "galat_uji_teori": test_teo,
        "u_h_cm": {"tipe_A_residual": uA_h, "tipe_B": uB_h, "gabungan": u_h},
        "alarm_pertama_s": float(alarm_times[0]) if len(alarm_times) else None,
        "konvergensi_RK4": convergence,
    }


def gabungkan(hasil: List[Dict[str, object]]) -> Dict[str, object]:
    groups = defaultdict(list)
    for row in hasil:
        m = row["metadata"]
        key = (round(float(m["d_lubang_cm"]), 8), round(float(m["h0_cm"]), 8),
               round(float(m["t_bocor_s"]), 8) if m["ada_bocor"] else None,
               round(float(m["d_bocor_cm"]), 8) if m["ada_bocor"] else None)
        groups[key].append(row)
    output = {}
    for key, rows in groups.items():
        cds = np.asarray([r["Cd_fit_latih"] for r in rows], dtype=float)
        mean = float(np.mean(cds)); sd = float(np.std(cds, ddof=1)) if len(cds) >= 2 else float("nan")
        uA = sd / math.sqrt(len(cds)) if len(cds) >= 2 else float("nan")
        uB = float(np.nanmean([r["uB_Cd_geometri"] for r in rows]))
        output[str(key)] = {"n_ulangan": len(rows), "rata2_Cd": mean, "simpangan_baku": sd,
                            "uA_antarulangan": uA, "uB_geometri": uB,
                            "uc_baku": math.hypot(uA, uB) if np.isfinite(uA) else float("nan"),
                            "status": "memadai untuk uA antarulangan" if len(rows) >= 2 else "PERLU ULANGAN INDEPENDEN"}
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="+", help="CSV pengukuran atau data uji")
    parser.add_argument("--keluar", default="hasil")
    parser.add_argument("--jendela", type=int, default=3)
    parser.add_argument("--frac-latih", type=float, default=0.6)
    parser.add_argument("--langkah-maks", type=float, default=0.1)
    parser.add_argument("--t-min", type=float, default=None)
    parser.add_argument("--t-max", type=float, default=None)
    parser.add_argument("--diameter", type=float, default=None, help="override diameter utama semua CSV tanpa metadata")
    parser.add_argument("--h0", type=float, default=None)
    parser.add_argument("--t-bocor", type=float, default=None)
    parser.add_argument("--diam-bocor", type=float, default=None)
    parser.add_argument("--cd", type=float, default=None)
    parser.add_argument("--cd-bocor", type=float, default=None)
    parser.add_argument("--tanpa-bocor", action="store_true")
    args = parser.parse_args()
    if args.jendela < 1:
        raise SystemExit("--jendela harus >= 1")
    if args.jendela % 2 == 0:
        args.jendela += 1
    overrides = {"d_lubang_cm": args.diameter, "h0_cm": args.h0, "t_bocor_s": args.t_bocor,
                 "d_bocor_cm": args.diam_bocor, "Cd": args.cd, "Cd_bocor": args.cd_bocor,
                 "ada_bocor": False if args.tanpa_bocor else None}
    os.makedirs(args.keluar, exist_ok=True)
    hasil = [proses(path, args, overrides, args.keluar) for path in args.csv]
    ringkas = {"parameter_default": PARAMETER_DEFAULT, "ulangan": hasil, "kelompok": gabungkan(hasil),
               "peringatan": []}
    if any(row["sintetis"] for row in hasil):
        ringkas["peringatan"].append("Sebagian/seluruh data bertanda SINTETIS; bukan hasil eksperimen.")
    if any(v["n_ulangan"] < 5 for v in ringkas["kelompok"].values()):
        ringkas["peringatan"].append("Ada kondisi dengan kurang dari 5 ulangan independen; ketidakpastian antarulangan belum memenuhi rencana proyek.")
    with open(os.path.join(args.keluar, "ringkasan_hasil.json"), "w", encoding="utf-8") as handle:
        json.dump(ringkas, handle, indent=2, ensure_ascii=False, allow_nan=True)

    lines = []
    if ringkas["peringatan"]:
        lines += ["PERINGATAN:"] + ["- " + item for item in ringkas["peringatan"]] + [""]
    for row in hasil:
        lines += [f"{row['berkas']} | {'SINTETIS' if row['sintetis'] else 'EKSPERIMEN'} | d={row['metadata']['d_lubang_cm']} cm | h0={row['metadata']['h0_cm']} cm",
                  f"  Cd latih={row['Cd_fit_latih']:.5f}; galat simulasi uji={row['galat_uji_sim']['rata2_persen']:.3f}% (n={row['galat_uji_sim']['n_valid']})",
                  f"  galat teori uji={row['galat_uji_teori']['rata2_persen']:.3f}%; alarm pertama={row['alarm_pertama_s']}",
                  f"  RK4 galat maksimum langkah terkecil={row['konvergensi_RK4']['galat_maks_terkecil_cm']:.3e} cm", ""]
    lines.append("RINGKASAN KELOMPOK:")
    for key, value in ringkas["kelompok"].items():
        lines.append(f"{key}: n={value['n_ulangan']}, Cd={value['rata2_Cd']:.5f}, uA={value['uA_antarulangan']}, uc={value['uc_baku']}")
    with open(os.path.join(args.keluar, "ringkasan_hasil.txt"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
