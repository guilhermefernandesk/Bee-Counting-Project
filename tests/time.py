# === BIBLIOTECAS ===
from ultralytics import YOLO
from ds1302 import DS1302
from sht20 import SHT20
import sqlite3
import subprocess
import os
import time
import threading
import RPi.GPIO as GPIO

# === CONFIGURAÇÕES ===
MODEL_PATH = './bee_best_ncnn_model'
CAPTURE_DIR = 'capture/'
PROCESSED_DIR = "processed_images/"
DB_PATH = 'bee_count.db'
BATCH_SIZE = 5 
CAPTURE_RAM = False
SAVE_IMAGE = True
WATCHDOG_TIMEOUT = 50  # segundos

BOTAO = 16  # GPIO16 -> Pino 36
LED = 19    # GPIO19 -> Pino 35

# === Configuracao GPIO para BOTAO e LED ===
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
GPIO.setup(BOTAO, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
GPIO.setup(LED, GPIO.OUT)

event = threading.Event()

# Criar diretórios se não existir
os.makedirs(CAPTURE_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)

# Definição dos pinos GPIO
CLK_PIN = 4   # GPIO4 -> Pino 7
DAT_PIN = 5   # GPIO5 -> Pino 29
RST_PIN = 6   # GPIO6 -> Pino 31

# === INICIALIZACAO ===
rtc = DS1302(CLK_PIN, DAT_PIN, RST_PIN)
sht20 = SHT20(port=1, resolution=SHT20.TEMP_RES_11bit)

# Carregar modelo YOLO

model = YOLO(MODEL_PATH, task="detect")


# === FUNÇÕES ===
def setup_database():
   '''Cria o banco de dados e a tabela, se não existirem.'''
   conn = sqlite3.connect(DB_PATH)
   cursor = conn.cursor()
   cursor.execute('''
      CREATE TABLE IF NOT EXISTS bee_counts (
         id INTEGER PRIMARY KEY AUTOINCREMENT,
         timestamp TEXT,
         count INTEGER,
         inference_time TEXT,
         temperature TEXT,
         humidity TEXT
      )
   ''')
   conn.commit()
   conn.close()
def insert_batch(batch):
   '''Insere a inferencia no banco de dados.'''
   conn = None
   try:
      conn = sqlite3.connect(DB_PATH)
      cursor = conn.cursor()
      cursor.executemany('''
            INSERT INTO bee_counts (
                timestamp, count, inference_time, temperature, humidity
            ) VALUES (?, ?, ?, ?, ?)
        ''', batch)
      conn.commit()
   except sqlite3.Error as e:
      print(f"[ERRO][DB] Falha ao inserir batch: {e}")
   finally:
      if conn:
         conn.close()
def getTemperatureHumidity():
   temp = sht20.read_temp()
   humid = sht20.read_humid()
   if temp != sht20.ERROR and humid != sht20.ERROR:
      return temp, humid
   else:
    print("Erro na leitura do sensor.")
def capture(ram=False):
   """Captura uma imagem usando a câmera"""
   timestamp = rtc.getDateTime("file")
   if ram:
      image_path = f"/dev/shm/{timestamp}.jpg"
   else:
      image_path = f"{CAPTURE_DIR}{timestamp}.jpg"
   subprocess.run([
            "rpicam-jpeg",       # Programa chamado (captura imagem JPEG da câmera)
            "-o", image_path,    # Arquivo de saída (salva a imagem no caminho definido por `image_path`)
            "--width", "640",    # Largura da imagem
            "--height", "640",   # Altura da imagem
            "--quality", "85",   # Qualidade JPEG (0 a 100)
            "--nopreview",       # Desativa visualização ao vivo
            "-n",                # Sem interface de preview (não abre janela)
            "--timeout", "1"     # Espera 1 ms antes de capturar (na prática, captura imediata)
            ],
            stdout=subprocess.DEVNULL,    # Ignora saída padrão (oculta prints do terminal)
            stderr=subprocess.DEVNULL,    # Ignora erros (não imprime no terminal)
            check=True                    # Lança erro (Exception) se o comando falhar
            )
   return image_path
def process_image(full_path, save=False):
   '''realiza inferencia'''
   result = model.predict(
      full_path,
      save=save,
      imgsz=640,
      conf=0.3,
      iou=0.3,
      show_labels=False,
      show_boxes=True,
      verbose=False,
      project=".",
      name=PROCESSED_DIR,
      exist_ok=True
      )
   # save the results
   num_bees = len(result[0].boxes.cls) 
   timestamp = rtc.getDateTime("file")
   inference_time = int(result[0].speed['inference'])
   return inference_time, num_bees, timestamp
def clearRamImage(image_path):
   '''Limpa a imagem da RAM.'''
   if os.path.exists(image_path):
      os.remove(image_path)
def cleanup():
   '''Limpa os pinos GPIO'''
   print("Limpando GPIO...")
   rtc.cleanupGPIO()
def watchdog():
   while True:
      signaled = event.wait(WATCHDOG_TIMEOUT)
      if signaled:
         event.clear() 
      else:
         print("Watchdog: processamento travou. Reiniciando processo.")
         cleanup()
         os._exit(1)
def atualiza_led():
    GPIO.output(LED, wifi_ativo())
def wifi_ativo():
    # Executa o comando `rfkill list wifi` e captura a saída
    resultado = subprocess.run(["rfkill", "list", "wifi"], capture_output=True, text=True)
    # Procura a linha com "Soft blocked"
    for linha in resultado.stdout.splitlines():
        if "Soft blocked" in linha:
            status = linha.split(":")[-1].strip()
            return status == "no"  #WIFI está ativo = LED acesso
    return False #WIFI está desativado = LED apagado
def desliga_wifi(): 
    subprocess.run(["sudo", "rfkill", "block", "wifi"])
def liga_wifi():
    subprocess.run(["sudo", "rfkill", "unblock", "wifi"])
def toggle_wifi(channel):
    if wifi_ativo():
        desliga_wifi()
    else:
        liga_wifi()
    atualiza_led()
def pisca_led():
      """Pisca o LED para sinalização."""
      GPIO.output(LED, GPIO.HIGH)
      time.sleep(0.1)
      GPIO.output(LED, GPIO.LOW)
      time.sleep(0.1)
      atualiza_led()

# Configura interrupção
GPIO.add_event_detect(BOTAO, GPIO.RISING, callback=toggle_wifi, bouncetime=300)

atualiza_led()

# === LOOP PRINCIPAL ===
def main():
   try:
      setup_database()
      batch = []
      while True:
         print("Começando...")
         t_start = time.perf_counter()
         # 1. Captura
         image_path = capture(ram=CAPTURE_RAM)
         print(f"tempo para foto {round(time.perf_counter() - t_start, 3)}s") 

         # 2. Processa a imagem
         t_start_modelo = time.perf_counter()
         inference_time, num_bees, timestamp = process_image(image_path, save=SAVE_IMAGE)
         t_end_modelo = time.perf_counter()
         print(f"tempo para carregar o modelo {round(t_end_modelo - t_start_modelo, 3)}s") 
         print(f"Inference time {inference_time}")
         print(f"Bee count: {num_bees}")
         # 3. Lê temperatura e umidade
         temp, humid = getTemperatureHumidity()
         print(f"Temperature: {temp:.2f}°C")
         print(f"Humidity: {humid:.2f}%")
         # 4. Adiciona os dados ao batch
         batch.append((timestamp, num_bees, inference_time, f"{temp:.2f}°C", f"{humid:.2f}%"))
         if len(batch) >= BATCH_SIZE:
            t_start_db = time.perf_counter()
            insert_batch(batch)
            print(f"tempo para salvar no bacno {round(time.perf_counter() - t_start_db, 3)}s") 
            batch.clear() 
         # 5. Apaga a imagem da RAM se necessário
         if CAPTURE_RAM:
            clearRamImage(image_path)
         # 6. Alimenta o watchdog
         event.set()
         # 7. Próxima captura
         print("\n================================")
         t_end = time.perf_counter()
         print(f"Processamento concluído em {round(t_end - t_start, 3)}s") 
         pisca_led()
   # Permite interromper o programa com Ctrl+C
   except KeyboardInterrupt:
      print("Programa interrompido pelo usuário.")
      if batch:
         insert_batch(batch)
   except Exception as e:
      print(f"Erro inesperado: {e}")
   finally:
      cleanup()
      print("Limpeza concluída. Encerrando o programa.")

if __name__ == "__main__":
   t1 = threading.Thread(target=watchdog, daemon=True)
   t2 = threading.Thread(target=main)

   t1.start()
   t2.start()

   t2.join()
