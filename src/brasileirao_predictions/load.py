from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
DATA_RAW = RAIZ / "data" / "raw"
DATA_PROCESSED = RAIZ / "data" / "processed"

PARTIDAS_PATH = DATA_RAW / "campeonato-brasileiro-full.csv"
ESTATISTICAS_PATH = DATA_RAW / "campeonato-brasileiro-estatisticas-full.csv"


def cobertura_por_temporada(df: pd.DataFrame) -> pd.DataFrame:
    """% de jogos com chutes e posse válidos por temporada.

    Recebe o DataFrame de `carregar_dados` (uma linha por partida, com `temporada`). Jogo válido: mandante e visitante com chutes > 0 (0 = dado ausente) e posse preenchida.
    """
    tabela = (
        pd.DataFrame(
            {
                "chutes": (df[["chutes_mandante", "chutes_visitante"]] > 0).all(axis=1),
                "posse": df[["posse_de_bola_mandante", "posse_de_bola_visitante"]].notna().all(axis=1),
            }
        )
        .groupby(df["temporada"])
        .agg(jogos=("chutes", "size"), chutes=("chutes", "mean"), posse=("posse", "mean"))
    )
    tabela[["chutes", "posse"]] = (tabela[["chutes", "posse"]] * 100).round(1)
    return tabela


def validar_merge(merged: pd.DataFrame, partidas: pd.DataFrame, estatisticas: pd.DataFrame) -> None:
    """Levanta ValueError se o merge perdeu, duplicou ou deixou partidas sem estatística."""
    ids = partidas["ID"]
    problemas = {
        "linhas diferentes do original": len(merged) != len(ids),
        "IDs duplicados no merge": not merged["ID"].is_unique,
        "IDs diferentes do original": set(merged["ID"]) != set(ids),
        "(partida_id, clube) duplicado em estatisticas": estatisticas.duplicated(subset=["partida_id", "clube"]).any(),
        "partida sem estatística de mandante ou visitante": merged[["partida_id_mandante", "partida_id_visitante"]]
        .isna()
        .to_numpy()
        .any(),
    }
    falhas = [k for k, v in problemas.items() if v]
    if falhas:
        raise ValueError("Merge inconsistente: " + "; ".join(falhas))


def adicionar_temporada(df: pd.DataFrame) -> pd.DataFrame:
    """Adiciona `temporada`: o ano do jogo, exceto jan–fev/2021, que fecharam a temporada 2020 (adiada pela COVID)."""
    datas = pd.to_datetime(df["data"], format="%d/%m/%Y")
    return df.assign(temporada=datas.dt.year - datas.between("2021-01-01", "2021-02-28"))


def carregar_dados() -> pd.DataFrame:
    partidas = pd.read_csv(
        PARTIDAS_PATH,
        usecols=[
            "ID",
            "rodata",
            "data",
            "mandante",
            "visitante",
            "vencedor",
            "mandante_Placar",
            "visitante_Placar",
        ],
    )

    estatisticas = pd.read_csv(
        ESTATISTICAS_PATH,
        usecols=[
            "partida_id",
            "clube",
            "chutes",
            "chutes_no_alvo",
            "posse_de_bola",
            "passes",
            "precisao_passes",
            "faltas",
            "cartao_amarelo",
            "cartao_vermelho",
            "impedimentos",
            "escanteios",
        ],
    )

    merged = pd.merge(
        partidas,
        estatisticas,
        left_on=["ID", "mandante"],
        right_on=["partida_id", "clube"],
        how="left",
    )
    merged = pd.merge(
        merged,
        estatisticas,
        left_on=["ID", "visitante"],
        right_on=["partida_id", "clube"],
        how="left",
        suffixes=("_mandante", "_visitante"),
    )

    validar_merge(merged, partidas, estatisticas)

    return adicionar_temporada(merged)
