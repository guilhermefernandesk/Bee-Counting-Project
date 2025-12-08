#!/bin/bash
echo "Atualizando pacotes..."
sudo apt-get update && sudo apt-get upgrade -y && sudo apt install git -y


echo "Aumentando memória SWAP..."
sudo dphys-swapfile swapoff
sudo sed -i 's/^CONF_SWAPSIZE=.*/CONF_SWAPSIZE=2000/' /etc/dphys-swapfile
sudo dphys-swapfile setup
sudo dphys-swapfile swapon

echo "Configurando câmera OV5647 e otimizando consumo de energia..."
read -p "Pressione [ENTER] após terminar a edição manual..." 
sudo nano /boot/firmware/config.txt
echo "✅ Edição concluída. Continuando o script..."

echo "Instalando pip..."
sudo apt install -y python3-pip
sudo rm -f /usr/lib/python3.11/EXTERNALLY-MANAGED

echo "Criando ambiente virtual em ~/bee..."
python3 -m venv ~/bee
source ~/bee/bin/activate
echo "✅ Ambiente virtual criado."

echo "Criando estrutura de pastas..."
mkdir -p ~/Documents/Projeto
cd ~/Documents/Projeto

echo "Copie manualmente a pasta Backup para dentro de ~/Documents/Projeto"
echo "Depois pressione ENTER para continuar..."
read
cd ~/Documents/Projeto/Backup
echo "✅ Estrutura de pastas criada."

echo "Instalando dependências do projeto..."
pip install -r requirements.txt
sudo apt install -y libgl1
sudo apt install -y sqlite3
echo "✅ Dependências instaladas."

echo "Configurando I2C"
sudo apt-get install -y python3-smbus
sudo apt-get install -y i2c-tools
echo "Com a interface raspi-config, vá em "Interfacing Options" e ative o I2C."
read -p "Pressione [ENTER] após terminar a edição manual..." 
sudo raspi-config
echo "✅ I2C configurado."

echo "Configurando serviço de inicialização..."
read -p "Pressione [ENTER] após terminar a edição manual..." 
sudo nano /etc/systemd/system/bee.service
echo "✅ Edição concluída. Continuando o script..."

echo "Habilitando e iniciando o serviço..."
sudo systemctl daemon-reexec
sudo systemctl daemon-reload
sudo systemctl enable bee.service
sudo systemctl start bee.service

echo "✅ Configuração concluída. Por segurança, reinicie com: sudo reboot"
echo "Atenção: Após reiniciar, execute source ~/bee/bin/activate para ativar o ambiente virtual."
echo "E cd ~/Documents/Projeto/Backup para entrar na pasta do projeto."
echo "Obrigado por usar o script de configuração!"
