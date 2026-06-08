# Boneco de Neve IA — Classificação de Mobs do Minecraft com Arduino

## 1. Visão geral

Este projeto implementa um sistema inspirado no **Boneco de Neve do Minecraft**, integrando **Inteligência Artificial**, **Visão Computacional** e **Arduino**.

A ideia principal é reconhecer mobs do Minecraft pela câmera e decidir se o sistema deve ou não realizar um disparo físico. Caso o mob identificado seja hostil, o Python envia um comando para o Arduino. O Arduino então aciona um motor DC e um servo motor, simulando o disparo de uma bolinha.

O projeto foi desenvolvido como uma aplicação prática de classificação de imagens, comunicação serial e acionamento físico por microcontrolador.

---

## 2. Objetivo

O objetivo do projeto é criar um sistema capaz de:

- capturar imagens em tempo real usando uma câmera;
- reconhecer mobs do Minecraft usando um modelo de IA;
- classificar o mob como hostil ou pacífico;
- evitar disparos falsos usando regras de segurança;
- enviar um comando serial para o Arduino quando um mob hostil for confirmado;
- acionar motor e servo motor para simular o disparo.

---

## 3. Problema abordado

O problema consiste em fazer uma máquina identificar visualmente mobs do Minecraft e tomar uma decisão automática:

```text
Mob hostil   → autorizar disparo
Mob pacífico → não disparar
```

A maior dificuldade do projeto não é apenas reconhecer imagens limpas do jogo, mas lidar com condições reais de câmera, como:

- variação de iluminação;
- brilho estourado;
- ângulo diferente;
- perda de nitidez;
- objetos no fundo;
- ruído da câmera.

Por isso, além de prints do jogo, também foram utilizadas capturas em condições próximas da demonstração real.

---

## 4. Classes utilizadas

O modelo foi treinado com **8 classes de mobs**.

### Mobs hostis

- `creeper`
- `enderman`
- `esqueleto`
- `zumbi`

### Mobs pacíficos

- `vaca`
- `ovelha`
- `aldeao`
- `burro`

A decisão final do sistema é baseada no grupo da classe reconhecida:

```text
creeper, enderman, esqueleto, zumbi → hostil
vaca, ovelha, aldeao, burro         → pacífico
```

---

## 5. Base de dados

A base de dados foi construída com imagens de mobs do Minecraft, organizadas por classe. Foram utilizados prints do jogo e imagens capturadas pela câmera, para aproximar o treinamento do cenário real de uso.

A estrutura utilizada no treinamento segue o padrão do **YOLO Classification**:

```text
dataset_mobs/
├── train/
│   ├── creeper/
│   ├── enderman/
│   ├── esqueleto/
│   ├── zumbi/
│   ├── vaca/
│   ├── ovelha/
│   ├── aldeao/
│   └── burro/
└── val/
    ├── creeper/
    ├── enderman/
    ├── esqueleto/
    ├── zumbi/
    ├── vaca/
    ├── ovelha/
    ├── aldeao/
    └── burro/
```

A divisão adotada foi aproximadamente:

```text
70% treino
30% validação
```

O dataset completo não foi incluído no repositório para evitar deixar o projeto muito pesado. O repositório contém os códigos, o modelo final treinado e a explicação detalhada da base.

Para permitir que qualquer pessoa teste o modelo após clonar o repositório, foi incluída uma pasta `exemplos/` com uma amostra reduzida da base:

```text
exemplos/
├── creeper/     → 10 imagens
├── enderman/    → 10 imagens
├── esqueleto/   → 10 imagens
├── zumbi/       → 10 imagens
├── vaca/        → 10 imagens
├── ovelha/      → 10 imagens
├── aldeao/      → 10 imagens
└── burro/       → 10 imagens
```

No total, essa pasta possui **80 imagens**, sendo **10 de cada classe**. Ela não substitui o dataset completo usado no treinamento, mas permite executar um teste rápido do modelo final usando o script `src/testar_modelo.py`.

---

## 6. Modelo utilizado

A versão principal do projeto utiliza **YOLOv8 para classificação de imagens**, por meio da biblioteca `ultralytics`.

Modelo base utilizado no treinamento:

```python
YOLO("yolov8s-cls.pt")
```

Modelo final utilizado na aplicação:

```text
models/best.pt
```

A escolha por classificação foi feita porque o objetivo principal da entrega é identificar qual mob está na imagem e decidir se deve ou não disparar. A detecção de objetos com bounding boxes foi analisada como melhoria futura, mas exigiria anotar manualmente caixas ao redor dos mobs.

---

## 7. Pipeline do projeto

O funcionamento geral do sistema é:

```text
Câmera
↓
Captura do frame com OpenCV
↓
Recorte da área central da imagem
↓
Classificação com YOLOv8
↓
Verificação da confiança mínima
↓
Confirmação por 5 frames consecutivos
↓
Decisão: hostil ou pacífico
↓
Envio do comando para o Arduino
↓
Acionamento do motor e do servo
```

Resumo:

```text
Câmera → IA → Decisão → Arduino → Disparo
```

---

## 8. Estratégias de segurança

Como o sistema pode acionar um mecanismo físico, foram aplicadas regras de segurança para evitar disparos incorretos.

### 8.1 Confiança mínima

O sistema só considera uma classificação válida quando a confiança é maior ou igual a:

```text
80%
```

### 8.2 Confirmação por múltiplos frames

A classificação precisa aparecer por:

```text
5 frames consecutivos
```

Isso evita que um erro momentâneo da câmera ou do modelo acione o Arduino.

### 8.3 Comando enviado

O Python envia comandos simples para o Arduino:

```text
H = mob hostil confirmado / disparar
N = não disparar
```

A lógica principal é:

```text
Se classe ∈ [creeper, enderman, esqueleto, zumbi]
    envia H
Senão
    envia N
```

---

## 9. Performance do modelo

A versão final do modelo apresentou o seguinte desempenho no conjunto de validação:

```text
Acurácia na validação: 848/864 = 98,15%
Total de erros: 16
```

A avaliação completa foi feita usando imagens separadas do treino. Para o repositório público, foi disponibilizada uma amostra menor em `exemplos/`, permitindo testar o modelo sem enviar todo o dataset. Os erros ocorreram principalmente entre classes visualmente parecidas, como:

- burro e vaca;
- vaca e ovelha;
- creeper e enderman;
- esqueleto e vaca.

Mesmo com alguns erros pontuais, a aplicação em tempo real utiliza confiança mínima e confirmação por múltiplos frames, reduzindo o risco de disparos incorretos.

---

## 10. Integração com Arduino

A comunicação entre Python e Arduino é feita por **Serial**, usando a biblioteca `pyserial`.

Quando um mob hostil é confirmado, o Python envia:

```text
H
```

Quando o resultado é pacífico, incerto ou inválido, o Python envia:

```text
N
```

---

## 11. Funcionamento físico do Arduino

Quando o Arduino recebe `H`, ele executa a sequência de disparo:

```text
Recebe H
↓
Liga o motor DC pelo transistor/MOSFET
↓
Aguarda 1 segundo
↓
Aciona o servo motor
↓
Servo libera a bolinha
↓
Motor continua ligado até completar 5 segundos
↓
Motor desliga
```

O motor é utilizado para girar uma roda, enquanto o servo libera a bolinha no momento correto.

---

## 12. Cuidados com o circuito

O motor DC não deve ser ligado diretamente ao Arduino, pois pode consumir mais corrente do que um pino da placa suporta.

O circuito recomendado utiliza:

- fonte externa para o motor;
- transistor ou MOSFET adequado;
- GND comum entre Arduino e fonte externa;
- diodo de proteção em paralelo com o motor;
- resistor no gate/base do transistor;
- resistor pull-down, se estiver usando MOSFET.

Esses cuidados reduzem o risco de queimar componentes, principalmente por causa dos picos de tensão gerados pelo motor ao desligar.

---

## 13. Tecnologias utilizadas

- Python
- OpenCV
- Ultralytics YOLOv8
- PyTorch
- NumPy
- PySerial
- Arduino IDE
- Arduino
- Motor DC
- Servo motor
- Transistor/MOSFET

---

## 14. Estrutura do repositório

```text
BonecoDeNeveIA/
├── README.md
├── requirements.txt
├── .gitignore
├── instalar.bat
├── iniciar_fake.bat
├── iniciar_arduino.bat
│
├── src/
│   ├── detectar_camera_arduino.py
│   ├── detectar_camera_arduino_fake.py
│   ├── testar_modelo.py
│   ├── treinar_class.py
│   ├── organizar_dados.py
│   └── gerar_exemplos.py
│
├── arduino/
│   └── boneco_de_neve_disparo.ino
│
├── models/
│   └── best.pt
│
└── exemplos/
    ├── creeper/
    ├── enderman/
    ├── esqueleto/
    ├── zumbi/
    ├── vaca/
    ├── ovelha/
    ├── aldeao/
    └── burro/
```

---

## 15. Arquivos principais

### `src/organizar_dados.py`

Organiza as imagens do dataset nas pastas de treino e validação.

### `src/treinar_class.py`

Treina o modelo de classificação usando YOLOv8.

### `src/testar_modelo.py`

Testa o modelo final usando as imagens da pasta `exemplos/`. Essa pasta contém 80 imagens incluídas no repositório, sendo 10 imagens de cada mob. Assim, quem clonar o projeto consegue validar o funcionamento do modelo sem precisar baixar o dataset completo.

### `src/detectar_camera_arduino.py`

Executa a versão com câmera e Arduino físico.

### `src/detectar_camera_arduino_fake.py`

Executa uma versão sem Arduino físico, simulando no terminal quando motor e servo seriam acionados.

### `arduino/boneco_de_neve_disparo.ino`

Código enviado para o Arduino, responsável por controlar motor e servo.

### `models/best.pt`

Modelo final treinado.

---

## 16. Instalação

Execute:

```bash
instalar.bat
```

Esse arquivo cria uma `venv` local e instala as dependências do projeto.

Também é possível instalar manualmente:

```bash
pip install -r requirements.txt
```

---

## 17. Como testar o modelo com as imagens de exemplo

O projeto inclui a pasta `exemplos/` com 80 imagens para teste rápido do modelo final. Para executar o teste:

```bash
python src/testar_modelo.py
```

---

## 18. Execução sem Arduino físico

Para testar a IA sem o Arduino real:

```bash
iniciar_fake.bat
```

Ou manualmente:

```bash
python src/detectar_camera_arduino_fake.py
```

Essa versão mostra no terminal quando o motor e o servo seriam acionados.

---

## 19. Execução com Arduino real

Antes de executar, envie o código `.ino` da pasta `arduino/` para a placa Arduino.

Depois, feche a IDE Arduino e rode:

```bash
iniciar_arduino.bat
```

Ou manualmente:

```bash
python src/detectar_camera_arduino.py
```

No código Python, ajuste a porta correta do Arduino:

```python
PORTA_ARDUINO = "COM6"
```

A porta pode variar dependendo do computador.

---

## 20. Teste do modelo

O repositório contém uma pasta `exemplos/` com **80 imagens**, sendo **10 imagens de cada mob**. Essa pasta foi adicionada para permitir que o modelo seja testado por qualquer pessoa que clone o repositório, sem a necessidade de baixar o dataset completo de treino.

Para testar o modelo usando essas imagens de exemplo:

```bash
python src/testar_modelo.py
```

O script percorre as imagens da pasta `exemplos/`, compara a classe real com a classe prevista pelo modelo e exibe a acurácia obtida na amostra.

A performance final no conjunto completo de validação usado durante o desenvolvimento foi:

```text
Acurácia na validação: 848/864 = 98,15%
Total de erros: 16
```

---

## 21. Arquivos não incluídos no repositório

Para manter o repositório leve, as pastas grandes de treino e arquivos temporários não devem ser enviados ao GitHub. A recomendação é ignorar:

```text
.venv/
dataset/
dataset_mobs/
capturas_camera/
real/
runs/
*.cache
__pycache__/
```

O modelo final `models/best.pt` deve ser mantido no repositório, pois ele é necessário para executar a aplicação sem retreinar o modelo.

---

## 22. Melhorias futuras

- Migrar de classificação para detecção de objetos;
- desenhar bounding boxes ao redor dos mobs;
- adicionar uma classe `sem_mob`;
- detectar múltiplos mobs na mesma imagem;
- melhorar o circuito com MOSFET mais robusto;
- usar uma fonte dedicada para motor e servo;
- criar interface gráfica;
- registrar histórico das detecções.

---

## 23. Conclusão

O projeto conseguiu integrar IA, visão computacional e Arduino em uma solução funcional. O modelo reconhece mobs do Minecraft com alta acurácia na validação e utiliza regras de segurança para evitar disparos falsos.

A versão final permite identificar mobs hostis em tempo real e enviar um comando ao Arduino para acionar um mecanismo físico de disparo, demonstrando a aplicação prática de aprendizado de máquina em um sistema embarcado simples.
