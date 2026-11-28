
# MEGA ANALYZER - ATUALIZADOR V3
import json
import requests
from datetime import datetime, timezone
from pathlib import Path

ARQUIVO = Path("resultados.json")
API_HISTORICO = "https://resultadomega.com.br/api/concursos.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; MegaAnalyzer/3.0)",
    "Accept": "application/json",
}


def buscar_historico():
    print("Consultando API de resultados...")

    resposta = requests.get(
        API_HISTORICO,
        headers=HEADERS,
        timeout=60
    )
    resposta.raise_for_status()

    dados = resposta.json()

    if not isinstance(dados, list) or len(dados) < 100:
        raise ValueError("Histórico recebido inválido ou incompleto.")

    concursos = {}

    for item in dados:
        if not isinstance(item, list) or len(item) < 3:
            continue

        numero = int(item[0])
        data = str(item[1])
        dezenas = sorted(int(n) for n in item[2])

        if numero < 1:
            continue

        if len(dezenas) != 6 or len(set(dezenas)) != 6:
            continue

        if any(n < 1 or n > 60 for n in dezenas):
            continue

        concursos[numero] = {
            "numero": numero,
            "data": data,
            "dezenas": dezenas
        }

    if len(concursos) < 100:
        raise ValueError("Não foi possível validar o histórico.")

    return [concursos[n] for n in sorted(concursos)]


def salvar_historico(concursos):
    base = {
        "versao": 3,
        "fonte": "Resultado Mega - dados públicos da Mega-Sena",
        "atualizado_em": datetime.now(timezone.utc).isoformat(),
        "total_concursos": len(concursos),
        "concursos": concursos
    }

    temporario = ARQUIVO.with_suffix(".tmp")

    with temporario.open("w", encoding="utf-8") as arquivo:
        json.dump(base, arquivo, ensure_ascii=False, indent=2)

    temporario.replace(ARQUIVO)

    print("================================")
    print("ATUALIZAÇÃO CONCLUÍDA!")
    print(f"Total de concursos: {len(concursos)}")
    print(f"Último concurso: {concursos[-1]['numero']}")
    print(f"Dezenas: {concursos[-1]['dezenas']}")
    print("================================")


def main():
    print("MEGA ANALYZER - ATUALIZADOR V3")

    try:
        concursos = buscar_historico()
        salvar_historico(concursos)

    except Exception as erro:
        print(f"ERRO NA ATUALIZAÇÃO: {erro}")
        raise


if __name__ == "__main__":
    main()
