import threading
import time
from produtor_consumidor import BufferQuebrado, Metricas


def main():
    N = 5
    met = Metricas()
    buf = BufferQuebrado(N, met)
    parar = threading.Event()

    estado = {}

    def produtor(nome):
        i = 0
        while not parar.is_set():
            estado[nome] = "tentando inserir"
            buf.inserir(i)
            estado[nome] = "inseriu, rodando"
            i += 1

    print("=" * 70)
    print("DEMONSTRACAO DE DEADLOCK (versao com ordem dos waits INVERTIDA)")
    print("=" * 70)
    print(f"Buffer N={N}. Subindo 3 produtores e 0 consumidores.")
    print("Esperado: o buffer enche, um produtor trava segurando o mutex,")
    print("e todo o sistema congela (deadlock).\n")

    threads = []
    for k in range(3):
        nome = f"Produtor-{k}"
        estado[nome] = "iniciando"
        t = threading.Thread(target=produtor, args=(nome,), daemon=True)
        threads.append(t)
        t.start()

    ultimo = -1
    travado_por = 0.0
    TIMEOUT = 2.0
    intervalo = 0.2
    while travado_por < TIMEOUT:
        time.sleep(intervalo)
        atual = met.itens_produzidos
        if atual == ultimo:
            travado_por += intervalo
        else:
            travado_por = 0.0
        ultimo = atual

    print(">>> DEADLOCK DETECTADO! <<<")
    print(f"A producao parou em {met.itens_produzidos} itens e nao avancou")
    print(f"por mais de {TIMEOUT:.0f} segundos.\n")
    print("Estado de cada thread no momento do bloqueio:")
    print("-" * 50)
    for nome, st in estado.items():
        print(f"  {nome:14s} -> {st}")
    print("-" * 50)
    print(f"Ocupacao do buffer: {buf.ocupacao()}/{N} (cheio)\n")

    print("EXPLICACAO:")
    print("  Um produtor pegou o mutex e depois ficou preso em wait(vazio)")
    print("  porque o buffer estava cheio. Como ele NAO solta o mutex, nenhum")
    print("  consumidor conseguiria esvaziar o buffer. Posse-e-espera + espera")
    print("  circular = deadlock. A solucao correta faz wait(vazio) ANTES de")
    print("  wait(mutex) (ver classe BufferSemaforo).")
    print("=" * 70)


if __name__ == "__main__":
    main()
