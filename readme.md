# Implementação de um Sistema Linux Embarcado para EdgeAI

Este projeto, desenvolvido no âmbito da UNIFEI, utiliza uma Raspberry Pi para monitorar a entrada de uma colmeia, realizando a contagem de abelhas por meio de um modelo de inteligência artificial (YOLO). Além da contagem, o sistema coleta dados de temperatura e umidade do ambiente, armazenando tudo em um banco de dados para análise posterior.

## Apresentações

**Slides da apresentação (Canva)**
[Slides da apresentação (Canva)](https://www.canva.com/design/DAGoaBbKqho/am5u-Ah9rUZkbo8v-qg0ig/view?utm_content=DAGoaBbKqho&utm_campaign=designshare&utm_medium=link2&utm_source=uniquelinks&utlId=ha05e22fc44)

**99 - Machine Learning na Borda: Contagem Inteligente de Abelhas com YOLOv8 e Raspberry Pi (YouTube)**
[99 - Machine Learning na Borda: Contagem Inteligente de Abelhas com YOLOv8 e Raspberry Pi](https://www.youtube.com/watch?v=ymvaTNfxksY&list=PLgs6Y9lVUmUR-PaCcQ38MWHVgOACVQBy2&index=100)

**IESTI05 - Edge AI Machine Learning System Engineering - Embedded Linux Implementation (YouTube)**
[IESTI05 - Edge AI Machine Learning System Engineering - Embedded Linux Implementation](https://youtu.be/fZSM5RJUt9o?t=1)

## Funcionalidades

- **Contagem de Abelhas:** Captura imagens e utiliza um modelo YOLOv8 para detectar e contar abelhas.
- **Monitoramento Ambiental:** Mede temperatura e umidade com um sensor SHT20.
- **Registro de Data/Hora:** Utiliza um módulo RTC (DS1302) para manter a data e hora corretas, mesmo sem conexão com a internet.
- **Armazenamento de Dados:** Salva as contagens e dados dos sensores em um banco de dados SQLite.
- **Controle de Wi-Fi:** Permite ligar e desligar o Wi-Fi através de um botão físico para economia de energia, com um LED indicando o estado.
- **Execução Automática:** Roda como um serviço (`systemd`) que inicia automaticamente com o sistema e se reinicia em caso de falhas.

## Hardware Necessário

- Raspberry Pi (testado no Zero 2 W, mas compatível com outros modelos)
- Módulo de câmera compatível com a Raspberry Pi (ex: OV5647)
- Módulo RTC DS1302 (Relógio de Tempo Real)
- Sensor de Temperatura e Umidade SHT20 (I2C)
- Botão (Push-button)
- LED
- Resistores e fios para conexão

## Tecnologias Utilizadas

- **SO:** Raspberry Pi OS Lite (64-bit)
- **Linguagem:** Python 3
- **IA:** Ultralytics YOLOv8
- **Banco de Dados:** SQLite3
- **Bibliotecas Python:** `ultralytics`, `RPi.GPIO`, `smbus`, etc.
- **Gerenciador de Serviço:** Systemd

---

## ⚙️ Instalação (Tutorial)

O processo de instalação é semi-automatizado por um script. Siga os passos abaixo com atenção.

### Passo 1: Preparação do Sistema Operacional

1.  Instale o **Raspberry Pi OS Lite (64-bit)** em um cartão SD.
2.  Conecte-se à sua Raspberry Pi via SSH. Exemplo:
    ```bash
    ssh seu_usuario@raspberrypi.local
    ```
3.  Atualize o sistema:
    ```bash
    sudo apt-get update && sudo apt-get upgrade -y
    ```

### Passo 2: Execução do Script de Configuração

O script `setup.sh` foi criado para automatizar a maior parte da configuração.

1.  Clone ou copie a pasta do projeto para a sua Raspberry Pi.
2.  Navegue até a pasta do projeto e dê permissão de execução ao script:
    ```bash
    chmod +x setup.sh
    ```
3.  Execute o script:
    ```bash
    ./setup.sh
    ```

O script irá pausar em alguns momentos para que você realize configurações manuais. **Siga as instruções que aparecerão no terminal.**

### Passo 3: Intervenções Manuais (Durante a Execução do Script)

O script abrirá o editor de texto `nano` para três configurações importantes.

#### 1. Configuração da Câmera e Energia (`/boot/firmware/config.txt`)

O script pedirá para você editar este arquivo. Adicione o seguinte conteúdo ao final dele. Isso habilita a câmera e desativa periféricos não utilizados para economizar energia.

```ini
# === CONFIG OTIMIZADO PARA ECONOMIA DE ENERGIA E CÂMERA ===

# Habilita a câmera OV5647
dtoverlay=ov5647,cam0

# Desativa HDMI completamente para economizar energia
hdmi_force_hotplug=0
hdmi_blanking=2

# Desativa vídeo composto (saída analógica)
enable_tvout=0

# Desativa Bluetooth e USB (descomente a linha de Wi-Fi se for usar Ethernet)
#dtoverlay=disable-wifi
dtoverlay=disable-bt
dtoverlay=disable-usb

# Desativa LEDs de atividade da placa
dtparam=act_led_trigger=none
dtparam=act_led_activelow=on
```

> Pressione `Ctrl+O`, `Enter` para salvar e `Ctrl+X` para sair do editor. Depois, pressione `Enter` no terminal para continuar o script.

#### 2. Ativação da Interface I2C (`raspi-config`)

O script abrirá a ferramenta `raspi-config`. Use as setas do teclado para navegar:
`Interfacing Options` -> `I2C` -> `Yes` (para ativar).

> Após ativar, selecione `Finish` e pressione `Enter` no terminal para continuar.

#### 3. Criação do Serviço (`/etc/systemd/system/bee.service`)

O script pedirá para criar o arquivo de serviço. Copie e cole o conteúdo abaixo.
**Atenção:** Altere o `User` e os caminhos em `ExecStart` e `WorkingDirectory` para corresponderem ao seu nome de usuário e à localização do projeto.

```ini
[Unit]
Description=Script Bee - Contagem de abelhas e monitoramento de sensores
After=multi-user.target

[Service]
# IMPORTANTE: Substitua 'gui' pelo seu nome de usuário
ExecStart=/home/gui/bee/bin/python /home/gui/Documents/Projeto/Backup/bee_wat.py
Restart=on-failure
RestartSec=5
User=gui
WorkingDirectory=/home/gui/Documents/Projeto/Backup
StandardOutput=journal
StandardError=journal
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

> Salve com `Ctrl+O`, `Enter` e saia com `Ctrl+X`. Pressione `Enter` no terminal para finalizar o script.

### Passo 4: Finalização

Ao final, o script recomendará uma reinicialização.

```bash
sudo reboot
```

Após reiniciar, o serviço `bee.service` iniciará automaticamente, e o projeto estará em execução.

---

## 🚀 Gerenciando o Serviço

O script principal (`bee_wat.py`) roda como um serviço em segundo plano. Aqui estão os comandos para gerenciá-lo:

- **Verificar o status do serviço:**

  ```bash
  sudo systemctl status bee.service
  ```

- **Ver os logs em tempo real:**

  ```bash
  sudo journalctl -u bee.service -f
  ```

- **Reiniciar o serviço (após fazer alterações no código):**

  ```bash
  sudo systemctl restart bee.service
  ```

- **Parar o serviço:**

  ```bash
  sudo systemctl stop bee.service
  ```

- **Desativar a inicialização automática:**
  ```bash
  sudo systemctl disable bee.service
  ```

---

## 📜 Licença

Este projeto está licenciado sob a [Licença MIT](LICENSE). Fique à vontade para utilizar e modificar o código com a devida atribuição.

---

## 💻 Autor

Desenvolvido por [Guilherme Fernandes](https://github.com/guilhermefernandesk)

<a href="https://www.linkedin.com/in/iguilherme" target="_blank"><img src="https://img.shields.io/badge/-LinkedIn-%230077B5?style=for-the-badge&logo=linkedin&logoColor=white" target="_blank"></a>
