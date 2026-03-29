# Carteira Quiz

Aplicação de linha de comando (CLI) para estudar questões de trânsito no estilo do **Banco Nacional de Questões** (CNH). O programa sorteia perguntas com pesos que favorecem o que você ainda não viu ou errou, grava o progresso em JSON e oferece menu, estatísticas e interface colorida com [Rich](https://github.com/Textualize/rich) e [questionary](https://github.com/tmbo/questionary).

## O que há neste repositório

| Arquivo / pasta | Descrição |
|-----------------|-----------|
| `main.py` | Entrada do app: menu, modo treino, persistência de `progresso.json`. |
| `questoes.json` | Banco de questões (enunciado, alternativas, comentário, dificuldade, código de placa opcional). |
| `progresso.json` | Seu histórico por `id` de questão (tentativas, acertos, erros, última resposta certa/errada). Gerado automaticamente. |
| `pdf_to_questoes.py` | Script opcional que lê o PDF do banco de questões e gera/atualiza `questoes.json`. |
| `requirements.txt` | Dependências Python do projeto. |
| `Banco Nacional de Questões.pdf` | Fonte oficial (se estiver na pasta) usada pelo script de extração. |

### Formato de uma questão (`questoes.json`)

Cada item é um objeto com campos como:

- `id` — identificador único (inteiro).
- `dificuldade` — texto, por exemplo `"Fácil"`, `"Intermediário"`, `"Difícil"`.
- `pergunta` — enunciado.
- `codigo_placa` — string ou `null`, quando a questão referencia placa.
- `correta` — texto da alternativa correta.
- `incorretas` — lista de strings com as demais alternativas.
- `comentario` — explicação após responder.

### Formato do progresso (`progresso.json`)

Objeto cujas chaves são os `id` das questões (como string). Cada valor inclui, entre outros, `tentativas`, `acertos`, `erros` e `ultima_correta` (booleano), usados para o sorteio ponderado e para o **Status** no menu.

---

## Requisitos

- **Python 3.10+** recomendado (compatível com as bibliotecas listadas em `requirements.txt`).
- Terminal que suporte cores e teclas de seta (macOS Terminal, iTerm, Windows Terminal, etc.).

---

## Tutorial: como iniciar

### 1. Entrar na pasta do projeto

```bash
cd "/caminho/para/Carteira Quiz"
```

(Ajuste o caminho conforme o local da pasta no seu computador.)

### 2. Criar um ambiente virtual (recomendado)

```bash
python3 -m venv .venv
source .venv/bin/activate    # macOS / Linux
# ou, no Windows (cmd):  .venv\Scripts\activate.bat
# ou, no Windows (PowerShell):  .venv\Scripts\Activate.ps1
```

### 3. Instalar dependências

```bash
pip install -r requirements.txt
```

Isso instala `questionary`, `rich` e `pypdf` (este último usado pelo `pdf_to_questoes.py`).

### 4. Conferir o banco de questões

O arquivo `questoes.json` precisa existir na mesma pasta que `main.py`. Se você clonou o repositório com o JSON incluído, pode pular para o passo 5.

Para **regenerar** `questoes.json` a partir do PDF (nome parecido com “Banco Nacional de Questões” na pasta do projeto):

```bash
python3 pdf_to_questoes.py
```

### 5. Executar o quiz

```bash
python3 main.py
```

Na primeira execução, se não houver `progresso.json`, ele será criado ao responder a primeira questão.

---

## Uso do menu principal

Após o banner **Carteira Quiz**, você escolhe com **↑ / ↓** e **Enter**:

| Opção | O que faz |
|-------|-----------|
| **Continuar treino** | Treina usando o progresso salvo. |
| **Novo treino** | Zera o progresso (com confirmação) e inicia do zero. |
| **Deletar progresso** | Apaga só o arquivo de progresso; não remove `questoes.json`. |
| **Status** | Mostra totais e taxa de acerto; uma tecla volta ao menu. |
| **Sair** | Encerra o programa. |

---

## Durante o treino

- O cabeçalho verde **Modo treino** mostra as teclas: **↑/↓**, **Enter** para confirmar, **Esc** para voltar ao menu principal.
- **Ctrl+C** também encerra o treino; o progresso já salvo na última resposta permanece.
- Depois de cada resposta, aparece um painel **Resultado** com acerto/erro, comentário e um aviso para **pressionar uma tecla** antes da próxima questão.
- Enunciados longos são quebrados em linhas (largura máxima configurável em `LARGURA_MAX_PERGUNTA` em `main.py`).

---

## Dicas

- Faça backup de `progresso.json` se quiser preservar estatísticas antes de usar **Novo treino** ou **Deletar progresso**.
- Se o `pip` da sua máquina apontar para um índice privado (por exemplo CodeArtifact) sem credenciais, use o `pip` do `.venv` ou configure o acesso ao PyPI público para instalar `rich` e `questionary`.

---

## Licença e conteúdo

As questões derivam do material oficial do Banco Nacional de Questões / CNH; respeite os termos de uso do órgão responsável ao redistribuir ou adaptar o conteúdo.
