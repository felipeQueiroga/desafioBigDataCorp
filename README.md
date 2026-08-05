# Desafio Técnico — Processamento em Lote

- Repositório: https://github.com/felipeQueiroga/desafioBigDataCorp
- Conversa auxiliar (ChatGPT): https://chatgpt.com/share/6a7299b1-0e04-83ea-998f-81740302d072

Solução em Python para leitura de um arquivo JSONL de clubes de futebol e geração de dois arquivos CSV:

- `clubs.csv`: uma linha por clube.
- `players.csv`: uma linha por jogador, mantendo o vínculo com o clube por meio de `club_id`.

A implementação foi pensada para processar arquivos grandes sem carregar todo o conteúdo em memória.

## Requisitos

- Python 3.9 ou superior
- Nenhuma biblioteca externa é necessária

O projeto utiliza apenas módulos da biblioteca padrão do Python.

## Estrutura sugerida

```text
.
├── main.py
├── sample_clubes.jsonl
├── clubs.csv
├── players.csv
└── README.md
```

Os arquivos de saída podem ser gravados em outra pasta por meio da opção `--output-dir`.

## Como executar

Na pasta do projeto, execute:

```bash
python main.py sample_clubes.jsonl
```

Por padrão, `clubs.csv` e `players.csv` serão criados no diretório atual.

Para definir outra pasta de saída:

```bash
python main.py sample_clubes.jsonl --output-dir output
```

Caso a pasta informada não exista, ela será criada automaticamente.

Também é possível informar um caminho absoluto para o arquivo de entrada:

```bash
python main.py /caminho/para/arquivo.jsonl --output-dir /caminho/para/saida
```

## Saídas

### `clubs.csv`

As colunas são geradas exatamente nesta ordem:

```text
Id do Clube
Nome
Campeonato
Data de Fundação
Cidade
Estado
País
Estádio
Presidente
Apelido
Cores
```

### `players.csv`

As colunas são geradas exatamente nesta ordem:

```text
Id do Clube
Id do Jogador
Nome
Idade
Gols
Data de Estreia
Posição
Número da Camisa
```

## Regras implementadas

### Filtro de campeonato

Somente clubes da Série A ou Série B são enviados para os arquivos de saída.

A comparação normaliza diferenças de maiúsculas/minúsculas, espaços excedentes e acentuação. Por exemplo, valores como `SERIE A`, `Serie A` e `Série A` são reconhecidos como Série A.

Clubes que não passam pelo filtro não são gravados em `clubs.csv`, e seus jogadores também não são gravados em `players.csv`.

### Relação clube-jogadores

Cada clube aceito gera uma linha em `clubs.csv`.

Quando o campo `players` contém uma lista, cada jogador representado por um objeto JSON gera uma linha em `players.csv`, carregando o `club_id` do clube de origem.

Clubes sem jogadores continuam sendo gravados em `clubs.csv`.

### Campos ausentes ou nulos

Campos ausentes ou com valor `null` são gravados como campos vazios no CSV.

Valores válidos como `0` são preservados.

### Datas

As datas são validadas no formato:

```text
yyyy-MM-dd
```

Datas válidas são mantidas nesse formato.

Valores ausentes, de tipo inesperado ou datas inválidas resultam em campo vazio, sem eliminar o restante do registro.

### Cores

O campo `colors`, quando representado por uma lista, é convertido para uma única string usando `|` como separador.

Exemplo:

```json
["preto", "branco"]
```

é gravado como:

```text
preto|branco
```

Lista vazia, campo ausente ou valor inválido resultam em campo vazio.

### Formato dos CSVs

Os arquivos são gerados:

- em UTF-8;
- com cabeçalho;
- separados por vírgula;
- utilizando o módulo `csv` da biblioteca padrão do Python.

O próprio módulo `csv` realiza o escape adequado de campos contendo vírgulas, aspas ou quebras de linha.

## Processamento de arquivos grandes

O programa utiliza processamento em streaming.

O arquivo JSONL é percorrido linha por linha:

1. uma linha é lida;
2. o JSON é interpretado;
3. o campeonato é validado;
4. o clube é transformado e escrito em `clubs.csv`;
5. seus jogadores são percorridos e escritos em `players.csv`;
6. a próxima linha é processada.

Os registros não são acumulados em uma lista ou `DataFrame`.

Dessa forma, o consumo de memória permanece aproximadamente constante em relação à quantidade total de registros, dependendo principalmente do tamanho do registro que está sendo processado naquele momento.

## Tratamento de registros problemáticos

Uma linha com JSON malformado não interrompe a execução. Ela é ignorada, uma mensagem de aviso é enviada para `stderr` e o processamento segue para as próximas linhas.

Valores JSON que não representem objetos também são ignorados.

Dentro de `players`, elementos que não sejam objetos JSON são ignorados individualmente sem descartar o clube ou os demais jogadores.

Mensagens operacionais e avisos são enviados para `stderr` por meio do módulo `logging`.

## Exemplo

Entrada:

```json
{"club_id":"SCCP","name":"Sport Club Corinthians Paulista","championship":"SERIE A","founding_date":"1910-09-01","colors":["preto","branco"],"players":[{"player_id":"SCCP-10","name":"Rodrigo Garro","age":26,"goals":8,"debut_date":"2024-01-18","position":"Meia","shirt_number":10}]}
```

Trecho de `clubs.csv`:

```csv
Id do Clube,Nome,Campeonato,Data de Fundação,Cidade,Estado,País,Estádio,Presidente,Apelido,Cores
SCCP,Sport Club Corinthians Paulista,SERIE A,1910-09-01,,,,,,,preto|branco
```

Trecho de `players.csv`:

```csv
Id do Clube,Id do Jogador,Nome,Idade,Gols,Data de Estreia,Posição,Número da Camisa
SCCP,SCCP-10,Rodrigo Garro,26,8,2024-01-18,Meia,10
```

## Complexidade

Considerando:

- `C`: número de clubes;
- `P`: número total de jogadores;

o processamento é aproximadamente:

```text
Tempo:   O(C + P)
Memória: O(tamanho do maior registro processado)
```

A estratégia evita uma segunda leitura do arquivo e mantém `clubs.csv` e `players.csv` abertos durante um único passe pela entrada.
