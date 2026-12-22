from pathlib import Path

import numpy as np
import pandas as pd

from .load import DATA_PROCESSED

CONTAGENS = [
    "chutes",
    "chutes_no_alvo",
    "passes",
    "faltas",
    "cartao_amarelo",
    "cartao_vermelho",
    "impedimentos",
    "escanteios",
]


def limpar(df: pd.DataFrame) -> pd.DataFrame:
    """Tipa as colunas, marca estatísticas ausentes como NaN e cria `resultado` (M/E/V) a partir do placar.

    Recebe a saída de `carregar_dados`. Zero significa dado ausente quando:
    - todas as contagens do clube são 0 (só aquele lado vira NaN);
    - `chutes_no_alvo` é 0 nos dois lados até 2016, quando a fonte quase nunca o coletava;
    - `passes` ou `faltas` é 0 em algum dos lados (os dois viram NaN: o outro valor também vem quebrado).
    """
    df = df.rename(
        columns={"rodata": "rodada", "mandante_Placar": "gols_mandante", "visitante_Placar": "gols_visitante"}
    )
    df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y")
    for lado in ("mandante", "visitante"):
        for col in (f"posse_de_bola_{lado}", f"precisao_passes_{lado}"):
            df[col] = df[col].str.rstrip("%").astype(float)
        colunas = [f"{c}_{lado}" for c in CONTAGENS]
        df[colunas] = df[colunas].mask((df[colunas] == 0).all(axis=1), axis=0)
    no_alvo = ["chutes_no_alvo_mandante", "chutes_no_alvo_visitante"]
    df[no_alvo] = df[no_alvo].mask((df[no_alvo] == 0).all(axis=1) & (df["temporada"] <= 2016), axis=0)
    for contagem in ("passes", "faltas"):
        colunas = [f"{contagem}_mandante", f"{contagem}_visitante"]
        df[colunas] = df[colunas].mask((df[colunas] == 0).any(axis=1), axis=0)
    df["resultado"] = np.sign(df["gols_mandante"] - df["gols_visitante"]).map({1: "M", 0: "E", -1: "V"})
    return df.drop(
        columns=["vencedor", "partida_id_mandante", "partida_id_visitante", "clube_mandante", "clube_visitante"]
    )


def salvar(df: pd.DataFrame, caminho: Path = DATA_PROCESSED / "partidas.parquet") -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(caminho, index=False)
    return caminho
