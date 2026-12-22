import numpy as np
import pandas as pd
import pytest

from brasileirao_predictions.limpar import CONTAGENS, limpar, salvar
from brasileirao_predictions.load import carregar_dados, cobertura_por_temporada


@pytest.fixture(scope="module")
def bruto():
    return carregar_dados()


@pytest.fixture(scope="module")
def limpo(bruto):
    return limpar(bruto)


@pytest.fixture
def tres_jogos(bruto):
    return bruto[bruto["temporada"] == 2019].head(3).reset_index(drop=True)


def test_porcentagem_vira_numero_e_ausente_continua_nan(tres_jogos):
    tres_jogos.loc[0, "posse_de_bola_mandante"] = "54%"
    tres_jogos.loc[1, "posse_de_bola_mandante"] = np.nan
    posse = limpar(tres_jogos)["posse_de_bola_mandante"]
    assert posse[0] == 54.0
    assert np.isnan(posse[1])


def test_contagens_todas_zeradas_viram_nan_so_daquele_lado(tres_jogos):
    tres_jogos.loc[0, [f"{c}_mandante" for c in CONTAGENS]] = 0
    jogo = limpar(tres_jogos).iloc[0]
    assert jogo[[f"{c}_mandante" for c in CONTAGENS]].isna().all()
    assert jogo[[f"{c}_visitante" for c in CONTAGENS]].notna().all()


def test_jogo_real_sem_finalizacao_mantem_zero(tres_jogos):
    tres_jogos.loc[0, ["chutes_mandante", "chutes_no_alvo_mandante"]] = 0
    tres_jogos.loc[0, "passes_mandante"] = 300
    jogo = limpar(tres_jogos).iloc[0]
    assert jogo["chutes_mandante"] == 0
    assert jogo["passes_mandante"] == 300


def test_no_alvo_zerado_dos_dois_lados_e_ausente_ate_2016(tres_jogos):
    no_alvo = ["chutes_no_alvo_mandante", "chutes_no_alvo_visitante"]
    tres_jogos["temporada"] = [2016, 2016, 2017]
    tres_jogos[no_alvo] = [[0, 0], [5, 0], [0, 0]]
    limpo = limpar(tres_jogos)
    assert limpo.loc[0, no_alvo].isna().all()
    assert limpo.loc[1, no_alvo].tolist() == [5, 0]
    assert limpo.loc[2, no_alvo].tolist() == [0, 0]
    assert limpo["chutes_mandante"].notna().all()


@pytest.mark.parametrize("contagem", ["passes", "faltas"])
def test_contagem_zerada_em_um_lado_invalida_os_dois(tres_jogos, contagem):
    colunas = [f"{contagem}_mandante", f"{contagem}_visitante"]
    tres_jogos.loc[0, colunas] = [0, 98]
    limpo = limpar(tres_jogos)
    assert limpo.loc[0, colunas].isna().all()
    assert limpo.loc[1:, colunas].notna().all(axis=None)


def test_cobertura_por_temporada_real(limpo):
    cobertura = cobertura_por_temporada(limpo)
    assert cobertura.loc[2016].tolist() == [379, 100.0, 4.5, 100.0]
    assert cobertura.loc[2013].tolist() == [380, 0.0, 0.0, 0.0]
    assert cobertura.loc[2024].tolist() == [380, 100.0, 100.0, 98.9]
    assert cobertura.loc[2025].tolist() == [380, 100.0, 100.0, 98.4]


def test_resultado_vem_do_placar(tres_jogos):
    tres_jogos[["mandante_Placar", "visitante_Placar"]] = [[2, 1], [1, 1], [0, 3]]
    assert limpar(tres_jogos)["resultado"].tolist() == ["M", "E", "V"]


def test_limpar_nao_altera_a_entrada(bruto):
    copia = bruto.copy()
    limpar(bruto)
    pd.testing.assert_frame_equal(bruto, copia)


def test_resultado_coerente_com_vencedor(bruto, limpo):
    esperado = np.select([bruto["vencedor"] == bruto["mandante"], bruto["vencedor"] == "-"], ["M", "E"], "V")
    assert limpo["resultado"].notna().all()
    assert (limpo["resultado"] == esperado).all()


def test_posse_entre_0_e_100_e_soma_perto_de_100(limpo):
    posse = limpo[["posse_de_bola_mandante", "posse_de_bola_visitante"]].dropna()
    assert posse.ge(0).all(axis=None)
    assert posse.le(100).all(axis=None)
    assert posse.sum(axis=1).between(99, 101).all()


def test_chutes_no_alvo_nao_passa_de_chutes(limpo):
    for lado in ("mandante", "visitante"):
        chutes = limpo[[f"chutes_{lado}", f"chutes_no_alvo_{lado}"]].dropna()
        assert (chutes[f"chutes_no_alvo_{lado}"] <= chutes[f"chutes_{lado}"]).all()


def test_baseline_desde_2015(limpo):
    freq = limpo.loc[limpo["temporada"] >= 2015, "resultado"].value_counts(normalize=True)
    assert freq["M"] == pytest.approx(0.483, abs=0.001)
    assert freq["E"] == pytest.approx(0.269, abs=0.001)
    assert freq["V"] == pytest.approx(0.249, abs=0.001)


def test_parquet_preserva_tipos_e_valores(limpo, tmp_path):
    caminho = salvar(limpo, tmp_path / "partidas.parquet")
    pd.testing.assert_frame_equal(pd.read_parquet(caminho), limpo)
