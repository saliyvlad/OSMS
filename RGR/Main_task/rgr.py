# -*- coding: utf-8 -*-
# РГР по ОСМС. Сквозная модель передатчика/приёмника:
# ASCII -> CRC (работа 5) -> последовательность Голда (работа 4) -> амплитудная
# модуляция -> гауссов шум -> корреляционная синхронизация -> демодуляция по
# порогу -> проверка CRC -> ASCII-декодер -> спектры при разной длине символа.
# Салий Владислав Павлович, ИКС-431, вариант 18.
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
np.random.seed(18)

# --------------------------- ПАРАМЕТРЫ (п.1 и ввод) ---------------------------
# п.1: имя и фамилия латиницей (по умолчанию; можно передать в stdin)
name = "Saliy Vladislav"
if not sys.stdin.isatty():
    try:
        line = sys.stdin.readline().strip()
        if line:
            name = line
    except Exception:
        pass

# Вариант 18: порождающий полином CRC из работы No5
G_BITS = [1,1,1,1,1,1,1,1]          # G = x7+x6+x5+x4+x3+x2+x+1 = 11111111
CRC_LEN = len(G_BITS) - 1           # 7 бит (M)

# Последовательность Голда из работы No4 (вариант 18, схема рис. 4.5)
GOLD = [int(c) for c in "1101010011011111100000010110101"]   # 31 бит (G)
GOLD_LEN = len(GOLD)

# Параметры модуляции/канала (вводятся «с клавиатуры»; здесь значения по умолчанию)
N = 8           # отсчётов на бит (п.5)
FS = 8000.0     # частота дискретизации, Гц (п.7,13)
OFFSET = 100    # позиция вставки сигнала в нулевой массив (п.6), 0..N*(L+M+G)
SIGMA = 0.20    # СКО гауссова шума (п.7)
THRESH = 0.5    # порог решения 0/1 (п.9)

log = []
def p(*a):
    s = " ".join(str(x) for x in a)
    log.append(s); print(s)

# --------------------------- CRC (из работы No5) ---------------------------
def poly_div_remainder(work, G):
    work = list(work); r = len(G) - 1
    for i in range(len(work) - len(G) + 1):
        if work[i]:
            for j in range(len(G)):
                work[i + j] ^= G[j]
    return work[-r:]

def compute_crc(data, G):
    return poly_div_remainder(data + [0]*(len(G)-1), G)

def error_detected(tx, G):
    return any(poly_div_remainder(tx, G))

# --------------------------- ASCII-кодер ---------------------------
def ascii_encode(text):
    bits = []
    for ch in text:
        bits += [(ord(ch) >> (7 - k)) & 1 for k in range(8)]
    return bits

def ascii_decode(bits):
    out = []
    for i in range(0, len(bits) - 7, 8):
        v = 0
        for k in range(8):
            v = (v << 1) | bits[i + k]
        out.append(chr(v))
    return "".join(out)

# --------------------------- п.2: биты данных ---------------------------
data_bits = ascii_encode(name)
L = len(data_bits)
p("="*64)
p(" РГР ОСМС. Вариант 18. Сквозная модель канала связи.")
p("="*64)
p(f"\n[п.1] Имя/фамилия латиницей: \"{name}\"")
p(f"[п.2] ASCII-кодирование: {len(name)} симв. -> L = {L} бит")
p(f"      первые 32 бита: {''.join(map(str, data_bits[:32]))}...")

# --------------------------- п.3: CRC данных ---------------------------
crc = compute_crc(data_bits, G_BITS)
data_crc = data_bits + crc
M = len(crc)
p(f"\n[п.3] CRC (G={''.join(map(str,G_BITS))}, M={M} бит): {''.join(map(str,crc))}")
p(f"      data+CRC: {L+M} бит")

# --------------------------- п.4: синхросигнал Голда ---------------------------
full_bits = GOLD + data_crc
Gsym = GOLD_LEN
p(f"\n[п.4] Синхросигнал = код Голда (работа No4), {Gsym} бит:")
p(f"      {''.join(map(str,GOLD))}")
p(f"      Полная последовательность [Голд|data|CRC] = {len(full_bits)} бит")

# --------------------------- п.5: амплитудная модуляция ---------------------------
def modulate(bits, n):
    return np.repeat(np.array(bits, dtype=float), n)

wave = modulate(full_bits, N)                      # длина N*(L+M+G)
sig_len = N * len(full_bits)
p(f"\n[п.5] Модуляция: N={N} отсч/бит -> временных отсчётов = {sig_len}")

# --------------------------- п.6: вставка в нулевой массив ---------------------------
total_len = 2 * sig_len
offset = min(OFFSET, total_len - sig_len)
signal = np.zeros(total_len)
signal[offset:offset+sig_len] = wave
p(f"\n[п.6] Нулевой массив длиной 2*N*(L+M+G) = {total_len}; сигнал вставлен с отсчёта {offset}")

# --------------------------- п.7: шум ---------------------------
noise = np.random.normal(0.0, SIGMA, total_len)
received = signal + noise
p(f"\n[п.7] Гауссов шум: mu=0, sigma={SIGMA}. Принятый сигнал = Signal + noise (длина {total_len})")

# --------------------------- п.8: корреляционная синхронизация ---------------------------
tmpl = modulate(GOLD, N)
tmpl_pm = 2*tmpl - 1.0                 # переводим 0/1 -> -1/+1
recv_pm = 2*received - 1.0
n_tmpl = len(tmpl_pm)
corr = np.array([np.dot(recv_pm[s:s+n_tmpl], tmpl_pm) for s in range(total_len - n_tmpl + 1)])
sync_start = int(np.argmax(corr))
p(f"\n[п.8] Корреляционный приём: пик корреляции на отсчёте {sync_start} "
  f"(реально сигнал начался на {offset}; ошибка = {abs(sync_start-offset)} отсч.)")
p(f"      -> синхронизация найдена, лишние отсчёты до {sync_start} отброшены")

# --------------------------- п.9: демодуляция по порогу ---------------------------
demod_bits = []
for i in range(len(full_bits)):
    seg = received[sync_start + i*N : sync_start + (i+1)*N]
    demod_bits.append(1 if np.mean(seg) > THRESH else 0)
demod_bits = demod_bits[:len(full_bits)]
p(f"\n[п.9] Демодуляция по порогу P={THRESH}: получено {len(demod_bits)} бит "
  f"(Голд+data+CRC)")

# --------------------------- п.10: удалить синхросигнал ---------------------------
data_crc_rx = demod_bits[Gsym:]
p(f"\n[п.10] Удалён синхросигнал ({Gsym} бит) -> data+CRC = {len(data_crc_rx)} бит")

# --------------------------- п.11: проверка CRC ---------------------------
err = error_detected(data_crc_rx, G_BITS)
p(f"\n[п.11] Проверка CRC на приёмнике: остаток = "
  f"{''.join(map(str, poly_div_remainder(data_crc_rx, G_BITS)))} -> "
  f"{'ОШИБКА' if err else 'ошибок нет'}")

# --------------------------- п.12: ASCII-декодер ---------------------------
if not err:
    data_rx = data_crc_rx[:L]
    text_rx = ascii_decode(data_rx)
    p(f"[п.12] Удалён CRC, ASCII-декодирование -> восстановленный текст: \"{text_rx}\"")
    p(f"      Совпадение с переданным: {text_rx == name}")
else:
    p("[п.12] Данные повреждены CRC-проверкой — декодирование не выполнено.")

# --------------------------- п.13: спектры ---------------------------
def spectrum(x, fs):
    X = np.fft.fftshift(np.fft.fft(x))
    mag = np.abs(X)
    f = np.fft.fftshift(np.fft.fftfreq(len(x), 1.0/fs))
    mag_db = 20*np.log10(mag/mag.max() + 1e-12)
    return f, mag_db

tx_f, tx_m = spectrum(signal, FS)
rx_f, rx_m = spectrum(received, FS)

fig, ax = plt.subplots(2, 1, figsize=(9, 7))
ax[0].plot(tx_f, tx_m, color="#2b6cb0", lw=1)
ax[0].set_title("Спектр передаваемого сигнала (чистый)")
ax[0].set_xlabel("Частота, Гц"); ax[0].set_ylabel("|X|, дБ")
ax[0].set_xlim(-FS/2, FS/2); ax[0].grid(alpha=0.3)
ax[1].plot(rx_f, rx_m, color="#c53030", lw=1)
ax[1].set_title("Спектр принимаемого (зашумлённого) сигнала")
ax[1].set_xlabel("Частота, Гц"); ax[1].set_ylabel("|X|, дБ")
ax[1].set_xlim(-FS/2, FS/2); ax[1].grid(alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(HERE, "rgr_spectra_tx_rx.png"), dpi=150); plt.close()

# три длительности символа: N/2, N, 2N
fig, ax = plt.subplots(figsize=(9, 5))
for nn, lbl, col in [(N//2, f"короткий символ (N={N//2})", "#c53030"),
                     (N,    f"средний символ (N={N})", "#2b6cb0"),
                     (2*N,  f"длинный символ (N={2*N})", "#2f855a")]:
    w = modulate(full_bits, nn)
    s = np.zeros(2*len(w)); s[:len(w)] = w
    f, m = spectrum(s, FS)
    ax.plot(f, m, lw=1, color=col, label=lbl)
ax.set_xlim(-FS/2, FS/2)
ax.set_xlabel("Частота, Гц"); ax.set_ylabel("|X|, дБ (норм.)")
ax.set_title("Спектры при разной длительности символа (битовая скорость = FS/N)")
ax.legend(); ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(HERE, "rgr_spectra_durations.png"), dpi=150); plt.close()

# --------------------------- графики последовательностей ---------------------------
# Рис: биты данных + модулированный сигнал
fig, ax = plt.subplots(2, 1, figsize=(9, 5.5))
ax[0].stem(np.arange(L), data_bits, basefmt=" ", markerfmt="o", linefmt="#2b6cb0")
ax[0].set_title(f"[п.2] ASCII-биты имени ({L} бит)"); ax[0].set_ylabel("бит")
ax[0].set_ylim(-0.2, 1.3); ax[0].grid(alpha=0.3)
ax[1].plot(np.arange(sig_len), wave, color="#2f855a", lw=1)
ax[1].set_title(f"[п.5] Модулированный сигнал (N={N} отсч/бит)"); ax[1].set_xlabel("отсчёт")
ax[1].set_ylabel("амплитуда"); ax[1].grid(alpha=0.3)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "rgr_bits_modulation.png"), dpi=150); plt.close()

# Рис: полная последовательность (Голд|data|CRC)
fig, ax = plt.subplots(figsize=(9, 3.2))
ax.stem(np.arange(len(full_bits)), full_bits, basefmt=" ", markerfmt="o", linefmt="#2b6cb0")
ax.axvline(Gsym, color="gray", ls="--", lw=1, label="конец Голда")
ax.axvline(Gsym+L, color="orange", ls="--", lw=1, label="конец data")
ax.set_title(f"[п.4] Полная последовательность [Голд|data|CRC] = {len(full_bits)} бит")
ax.set_xlabel("номер бита"); ax.set_ylabel("бит"); ax.set_ylim(-0.2, 1.3)
ax.legend(); ax.grid(alpha=0.3)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "rgr_full_sequence.png"), dpi=150); plt.close()

# Рис: сигнал в шуме + корреляционный пик
fig, ax = plt.subplots(2, 1, figsize=(9, 6))
ax[0].plot(np.arange(total_len), received, color="#718096", lw=0.6)
ax[0].plot(np.arange(total_len), signal, color="#2b6cb0", lw=0.8, alpha=0.6)
ax[0].set_title(f"[п.7] Принятый зашумлённый сигнал (σ={SIGMA})"); ax[0].set_xlabel("отсчёт")
ax[0].set_ylabel("амплитуда"); ax[0].grid(alpha=0.3)
ax[1].plot(np.arange(len(corr)), corr, color="#c53030", lw=1)
ax[1].axvline(sync_start, color="k", ls="--", lw=1, label=f"пик = {sync_start}")
ax[1].set_title("[п.8] Корреляционный приём: поиск начала синхросигнала")
ax[1].set_xlabel("отсчёт"); ax[1].set_ylabel("корреляция"); ax[1].legend(); ax[1].grid(alpha=0.3)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "rgr_sync_correlation.png"), dpi=150); plt.close()

# --------------------------- сохранение консоли ---------------------------
with open(os.path.join(HERE, "rgr_output.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(log) + "\n")
print("\nГотово: rgr_output.txt + 5 PNG (bits_modulation, full_sequence, sync_correlation, spectra_tx_rx, spectra_durations)")
