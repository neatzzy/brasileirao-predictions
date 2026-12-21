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

    Recebe a saída de `carregar_dados`. Um clube com todas as contagens zeradas não tem estatística naquela partida.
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
    df["resultado"] = np.sign(df["gols_mandante"] - df["gols_visitante"]).map({1: "M", 0: "E", -1: "V"})
    return df.drop(
        columns=["vencedor", "partida_id_mandante", "partida_id_visitante", "clube_mandante", "clube_visitante"]
    )


def salvar(df: pd.DataFrame, caminho: Path = DATA_PROCESSED / "partidas.parquet") -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(caminho, index=False)
    return caminho
