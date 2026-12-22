import argparse

from .limpar import limpar, salvar
from .load import carregar_dados, cobertura_por_temporada


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="brasileirao-predictions", description="Previsão de resultados do Brasileirão."
    )
    parser.add_argument(
        "comando",
        nargs="?",
        default="cobertura",
        choices=["cobertura", "processar"],
        help="cobertura: %% de jogos com estatísticas por temporada (padrão); processar: gera data/processed/partidas.parquet",
    )
    args = parser.parse_args()

    partidas = limpar(carregar_dados())
    if args.comando == "cobertura":
        print(cobertura_por_temporada(partidas))
    else:
        print(f"Salvo em {salvar(partidas)}")
