from .load import carregar_dados, cobertura_por_temporada


def main() -> None:
    partidas = carregar_dados()
    print(cobertura_por_temporada(partidas))
