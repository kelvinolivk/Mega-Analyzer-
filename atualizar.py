# MEGA_ANALYZER_ATUALIZADOR_V2
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ARQUIVO = Path("resultados.json")
API = "https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena"
VERSAO_SCRIPT = "MEGA_ANALYZER_ATUALIZADOR_V2"

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
})


def buscar_concurso(numero=None):
    url = API if numero is None else f"{API}/{numero}"
    resposta = session.get(url, timeout=40)
    resposta.raise_for_status()
    return resposta.json()


def normalizar(dado):
    dezenas = sorted(int(n) for n in dado["listaDezenas"])
    if len(dezenas) != 6 or len(set(dezenas)) != 6:
        raise ValueError("Resultado inválido: quantidade de dezenas incorreta.")
    if any(n < 1 or n > 60 for n in dezenas):
        raise ValueError("Resultado inválido: dezena fora de 1 a 60.")
    return {
        "numero": int(dado["numero"]),
        "data": dado.get("dataApuracao", ""),
        "dezenas": dezenas,
    }


def main():
    print(f"INICIANDO {VERSAO_SCRIPT}")

    if ARQUIVO.exists():
        with ARQUIVO.open("r", encoding="utf-8") as arquivo:
            base = json.load(arquivo)
    else:
        base = {"versao": 1, "concursos": []}

    concursos = {
        int(item["numero"]): item
        for item in base.get("concursos", [])
    }

    ultimo = normalizar(buscar_concurso())
    numero_atual = ultimo["numero"]
    inicio = max(concursos.keys(), default=0) + 1

    print(f"Último concurso oficial: {numero_atual}")
    print(f"Próximo concurso a importar: {inicio}")

    if inicio <= numero_atual:
        for numero in range(inicio, numero_atual + 1):
            for tentativa in range(1, 4):
                try:
                    concurso = normalizar(buscar_concurso(numero))
                    concursos[numero] = concurso
                    print(f"Concurso {numero} importado.")
                    break
                except Exception as erro:
                    print(f"Falha no concurso {numero}, tentativa {tentativa}: {erro}")
                    if tentativa == 3:
                        raise
                    time.sleep(tentativa * 2)
            time.sleep(0.15)

    concursos[numero_atual] = ultimo

    base["versao"] = 1
    base["fonte"] = "Caixa Econômica Federal"
    base["atualizado_em"] = datetime.now(timezone.utc).isoformat()
    base["concursos"] = [concursos[n] for n in sorted(concursos)]

    with ARQUIVO.open("w", encoding="utf-8") as arquivo:
        json.dump(base, arquivo, ensure_ascii=False, indent=2)

    print(f"SUCESSO: {len(concursos)} concursos armazenados.")
    print(f"FINALIZADO {VERSAO_SCRIPT}")


if __name__ == "__main__":
    main()
