import threading
import time
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from produtor_consumidor import (
    BufferSemaforo, BufferMonitor, Metricas, produtor, consumidor,
)

TRABALHO = 0.001
DURACAO = 1.5


def roda_config(Classe, n_prod, n_cons, N=10, duracao=DURACAO):
    met = Metricas()
    buf = Classe(N, met)
    parar = threading.Event()
    threads = []
    for _ in range(n_prod):
        threads.append(threading.Thread(
            target=produtor, args=(buf, parar, TRABALHO), daemon=True))
    for _ in range(n_cons):
        threads.append(threading.Thread(
            target=consumidor, args=(buf, parar, TRABALHO), daemon=True))

    t0 = time.perf_counter()
    for t in threads:
        t.start()
    time.sleep(duracao)
    parar.set()
    decorrido = time.perf_counter() - t0
    time.sleep(0.1)

    throughput = met.itens_consumidos / decorrido
    espera_media = (met.espera_consumidor / met.itens_consumidos
                    if met.itens_consumidos else 0.0)
    return throughput, met, espera_media


def experimento_throughput():
    print("\n[1/2] Medindo throughput por configuracao...")
    configs = [(1, 1), (2, 1), (1, 2), (2, 2), (4, 4)]
    labels = [f"{p}P/{c}C" for p, c in configs]

    res_sem, res_mon = [], []
    linhas = [("Configuracao", "Throughput Semaforos (itens/s)",
               "Throughput Monitor (itens/s)", "Espera media consumidor (ms)")]

    for (p, c), lab in zip(configs, labels):
        ts, met_s, esp = roda_config(BufferSemaforo, p, c)
        tm, met_m, _ = roda_config(BufferMonitor, p, c)
        res_sem.append(ts)
        res_mon.append(tm)
        linhas.append((lab, f"{ts:.0f}", f"{tm:.0f}", f"{esp*1000:.3f}"))
        print(f"   {lab:7s} | semaforos={ts:8.0f}/s | monitor={tm:8.0f}/s")

    with open("throughput.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(linhas)

    x = range(len(labels))
    largura = 0.38
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar([i - largura/2 for i in x], res_sem, largura, label="Semaforos", color="#2E75B6")
    ax.bar([i + largura/2 for i in x], res_mon, largura, label="Monitor", color="#7FB069")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel("Throughput (itens/s)")
    ax.set_xlabel("Configuracao (Produtores / Consumidores)")
    ax.set_title(f"Throughput por configuracao (Buffer N=10, trabalho={TRABALHO*1000:.0f}ms/item)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig("grafico_throughput.png", dpi=130)
    plt.close(fig)
    print("   -> throughput.csv e grafico_throughput.png gerados.")


def coleta_ocupacao(tempo_prod, tempo_cons, N=10, janela=0.5):
    met = Metricas()
    buf = BufferSemaforo(N, met)
    parar = threading.Event()
    amostras = []

    tp = threading.Thread(target=produtor, args=(buf, parar, tempo_prod), daemon=True)
    tc = threading.Thread(target=consumidor, args=(buf, parar, tempo_cons), daemon=True)
    t0 = time.perf_counter()
    tp.start()
    tc.start()
    while True:
        t = time.perf_counter() - t0
        if t > janela:
            break
        amostras.append((t * 1000.0, buf.ocupacao()))
        time.sleep(0.001)
    parar.set()
    time.sleep(0.05)
    return amostras


def experimento_ocupacao():
    print("\n[2/2] Medindo ocupacao do buffer (produtor rapido vs lento)...")
    rapido = coleta_ocupacao(tempo_prod=0.0,   tempo_cons=0.005)
    lento = coleta_ocupacao(tempo_prod=0.005, tempo_cons=0.0)

    with open("ocupacao.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(("tempo_ms_rapido", "ocupacao_rapido",
                    "tempo_ms_lento", "ocupacao_lento"))
        for i in range(max(len(rapido), len(lento))):
            a = rapido[i] if i < len(rapido) else ("", "")
            b = lento[i] if i < len(lento) else ("", "")
            w.writerow((f"{a[0]:.1f}" if a[0] != "" else "", a[1],
                        f"{b[0]:.1f}" if b[0] != "" else "", b[1]))

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot([t for t, _ in rapido], [o for _, o in rapido],
            label="Produtor rapido (gargalo: consumidor)", color="#C0392B")
    ax.plot([t for t, _ in lento], [o for _, o in lento],
            label="Produtor lento (equilibrio)", color="#2E75B6")
    ax.axhline(10, ls="--", color="gray", alpha=0.7, label="Buffer cheio (N=10)")
    ax.set_ylim(-0.5, 11)
    ax.set_xlabel("Tempo (ms)")
    ax.set_ylabel("Slots ocupados")
    ax.set_title("Ocupacao do buffer (N=10): produtor rapido vs lento")
    ax.legend(loc="center right", fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig("grafico_ocupacao.png", dpi=130)
    plt.close(fig)
    print("   -> ocupacao.csv e grafico_ocupacao.png gerados.")


if __name__ == "__main__":
    print("=" * 70)
    print("EXPERIMENTOS DO PRODUTOR-CONSUMIDOR (dados reais desta maquina)")
    print("=" * 70)
    experimento_throughput()
    experimento_ocupacao()
    print("\nConcluido! Arquivos gerados na pasta:")
    print("  - throughput.csv / grafico_throughput.png")
    print("  - ocupacao.csv   / grafico_ocupacao.png")
