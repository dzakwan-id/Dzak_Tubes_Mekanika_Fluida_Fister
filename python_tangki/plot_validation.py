from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

base = Path('/home/sandbox/python_tangki/synthetic_validation/hasil')
ht = np.loadtxt(base / 'd0.30_h20_u1_ht.dat', comments='#')
vt = np.loadtxt(base / 'd0.30_h20_u1_vt.dat', comments='#')
qh = np.loadtxt(base / 'd0.30_h20_u1_qh_eksp.dat', comments='#')
qm = np.loadtxt(base / 'd0.30_h20_u1_qh_model.dat', comments='#')

fig, axes = plt.subplots(1, 3, figsize=(15, 4.2), constrained_layout=True)
fig.suptitle('Validasi pipeline tangki — data sintetis, bukan eksperimen', fontsize=13)
axes[0].errorbar(ht[:, 0], ht[:, 2], yerr=ht[:, 3], fmt='o', ms=2.5, label='sintetis')
axes[0].plot(ht[:, 0], ht[:, 4], label='RK4 piecewise')
axes[0].plot(ht[:, 0], ht[:, 5], '--', label='analitik piecewise')
axes[0].set(xlabel='t (s)', ylabel='h (cm)', title='Tinggi–waktu')
axes[1].errorbar(vt[:, 0], vt[:, 1], yerr=vt[:, 2], fmt='o', ms=2.5, label='sintetis')
axes[1].plot(vt[:, 0], vt[:, 3], label='RK4')
axes[1].plot(vt[:, 0], vt[:, 4], '--', label='analitik')
axes[1].set(xlabel='t (s)', ylabel='V (L)', title='Volume–waktu')
normal = qh[:, 4] == 0
leak = qh[:, 4] > 0
axes[2].errorbar(qh[normal, 0], qh[normal, 1], yerr=qh[normal, 2], fmt='o', ms=2.5, label='event normal')
axes[2].errorbar(qh[leak, 0], qh[leak, 1], yerr=qh[leak, 2], fmt='o', ms=2.5, label='event bocor')
axes[2].plot(qm[:, 0], qm[:, 1], label='model normal')
axes[2].plot(qm[:, 0], qm[:, 2], '--', label='model bocor')
axes[2].set(xlabel='h (cm)', ylabel='Q (mL/s)', title='Debit–tinggi')
for ax in axes:
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
fig.savefig('/home/sandbox/outputs/tangki_pipeline_validation.png', dpi=180)
