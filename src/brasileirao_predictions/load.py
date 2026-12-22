from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
DATA_RAW = RAIZ / "data" / "raw"
DATA_PROCESSED = RAIZ / "data" / "processed"

PARTIDAS_PATH = DATA_RAW / "campeonato-brasileiro-full.csv"
ESTATISTICAS_PATH = DATA_RAW / "campeonato-brasileiro-estatisticas-full.csv"


def cobertura_por_temporada(df: pd.DataFrame) -> pd.DataFrame:
    """% de jogos por temporada com cada estatística preenchida nos dois lados. Recebe a saída de `limpar`."""
    colunas = {"chutes": "chutes", "no_alvo": "chutes_no_alvo", "posse": "posse_de_bola"}
    preenchido = pd.DataFrame(
        {nome: df[[f"{col}_mandante", f"{col}_visitante"]].notna().all(axis=1) for nome, col in colunas.items()}
    )
    por_temporada = preenchido.groupby(df["temporada"])
    tabela = (por_temporada.mean() * 100).round(1)
    tabela.insert(0, "jogos", por_temporada.size())
    return tabela


def validar_merge(merged: pd.DataFrame, partidas: pd.DataFrame, estatisticas: pd.DataFrame) -> None:
    """Levanta ValueError se o merge perdeu ou duplicou partidas, ou se alguma estatística não casou com a partida.

    Partida sem estatística dos dois lados é válida: a fonte não a coletou.
    """
    ids = partidas["ID"]
    com_estatistica = merged[["partida_id_mandante", "partida_id_visitante"]].notna()
    problemas = {
        "linhas diferentes do original": len(merged) != len(ids),
        "IDs duplicados no merge": not merged["ID"].is_unique,
        "IDs diferentes do original": set(merged["ID"]) != set(ids),
        "(partida_id, clube) duplicado em estatisticas": estatisticas.duplicated(subset=["partida_id", "clube"]).any(),
        "partida com estatística de só um dos lados": com_estatistica.nunique(axis=1).gt(1).any(),
        "estatística sem partida correspondente": com_estatistica.to_numpy().sum() != len(estatisticas),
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
