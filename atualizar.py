
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ARQUIVO = Path("resultados.json")
API = "https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena"

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 MegaAnalyzer/1.0",
    "Accept": "application/json, text/plain, */*"
})

def buscar_concurso(numero=None):
    url = API if numero is None else f"{API}/{numero}"
    resposta = session.get(url, timeout=30)
    resposta.raise_for_status()
    return resposta.json()

def normalizar(dado):
    dezenas = sorted(int(n) for n in dado["listaDezenas"])

    if len(dezenas) != 6 or len(set(dezenas)) != 6:
        raise ValueError("Resultado inválido recebido da API.")

    if any(n < 1 or n > 60 for n in dezenas):
        raise ValueError("Dezena fora do intervalo permitido.")

    return {
        "numero": int(dado["numero"]),
        "data": dado.get("dataApuracao", ""),
        "dezenas": dezenas
    }

def main():
    if ARQUIVO.exists():
        with ARQUIVO.open(encoding="utf-8") as f:
            base = json.load(f)
    else:
        base = {"versao": 1, "concursos": []}

    concursos = {
        int(c["numero"]): c
        for c in base.get("concursos", [])
    }

    ultimo = buscar_concurso()
    numero_atual = int(ultimo["numero"])

    if not concursos:
        inicio = 1
    else:
        inicio = max(concursos) + 1

    if inicio <= numero_atual:
        print(f"Buscando concursos {inicio} até {numero_atual}...")

        for numero in range(inicio, numero_atual + 1):
            tentativas = 0

            while True:
                try:
                    dado = buscar_concurso(numero)
                    concurso = normalizar(dado)
                    concursos[concurso["numero"]] = concurso
                    print(f"Concurso {numero} importado.")
                   time.sleep(0.15) break
                except Exception as erro:
                    tentativas += 1
                    if tentativas >= 3:
                        raise RuntimeError(
                            f"Falha ao importar concurso {numero}: {erro}"
                        )
                    time.sleep(2 * tentativas)

                time.sleep(0.15)

    # Atualiza também o último concurso, caso tenha sido corrigido.
    concursos[numero_atual] = normalizar(ultimo)

    base["versao"] = 1
    base["fonte"] = "Caixa Econômica Federal"
    base["atualizado_em"] = datetime.now(
        timezone.utc
    ).isoformat()
    base["concursos"] = [
        concursos[n] for n in sorted(concursos)
    ]

    with ARQUIVO.open("w", encoding="utf-8") as f:
        json.dump(base, f, ensure_ascii=False, indent=2)

    print(f"Base atualizada: {len(concursos)} concursos.")

if __name__ == "__main__":
    main()

