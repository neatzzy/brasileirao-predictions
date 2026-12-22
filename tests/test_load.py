import pandas as pd
import pytest

from brasileirao_predictions.load import (
    ESTATISTICAS_PATH,
    PARTIDAS_PATH,
    adicionar_temporada,
    carregar_dados,
    validar_merge,
)


@pytest.fixture(scope="module")
def merged():
    return carregar_dados()


@pytest.fixture(scope="module")
def originais():
    return pd.read_csv(PARTIDAS_PATH), pd.read_csv(ESTATISTICAS_PATH)


def test_temporada_e_o_ano_exceto_o_fim_da_temporada_2020_em_2021():
    df = pd.DataFrame({"data": ["01/12/2020", "06/01/2021", "25/02/2021", "29/05/2021", "07/12/2025", "28/01/2026"]})
    assert adicionar_temporada(df)["temporada"].tolist() == [2020, 2020, 2020, 2021, 2025, 2026]


def test_merge_tem_uma_linha_por_partida(merged):
    assert len(merged) == 9545
    assert merged["ID"].is_unique


def test_temporadas_reais_tem_numero_certo_de_jogos(merged):
    jogos = merged["temporada"].value_counts()
    assert jogos[2020] == 380
    assert jogos[2021] == 380
    assert jogos[2016] == 379
    assert jogos[2026] == 380


def test_validar_merge_aceita_merge_correto(merged, originais):
    validar_merge(merged, *originais)


def test_validar_merge_detecta_partida_duplicada(merged, originais):
    with pytest.raises(ValueError, match="IDs duplicados no merge"):
        validar_merge(pd.concat([merged, merged.iloc[[0]]]), *originais)


def test_validar_merge_detecta_estatistica_duplicada(merged, originais):
    partidas, estatisticas = originais
    with pytest.raises(ValueError, match="duplicado em estatisticas"):
        validar_merge(merged, partidas, pd.concat([estatisticas, estatisticas.iloc[[0]]]))


def test_validar_merge_detecta_estatistica_de_um_lado_so(merged, originais):
    com_estatistica = merged["partida_id_mandante"].first_valid_index()
    um_lado = merged.assign(partida_id_mandante=merged["partida_id_mandante"].where(merged.index != com_estatistica))
    with pytest.raises(ValueError, match="só um dos lados"):
        validar_merge(um_lado, *originais)


def test_validar_merge_detecta_estatistica_sem_partida(merged, originais):
    partidas, estatisticas = originais
    orfa = estatisticas.iloc[[0]].assign(clube="Clube Inexistente")
    with pytest.raises(ValueError, match="sem partida correspondente"):
        validar_merge(merged, partidas, pd.concat([estatisticas, orfa]))
