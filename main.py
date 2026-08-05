import argparse
import csv
import json
import logging
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

# cabeçalhos dos csvs Auxiliares iden aos modelos solicitados
CABECALHO_CLUBES = [
    "Id do Clube",
    "Nome",
    "Campeonato",
    "Data de Fundação",
    "Cidade",
    "Estado",
    "País",
    "Estádio",
    "Presidente",
    "Apelido",
    "Cores",
]

CABECALHO_JOGADORES = [
    "Id do Clube",
    "Id do Jogador",
    "Nome",
    "Idade",
    "Gols",
    "Data de Estreia",
    "Posição",
    "Número da Camisa",
]

CAMPEONATOS_PERMITIDOS = ["SERIE A", "SERIE B"]

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s", stream=sys.stderr)
logger = logging.getLogger(__name__)


def ler_argumentos():
    #configura argumentos de linha de comando
    parser = argparse.ArgumentParser(description="Le um jsonl de clubes e gera clubs.csv e players.csv")
    parser.add_argument("arquivo_entrada", help="caminho do arquivo jsonl de entrada")
    parser.add_argument("--output-dir", default=".", help="pasta onde vao ser salvos os csvs (padrao: pasta atual)")
    return parser.parse_args()


def normalizar_campeonato(texto):
    """padroniza o texto do campeonato para comparação"""
    if type(texto) != str:
        return ""
    # tira os acentos - normaliza pra forma decomposta e joga fora os caracteres de acentuacao
    texto_sem_acento = unicodedata.normalize("NFKD", texto)
    texto_sem_acento = "".join(c for c in texto_sem_acento if not unicodedata.combining(c))
    texto_sem_acento = texto_sem_acento.upper().strip()
    # troca varios espacos por um só
    while "  " in texto_sem_acento:
        texto_sem_acento = texto_sem_acento.replace("  ", " ")
    return texto_sem_acento


def eh_campeonato_valido(campeonato):
    return normalizar_campeonato(campeonato) in CAMPEONATOS_PERMITIDOS


def formatar_data(data_str):
    """Confere se a data existe de verdade (tipo 31/02 nao existe) e devolve no formato yyyy-MM-dd."""
    if not isinstance(data_str, str) or data_str.strip() == "":
        return ""
    try:
        data = datetime.strptime(data_str, "%Y-%m-%d")
    except ValueError:
        # data errado ou data que nao existe so deixa vazio
        return ""
    return data.strftime("%Y-%m-%d")


def formatar_cores(lista_cores):
    """Junta a lista de cores com | no meio. Se nao for lista, devolve vazio pra nao quebrar nada."""
    if not lista_cores:
        return ""
    if not isinstance(lista_cores, list):
        return ""

    cores_ok = []
    for cor in lista_cores:
        if cor is None:
            continue
        cores_ok.append(str(cor))

    return "|".join(cores_ok)


def campo_ou_vazio(valor):
    # regra do desafio: null/ausente sempre vira "" no csv
    if valor is None:
        return ""
    return valor


def montar_linha_clube(clube):
    linha = {
        "Id do Clube": campo_ou_vazio(clube.get("club_id")),
        "Nome": campo_ou_vazio(clube.get("name")),
        "Campeonato": campo_ou_vazio(clube.get("championship")),
        "Data de Fundação": formatar_data(clube.get("founding_date")),
        "Cidade": campo_ou_vazio(clube.get("city")),
        "Estado": campo_ou_vazio(clube.get("state")),
        "País": campo_ou_vazio(clube.get("country")),
        "Estádio": campo_ou_vazio(clube.get("stadium")),
        "Presidente": campo_ou_vazio(clube.get("president")),
        "Apelido": campo_ou_vazio(clube.get("nickname")),
        "Cores": formatar_cores(clube.get("colors")),
    }
    return linha


def montar_linha_jogador(jogador, id_clube):
    linha = {
        "Id do Clube": campo_ou_vazio(id_clube),
        "Id do Jogador": campo_ou_vazio(jogador.get("player_id")),
        "Nome": campo_ou_vazio(jogador.get("name")),
        "Idade": campo_ou_vazio(jogador.get("age")),
        "Gols": campo_ou_vazio(jogador.get("goals")),
        "Data de Estreia": formatar_data(jogador.get("debut_date")),
        "Posição": campo_ou_vazio(jogador.get("position")),
        "Número da Camisa": campo_ou_vazio(jogador.get("shirt_number")),
    }
    return linha


def processar_arquivo(caminho_entrada, pasta_saida):
    """Le o jsonl linha por linha e ja vai escrevendo nos dois csvs, sem guardar tudo na memoria."""

    pasta_saida = Path(pasta_saida)
    pasta_saida.mkdir(parents=True, exist_ok=True)

    caminho_clubes = pasta_saida / "clubs.csv"
    caminho_jogadores = pasta_saida / "players.csv"

    total_clubes = 0
    total_jogadores = 0
    total_ignoradas = 0

    arquivo_entrada = open(caminho_entrada, "r", encoding="utf-8")
    arquivo_clubes = open(caminho_clubes, "w", encoding="utf-8", newline="")
    arquivo_jogadores = open(caminho_jogadores, "w", encoding="utf-8", newline="")

    try:
        writer_clubes = csv.DictWriter(arquivo_clubes, fieldnames=CABECALHO_CLUBES)
        writer_jogadores = csv.DictWriter(arquivo_jogadores, fieldnames=CABECALHO_JOGADORES)
        writer_clubes.writeheader()
        writer_jogadores.writeheader()

        numero_linha = 0
        for linha_bruta in arquivo_entrada:
            numero_linha = numero_linha + 1

            linha = linha_bruta.strip()
            if linha == "":
                continue

            try:
                registro = json.loads(linha)
            except json.JSONDecodeError:
                logger.warning("linha %s ignorada: json invalido", numero_linha)
                total_ignoradas += 1
                continue

            if not isinstance(registro, dict):
                logger.warning("linha %s ignorada: nao é um objeto json", numero_linha)
                total_ignoradas += 1
                continue

            campeonato = registro.get("championship")
            if not eh_campeonato_valido(campeonato):
                # clube de outro campeonato, nem ele nem os jogadores entram no resultado
                continue

            writer_clubes.writerow(montar_linha_clube(registro))
            total_clubes += 1

            id_clube = registro.get("club_id")
            lista_jogadores = registro.get("players")

            if isinstance(lista_jogadores, list):
                for jogador in lista_jogadores:
                    if not isinstance(jogador, dict):
                        logger.warning("linha %s: jogador invalido ignorado", numero_linha)
                        continue
                    writer_jogadores.writerow(montar_linha_jogador(jogador, id_clube))
                    total_jogadores += 1
            # se nao for lista (null, ausente, etc) o clube simplesmente fica sem jogadores

    finally:
        arquivo_entrada.close()
        arquivo_clubes.close()
        arquivo_jogadores.close()

    logger.info(
        "pronto! %s clube(s) e %s jogador(es) gravados, %s linha(s) ignorada(s)",
        total_clubes,
        total_jogadores,
        total_ignoradas,
    )


def main():
    args = ler_argumentos()

    try:
        processar_arquivo(args.arquivo_entrada, args.output_dir)
    except FileNotFoundError:
        logger.error("arquivo de entrada nao encontrado: %s", args.arquivo_entrada)
        sys.exit(1)
    except OSError as erro:
        logger.error("erro ao ler/escrever arquivo: %s", erro)
        sys.exit(1)


if __name__ == "__main__":
    main()
