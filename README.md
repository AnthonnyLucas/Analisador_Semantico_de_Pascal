# Analisador Semântico de Pascal

---

## Objetivo do Projeto

Este projeto foi desenvolvido para a disciplina de **Compiladores** e tem como objetivo implementar e demonstrar as três primeiras fases de um compilador real aplicadas à linguagem Pascal:

1. **Análise Léxica** — leitura do código-fonte e geração de tokens
2. **Análise Sintática** — verificação da gramática e construção da Árvore Sintática Abstrata (AST)
3. **Análise Semântica** — verificação de tipos, declarações e regras de significado

O projeto vai além do mínimo exigido: além do compilador em linha de comando, conta com um **frontend visual interativo** que exibe cada fase de forma animada e didática diretamente no navegador.

---

## Para que Serve

Este projeto serve para:

- **Fins acadêmicos** — demonstrar na prática como um compilador processa um programa Pascal, fase a fase, com saída detalhada de cada etapa
- **Aprendizado** — visualizar a construção da AST em tempo real, entender como a tabela de símbolos é montada e como erros semânticos são detectados
- **Teste e depuração** — identificar erros em programas Pascal com mensagens claras apontando a linha e o tipo do problema
- **Base para extensão** — a arquitetura modular permite adicionar novas fases (geração de código intermediário, otimização) sem reescrever o que já existe

---

## Instalação e Configuração

### Passo 1 — Instalar o Python

1. Acesse **https://www.python.org/downloads/** e clique em **Download Python 3.x.x**
2. Execute o instalador baixado
3. ⚠️ **IMPORTANTE:** na primeira tela do instalador, marque obrigatoriamente a opção **"Add Python to PATH"** antes de clicar em Install Now
4. Clique em **Install Now** e aguarde a conclusão
5. Ao finalizar, clique em **Close**

Verifique se a instalação funcionou abrindo o PowerShell e executando:

```bash
python --version
```

Saída esperada: `Python 3.x.x`

> Se aparecer `'python' não é reconhecido`, reinicie o computador e tente novamente.

---

### Passo 2 — Instalar o Visual Studio Code

1. Acesse **https://code.visualstudio.com/** e clique em **Download for Windows**
2. Execute o instalador e marque as opções:
   - Adicionar ao PATH
   - Adicionar ação "Abrir com Code" ao menu de contexto
3. Conclua a instalação e abra o VSCode
4. Instale a extensão **Python** da Microsoft: pressione `Ctrl + Shift + X`, busque por `Python` e clique em **Install**

---

### Passo 3 — Configurar o Projeto

1. Coloque a pasta `pascal_semantico` em um local de fácil acesso (ex: `C:\pascal_semantico`)
2. Abra o VSCode e vá em **File > Open Folder**, selecione a pasta `pascal_semantico`
3. Abra o terminal integrado com `` Ctrl + ` `` (acento grave)
4. Confirme que o terminal está dentro da pasta correta — o prompt deve mostrar algo como:

```
C:\pascal_semantico>
```

---

### Passo 4 — Executar o Projeto

Não há dependências externas de Python para instalar. Basta rodar:

```bash
python main.py --serve
```

O servidor sobe automaticamente em `http://localhost:8765` e o navegador abre sozinho com o frontend carregado e pronto para uso.

---

## Estrutura do Projeto

```
pascal_semantico/
├── main.py             → ponto de entrada do compilador
├── lexer.py            → fase 1: análise léxica (tokens)
├── parser.py           → fase 2: análise sintática (AST)
├── semantic.py         → fase 3: análise semântica
├── ast_serializer.py   → converte AST para JSON
├── ast_printer.py      → exibe AST visual no terminal (--debug)
├── server.py           → servidor HTTP local para o frontend
├── README.md           → este arquivo
├── exemplos/
│   ├── correto.pas     → programa Pascal sem erros
│   ├── erros.pas       → programa com 6 erros semânticos
│   └── loops.pas       → programa com FOR e WHILE
└── frontend/
    ├── index.html      → interface visual
    ├── style.css       → estilos
    └── app.js          → lógica do frontend
```

---

## Pré-requisitos

- Python 3.8 ou superior
- Windows 10/11
- Visual Studio Code (recomendado)
- Navegador moderno (Chrome, Edge, Firefox)

---

## Como Executar

### Modo recomendado — Servidor + Frontend

Um único comando sobe o servidor e abre o navegador automaticamente:

```bash
python main.py --serve
```

O frontend carrega em `http://localhost:8765`, lista os arquivos `.pas` disponíveis e permite analisar com um clique — sem copiar nada no terminal.

---

### Modo terminal

Abra o terminal dentro da pasta `pascal_semantico` e execute:

```bash
# Análise normal
python main.py exemplos\correto.pas

# Análise com AST visual no terminal
python main.py exemplos\correto.pas --debug

# Saída completa em JSON (contrato do frontend)
python main.py exemplos\correto.pas --json

# Arquivo personalizado
python main.py meu_programa.pas
```

---

## Flags Disponíveis

| Flag | Descrição |
|---|---|
| `--serve` | Sobe o servidor local e abre o frontend no navegador |
| `--debug` | Exibe a AST em forma de árvore visual no terminal |
| `--json` | Emite o resultado completo das três fases em JSON |

---

## Frontend

O frontend exibe as três fases em abas separadas:

| Aba | O que mostra |
|---|---|
| **01 Léxica** | Tabela de tokens com filtro por categoria |
| **02 Sintática** | AST animada com D3.js — nós construídos profundidade por profundidade, zoom e pan, tooltip com detalhes |
| **03 Semântica** | Tabela de símbolos + lista de erros/avisos clicáveis que destacam a linha no código-fonte |

---

## Verificações Semânticas

| # | Verificação | Exemplo |
|---|---|---|
| 1 | Variável não declarada | `z := 5;` sem declarar `z` |
| 2 | Variável declarada duplicada | `var y: integer; y: real;` |
| 3 | Tipo incompatível em atribuição | `nome := 42;` (string ≠ integer) |
| 4 | Divisão por zero literal | `x := 10 / 0;` |
| 5 | Condição de IF/WHILE não booleana | `if x + 1 then` |
| 6 | Operação aritmética com string | `nome := nome * 2;` |
| 7 | Variável não inicializada (aviso) | `writeln(x)` antes de atribuir valor |

---

## Tipos Suportados

| Tipo | Descrição | Exemplo |
|---|---|---|
| `integer` | Números inteiros | `10`, `-5`, `0` |
| `real` | Números decimais | `3.14`, `-0.5` |
| `string` | Texto entre aspas simples | `'Olá Mundo'` |
| `boolean` | Verdadeiro ou falso | `true`, `false` |

---

## Exemplo de Programa Pascal Válido

```pascal
program CalculaMedia;

var
  nota1, nota2 : integer;
  media        : real;
  aprovado     : boolean;

begin
  nota1    := 8;
  nota2    := 7;
  media    := (nota1 + nota2) / 2;
  aprovado := media >= 6.0;

  if aprovado then
    writeln('Aprovado!')
  else
    writeln('Reprovado.')
end.
```

---

## Fases do Compilador

### Fase 1 — Léxica (`lexer.py`)
Transforma o código-fonte em uma lista de **tokens** (palavras-chave, identificadores, operadores, literais).

### Fase 2 — Sintática (`parser.py`)
Consome os tokens e constrói a **AST** (Árvore Sintática Abstrata), verificando se a estrutura do programa é válida gramaticalmente.

### Fase 3 — Semântica (`semantic.py`)
Percorre a AST verificando regras de significado: tipos, declarações, compatibilidade. Mantém uma **Tabela de Símbolos** com todas as variáveis declaradas.

---

## Interpretando a Saída (modo terminal)

- `✔` — fase concluída com sucesso
- `✘` — erro encontrado (com número de linha e descrição)
- `⚠` — aviso (não impede a análise, mas indica possível problema)

Código de saída `0` = sucesso | `1` = erro encontrado
