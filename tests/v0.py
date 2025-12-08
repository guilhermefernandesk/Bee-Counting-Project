#NCNN_SIMPLES_OTIMIZADO

from ultralytics import YOLO 
import subprocess, time, os
import sqlite3

MODEL_PATH = './bee_best_ncnn_model'
DB_PATH = 'benchmark.db'
model = YOLO(MODEL_PATH, task="detect") 
MODELO = "NCNN_SIMPLES_OTIMIZADO"


def setup_database():
   '''Cria o banco de dados e a tabela, se não existirem.'''
   conn = sqlite3.connect(DB_PATH)
   cursor = conn.cursor()
   cursor.execute('''
      CREATE TABLE IF NOT EXISTS benchmark (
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
            INSERT INTO benchmark  (
                modelo, captura, inferencia, inferencia_time, tempo_total
            ) VALUES (?, ?, ?, ?, ?)
        ''', row)
      conn.commit()
   except sqlite3.Error as e:
      print(f"[ERRO][DB] Falha ao inserir batch: {e}")
   finally:
      if conn:
         conn.close()


def main():
   n_testes = 15
   batch = []
   tempos = []

   setup_database()

   for i in range(n_testes):
      print(f"\n[Ciclo {i+1}]")
      
      # === CAPTURA ===
      image_path = f"/dev/shm/{i}.jpg" #RAM
      t0 = time.time()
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
      t1 = time.time()
      print(f"🟡 Captura: {(t1 - t0)*1000:.2f} ms")
      captura = f"{(t1 - t0)*1000:.2f}"

      # === INFERÊNCIA ===
      results = model.predict(image_path, verbose=False, save=False, imgsz=640, conf=0.3, iou=0.3)
      inference_time = int(results[0].speed['inference'])
      t2 = time.time()
      print(f"🔵 Inferência: {(t2 - t1)*1000:.2f} ms")
      inferencia = f"{(t2 - t1)*1000:.2f}"

      
      # === TEMPO TOTAL ===
      tempo_total_num = (t2 - t0) * 1000
      print(f"✅ Tempo total: {tempo_total_num:.2f} ms")
      tempo_total = f"{tempo_total_num:.2f}"

      batch.append((MODELO,captura,inferencia,inference_time,tempo_total))
      tempos.append(tempo_total_num)

      os.remove(image_path)

   print("Programa finalizado com sucesso!")
   insert_batch(batch)
   batch.clear()
   media = sum(tempos) / len(tempos)
   print(f"\n📊 Tempo médio total: {media:.2f} ms")

if __name__ == "__main__":
   main()
