# NCNN_AVANCADO_OTIMIZADO (UPGRADE)

from ultralytics import YOLO 
import subprocess, time, os
import sqlite3
from ds1302 import DS1302
from sht20 import SHT20
import RPi.GPIO as GPIO
import threading

# === CONFIGURAÇÕES ===
MODEL_PATH = './bee_best_ncnn_model'
CAPTURE_DIR = 'capture/'
PROCESSED_DIR = "processed_images/"
DB_PATH = 'benchmark2.db'
BATCH_SIZE = 5 
CAPTURE_RAM = False
SAVE_IMAGE = True
MODELO = "V5"
WATCHDOG_TIMEOUT = 50  # segundos

# Definição dos pinos GPIO
BOTAO = 16  # GPIO16 -> Pino 36
LED = 19    # GPIO19 -> Pino 35

CLK_PIN = 4   # GPIO4 -> Pino 7
DAT_PIN = 5   # GPIO5 -> Pino 29
RST_PIN = 6   # GPIO6 -> Pino 31

# === Configuracao GPIO para BOTAO e LED ===
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
GPIO.setup(BOTAO, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
GPIO.setup(LED, GPIO.OUT)

event = threading.Event()

# Criar diretórios se não existir
os.makedirs(CAPTURE_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)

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
      CREATE TABLE IF NOT EXISTS benchmark2 (
         id INTEGER PRIMARY KEY AUTOINCREMENT,
         modelo TEXT,
         captura TEXT,
         inferencia TEXT,
         inferencia_time TEXT,
         tempo_total TEXT
      )
   ''')
   conn.commit()
   conn.close()

def insert_batch(
      batch
):
   '''Insere a inferencia no banco de dados.'''
   conn = None
   try:
      conn = sqlite3.connect(DB_PATH)
      cursor = conn.cursor()
      for row in batch:
         cursor.execute('''
            INSERT INTO benchmark2  (
                modelo, captura, inferencia, inferencia_time, tempo_total
            ) VALUES (?, ?, ?, ?, ?)
        ''', row)
      conn.commit()
   except sqlite3.Error as e:
      print(f"[ERRO][DB] Falha ao inserir batch: {e}")
   finally:
      if conn:
         conn.close()

def cleanup():
   '''Limpa os pinos GPIO'''
   print("Limpando GPIO...")
   rtc.cleanupGPIO()

def capture():
   """Captura uma imagem usando a câmera"""
   timestamp = rtc.getDateTime("file")
   if CAPTURE_RAM:
      image_path = f"/dev/shm/{timestamp}.jpg"
   else:
      image_path = f"{CAPTURE_DIR}{timestamp}.jpg"
   subprocess.run([
            "rpicam-jpeg",       # Programa chamado (captura imagem JPEG da câmera)
            "-o", image_path,    # Arquivo de saída (salva a imagem no caminho definido por `image_path`)
            "--width", "640",    # Largura da imagem
            "--height", "640",   # Altura da imagem
            "--quality", "85",   # Qualidade JPEG (0 a 100)
            "--nopreview",        # Desativa visualização ao vivo
            "-n",                # Sem interface de preview (não abre janela)
            "--timeout", "1"    # Espera 1 ms antes de capturar (na prática, captura imediata)
            ],
            stdout=subprocess.DEVNULL,    # Ignora saída padrão (oculta prints do terminal)
            stderr=subprocess.DEVNULL,    # Ignora erros (não imprime no terminal)
            check=True                    # Lança erro (Exception) se o comando falhar
            )
   return image_path

def clearRamImage(image_path):
   '''Limpa a imagem da RAM.'''
   if os.path.exists(image_path):
      os.remove(image_path)

def process_image(full_path):
   '''realiza inferencia'''
   result = model.predict(full_path,  verbose=False, save=SAVE_IMAGE, imgsz=640, conf=0.3, iou=0.3)
   # save the results
   num_bees = len(result[0].boxes.cls) 
   timestamp = rtc.getDateTime("file")
   inference_time = int(result[0].speed['inference'])
   return inference_time, num_bees, timestamp

def getTemperatureHumidity():
   temp = sht20.read_temp()
   humid = sht20.read_humid()
   if temp != sht20.ERROR and humid != sht20.ERROR:
      return temp, humid
   else:
    print("Erro na leitura do sensor.")
    return None, None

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

def watchdog():
   while True:
      signaled = event.wait(WATCHDOG_TIMEOUT)
      if signaled:
         event.clear() 
      else:
         print("Watchdog: processamento travou. Reiniciando processo.")
         cleanup()
         os._exit(1)

# Configura interrupção
GPIO.add_event_detect(BOTAO, GPIO.RISING, callback=toggle_wifi, bouncetime=300)

atualiza_led()

# === LOOP PRINCIPAL ===
def main():
   try:
      n_testes = 50
      batch = []
      tempos = []
      setup_database()
      while True:
         for i in range(n_testes):
            print(f"\n[Ciclo {i+1}]")

            # === 1. CAPTURA ===
            t0 = time.time()
            image_path = capture()
            t1 = time.time()
            print(f"🟡 Captura: {(t1 - t0)*1000:.2f} ms")
            captura = f"{(t1 - t0)*1000:.2f}"

            # === 2. INFERÊNCIA ===
            inference_time, num_bees, timestamp = process_image(image_path)
            t2 = time.time()
            print(f"🔵 Inferência: {inference_time} ms")
            inferencia = f"{(t2 - t1)*1000:.2f}"

            # === 3. LÊ TEMPERATURA E UMIDADE ===
            temp, humid = getTemperatureHumidity()

            # === TEMPO TOTAL ===
            tempo_total_num = (t2 - t0) * 1000
            print(f"✅ Tempo total: {tempo_total_num:.2f} ms")
            tempo_total = f"{tempo_total_num:.2f}"

            # === 4. ADICIONA DADOS AO BATCH ===
            # batch.append((timestamp, num_bees, inference_time, f"{temp:.2f}°C", f"{humid:.2f}%"))
            batch.append((MODELO,captura,inferencia,inference_time,tempo_total))
            tempos.append(tempo_total_num)
            if len(batch) >= BATCH_SIZE:
               insert_batch(batch)
               batch.clear() 

           
            # === 5. APAGA A IMAGEM DA RAM SE NECESSÁRIO ===
            if CAPTURE_RAM:
               clearRamImage(image_path)
            # === 6. ALIMENTA O WATCHDOG ===
            event.set()
            # === 7. PRÓXIMA CAPTURA ===
            pisca_led()

         media = sum(tempos) / len(tempos)
         print(f"\n📊 Tempo médio total: {media:.2f} ms")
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
