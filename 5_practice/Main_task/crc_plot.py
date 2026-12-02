# -*- coding: utf-8 -*-
# Графики к ПР No5 (CRC). Читает crc_sweep.csv (результат crc.exe).
import csv, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))

k, prob = [], []
with open(os.path.join(HERE, "crc_sweep.csv"), encoding="utf-8") as f:
    for row in csv.DictReader(f):
        k.append(int(row["weight"]))
        prob.append(float(row["prob"]))
k = np.array(k); prob = np.array(prob)

# --- Рис.1: вероятность необнаруженной ошибки vs вес ошибки ---
plt.figure(figsize=(8, 5))
colors = ["#2b6cb0" if kk % 2 == 0 else "#c53030" for kk in k]
plt.bar([str(x) for x in k], prob, color=colors)
plt.axhline(2**-7, ls="--", color="gray", lw=1,
            label=r"$2^{-7}\approx0.0078$ (идеал. CRC)")
plt.xlabel("Вес ошибки k (число искажённых бит)")
plt.ylabel("Вероятность необнаружения")
plt.title("CRC-7, G=(x+1)^7: необнаруженные ошибки по весу (вариант 18)")
plt.legend()
plt.grid(True, axis="y", alpha=0.4)
plt.tight_layout()
plt.savefig(os.path.join(HERE, "crc_undetected_prob.png"), dpi=150)
plt.close()

# --- Рис.2: карта обнаружения одиночных ошибок (все 257 позиций) ---
# G=(x+1)^7 содержит множитель (x+1) => детектирует ВСЕ ошибки нечётного веса.
pos = np.arange(257)
detected = np.ones(257)  # по свипу: обнаружено 257/257
plt.figure(figsize=(8, 3.2))
plt.stem(pos, detected, basefmt=" ", markerfmt="o", linefmt="#2b6cb0")
plt.ylim(-0.1, 1.3)
plt.yticks([0, 1], ["не обнаружена", "обнаружена"])
plt.xlabel("Номер искажённого бита (0..256)")
plt.title("Обнаружение одиночных ошибок: 257/257 (100%)")
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(HERE, "crc_singlebit_detect.png"), dpi=150)
plt.close()

print("Графики созданы: crc_undetected_prob.png, crc_singlebit_detect.png")
