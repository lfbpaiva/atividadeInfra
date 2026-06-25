import threading
import time
import collections


class Metricas:
    def __init__(self):
        self.itens_produzidos = 0
        self.itens_consumidos = 0
        self.amostras_ocupacao = []
        self.espera_produtor = 0.0
        self.espera_consumidor = 0.0
        self._lock = threading.Lock()

    def reg_producao(self, espera):
        with self._lock:
            self.itens_produzidos += 1
            self.espera_produtor += espera

    def reg_consumo(self, espera):
        with self._lock:
            self.itens_consumidos += 1
            self.espera_consumidor += espera


class BufferSemaforo:
    def __init__(self, n, metricas):
        self.N = n
        self.buffer = [None] * n
        self.in_ = 0
        self.out = 0
        self.m = metricas
        self.mutex = threading.Semaphore(1)
        self.vazio = threading.Semaphore(n)
        self.cheio = threading.Semaphore(0)
        self._count = 0

    def inserir(self, item):
        t0 = time.perf_counter()
        self.vazio.acquire()
        espera = time.perf_counter() - t0
        self.mutex.acquire()
        self.buffer[self.in_] = item
        self.in_ = (self.in_ + 1) % self.N
        self._count += 1
        self.mutex.release()
        self.cheio.release()
        self.m.reg_producao(espera)

    def remover(self):
        t0 = time.perf_counter()
        self.cheio.acquire()
        espera = time.perf_counter() - t0
        self.mutex.acquire()
        item = self.buffer[self.out]
        self.out = (self.out + 1) % self.N
        self._count -= 1
        self.mutex.release()
        self.vazio.release()
        self.m.reg_consumo(espera)
        return item

    def ocupacao(self):
        return self._count


class BufferMonitor:
    def __init__(self, n, metricas):
        self.N = n
        self.buffer = collections.deque()
        self.m = metricas
        self.cond = threading.Condition()

    def inserir(self, item):
        t0 = time.perf_counter()
        with self.cond:
            while len(self.buffer) == self.N:
                self.cond.wait()
            espera = time.perf_counter() - t0
            self.buffer.append(item)
            self.cond.notify_all()
        self.m.reg_producao(espera)

    def remover(self):
        t0 = time.perf_counter()
        with self.cond:
            while len(self.buffer) == 0:
                self.cond.wait()
            espera = time.perf_counter() - t0
            item = self.buffer.popleft()
            self.cond.notify_all()
        self.m.reg_consumo(espera)
        return item

    def ocupacao(self):
        return len(self.buffer)


class BufferQuebrado:
    def __init__(self, n, metricas):
        self.N = n
        self.buffer = [None] * n
        self.in_ = 0
        self.out = 0
        self.m = metricas
        self.mutex = threading.Semaphore(1)
        self.vazio = threading.Semaphore(n)
        self.cheio = threading.Semaphore(0)
        self._count = 0

    def inserir(self, item):
        self.mutex.acquire()
        self.vazio.acquire()
        self.buffer[self.in_] = item
        self.in_ = (self.in_ + 1) % self.N
        self._count += 1
        self.mutex.release()
        self.cheio.release()
        self.m.reg_producao(0.0)

    def remover(self):
        self.mutex.acquire()
        self.cheio.acquire()
        item = self.buffer[self.out]
        self.out = (self.out + 1) % self.N
        self._count -= 1
        self.mutex.release()
        self.vazio.release()
        self.m.reg_consumo(0.0)
        return item

    def ocupacao(self):
        return self._count


def produtor(buf, parar, tempo_producao=0.0):
    i = 0
    while not parar.is_set():
        if tempo_producao:
            time.sleep(tempo_producao)
        buf.inserir(i)
        i += 1


def consumidor(buf, parar, tempo_consumo=0.0):
    while not parar.is_set():
        if tempo_consumo:
            time.sleep(tempo_consumo)
        try:
            buf.remover()
        except Exception:
            break


if __name__ == "__main__":
    print("Demonstracao rapida da SOLUCAO BASE (semaforos), N=10, 2P/2C, 1 segundo\n")
    met = Metricas()
    buf = BufferSemaforo(10, met)
    parar = threading.Event()
    threads = []
    for _ in range(2):
        threads.append(threading.Thread(target=produtor, args=(buf, parar)))
    for _ in range(2):
        threads.append(threading.Thread(target=consumidor, args=(buf, parar)))
    for t in threads:
        t.daemon = True
        t.start()
    time.sleep(1.0)
    parar.set()
    time.sleep(0.2)
    print(f"Itens produzidos : {met.itens_produzidos}")
    print(f"Itens consumidos : {met.itens_consumidos}")
    print(f"Throughput        : {met.itens_consumidos} itens/s (1 s de execucao)")
    print("\nOK! Para gerar tabelas e graficos completos rode:  python experimentos.py")
