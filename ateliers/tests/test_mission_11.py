"""Mission 11 — un premier réseau de neurones. Socle : trous 1 à 5.     python -m pytest ateliers/tests/test_mission_11.py

Les trous 1 et 2 se testent sans PyTorch. Les tests des trous 3 à 5 sont « sautés » si PyTorch n'est pas installé :
lancez-les dans le cahier gpu/mission_11_reseau.ipynb.
"""
import numpy as np
import pandas as pd
import pytest

from vigie.mes_modeles import reseau


def dans_l_ordre(X, y, employeur, fin):
    """Range les exemples par employeur puis par mois de fin : l'ordre dans lequel vous les renvoyez est libre."""
    ordre = np.lexsort((fin, employeur))
    return X[ordre], y[ordre], employeur[ordre], fin[ordre]


def petites_series() -> tuple[np.ndarray, np.ndarray]:
    """4 employeurs, 12 mois, une seule série. La case (employeur e, mois m) contient 100 × e + m : on sait d'où elle vient."""
    series = (100 * np.arange(4)[:, None] + np.arange(12)[None, :]).astype("float32")[:, :, None]
    debut_defaut = np.array([reseau.JAMAIS, 7, 2, 10])        # l'employeur 0 ne fait jamais défaut ; le 2 dès le mois 2
    return series, debut_defaut


# ---------------------------------------------------------------- trou 1 : des fenêtres qui ne regardent pas le futur
def test_trou_1_cibles_calculables_a_la_main():
    series, debut_defaut = petites_series()
    X, y, employeur, fin = reseau.fenetres(series, debut_defaut, longueur=4, horizon=3)
    assert X.shape == (16, 4, 1) and len(y) == len(employeur) == len(fin) == 16, \
        "12 mois, fenêtres de 4 mois, 3 mois d'horizon : les mois de fin vont de 3 à 8. 6 fenêtres pour l'employeur 0, 4 pour le 1, 0 pour le 2, 6 pour le 3"
    cibles = {(int(e), int(t)): int(c) for e, t, c in zip(employeur, fin, y)}
    # employeur 0 : jamais de défaut, six fenêtres (fins 3 à 8), toutes à 0
    assert [cibles[0, t] for t in range(3, 9)] == [0, 0, 0, 0, 0, 0]
    # employeur 1 : défaut au mois 7. Fenêtres de fin 3 à 6 seulement. Fin 3 : on regarde les mois 4, 5, 6 → 0. Fin 4 : mois 5, 6, 7 → 1.
    assert [cibles[1, t] for t in range(3, 7)] == [0, 1, 1, 1] and (1, 7) not in cibles, \
        "au mois 7 l'employeur 1 est déjà en défaut : il n'y a plus rien à prédire pour lui"
    # employeur 2 : en défaut dès le mois 2, avant la fin de la première fenêtre → aucun exemple
    assert not any(e == 2 for e, _ in cibles)
    # employeur 3 : défaut au mois 10. Fin 6 : mois 7, 8, 9 → 0. Fin 7 : mois 8, 9, 10 → 1.
    assert [cibles[3, t] for t in range(3, 9)] == [0, 0, 0, 0, 1, 1]


def test_trou_1_aucune_fenetre_ne_contient_un_mois_de_la_periode_cible():
    series, debut_defaut = petites_series()
    X, y, employeur, fin = reseau.fenetres(series, debut_defaut, longueur=4, horizon=3)
    mois_vus, employeur_vu = (X[:, :, 0] % 100).astype(int), (X[:, :, 0] // 100).astype(int)
    assert (mois_vus.max(axis=1) <= fin).all(), \
        "une fenêtre contient un mois POSTÉRIEUR à son mois de fin : ce mois appartient à la période cible, le modèle verrait la réponse"
    assert (mois_vus == fin[:, None] + np.arange(-3, 1)).all(), \
        "une fenêtre de fin t contient exactement les mois t-3, t-2, t-1 et t, dans cet ordre (pour longueur=4)"
    assert (employeur_vu == employeur[:, None]).all(), "le tableau `employeur` doit donner le numéro de l'employeur de chaque fenêtre"
    assert (debut_defaut[employeur] > fin).all(), "un employeur dont le défaut a déjà commencé n'est plus à prédire"
    assert fin.min() == 3, "la première fenêtre possible se termine au mois longueur - 1"
    assert fin.max() == 8, \
        "12 mois et 3 mois d'horizon : la dernière fenêtre finit au mois 8. Au-delà, on écrirait « pas de défaut » sans connaître les 3 mois suivants"


def test_trou_1_changer_le_futur_ne_change_pas_les_fenetres_du_passe():
    rng = np.random.default_rng(0)
    series, debut_defaut = rng.random((5, 20, 3)).astype("float32"), np.full(5, reseau.JAMAIS)
    futur_efface = series.copy()
    futur_efface[:, 10:] = -1                                   # on efface tout ce qui suit le mois 9
    X, _, _, fin = dans_l_ordre(*reseau.fenetres(series, debut_defaut, longueur=6, horizon=2))
    X2, _, _, fin2 = dans_l_ordre(*reseau.fenetres(futur_efface, debut_defaut, longueur=6, horizon=2))
    assert (fin == fin2).all() and len(fin) == 5 * 13, "5 employeurs, mois de fin de 5 à 17 : 65 fenêtres"
    assert (X[fin <= 9] == X2[fin2 <= 9]).all(), \
        "des fenêtres qui finissent au mois 9 ou avant changent quand on modifie les mois 10 et suivants : elles regardent le futur"


def test_trou_1_l_horizon_est_un_parametre():
    series, debut_defaut = petites_series()
    _, y, _, fin = reseau.fenetres(series, debut_defaut, longueur=4, horizon=1)
    # horizon d'un mois : fins de 3 à 10. Employeur 0 : 8 fenêtres. Employeur 1 : fins 3 à 6, seule la fin 6 est positive.
    # Employeur 3 : fins 3 à 9, seule la fin 9 est positive. 8 + 4 + 7 = 19 fenêtres, 2 positives.
    assert (len(y), int(y.sum()), int(fin.max())) == (19, 2, 10)


# ---------------------------------------------------------------- trou 2 : découper par date ET par employeur
def fenetres_fabriquees(nb_employeurs: int = 600, nb_mois: int = 30) -> tuple[np.ndarray, np.ndarray]:
    """Chaque employeur a une fenêtre pour chaque mois de fin, de 0 à 29."""
    return np.repeat(np.arange(nb_employeurs), nb_mois), np.tile(np.arange(nb_mois), nb_employeurs)


def test_trou_2_aucun_employeur_dans_deux_jeux_et_des_periodes_qui_se_suivent():
    employeur, fin = fenetres_fabriquees()
    jeu = reseau.decouper(employeur, fin, 600, fin_entrainement=10, fin_validation=20)
    assert len(jeu) == len(fin) and set(jeu) == {"entrainement", "validation", "test", "ecarte"}
    t = pd.DataFrame({"employeur": employeur, "fin": fin, "jeu": jeu})
    garde = t[t.jeu != "ecarte"]
    assert garde.groupby("employeur").jeu.nunique().max() == 1, \
        "un même employeur a des fenêtres dans deux jeux : le tirage se fait par EMPLOYEUR, pas par ligne, et la date seule ne suffit pas"
    bornes = garde.groupby("jeu").fin.agg(["min", "max"])
    assert bornes.loc["entrainement", "max"] < 10 <= bornes.loc["validation", "min"] and bornes.loc["validation", "max"] < 20 <= bornes.loc["test", "min"], \
        "les périodes se chevauchent : le tirage par employeur seul ne suffit pas, il faut aussi couper par date"
    # chaque employeur a 10 fenêtres dans chaque période et ne garde que celles de son groupe : exactement un tiers des fenêtres reste
    assert (garde.groupby("employeur").size() == 10).all() and garde.employeur.nunique() == 600, \
        "chaque employeur garde toutes les fenêtres de SA période, et seulement elles"
    parts = garde.groupby("jeu").employeur.nunique() / 600
    # mesuré avec le corrigé, pour 600 employeurs : 0,457 / 0,213 / 0,330 (écart maximal de 0,043 sur 5 graines)
    assert abs(parts["entrainement"] - 0.5) < 0.08 and abs(parts["validation"] - 0.2) < 0.08 and abs(parts["test"] - 0.3) < 0.08, \
        f"parts des employeurs attendues : environ 0,5 / 0,2 / 0,3 (PARTS_DES_EMPLOYEURS). Trouvé : {parts.round(2).to_dict()}"


def test_trou_2_la_graine_et_les_dates_sont_des_parametres():
    employeur, fin = fenetres_fabriquees()
    jeu = reseau.decouper(employeur, fin, 600, 10, 20, graine=0)
    assert (reseau.decouper(employeur, fin, 600, 10, 20, graine=0) == jeu).all(), "même graine, même découpage"
    assert (reseau.decouper(employeur, fin, 600, 10, 20, graine=1) != jeu).any(), "une autre graine doit donner un autre tirage"
    # si les deux dates valent 0, toutes les fenêtres sont de la période « test » : seuls les employeurs du groupe test en gardent
    tout_en_test = reseau.decouper(employeur, fin, 600, 0, 0)
    assert set(tout_en_test) == {"test", "ecarte"}
    assert pd.Series(tout_en_test == "test").groupby(employeur).mean().isin([0.0, 1.0]).all()


def test_l_ensemble_trois_jeux_sur_les_donnees():
    jeux = reseau.jeux_de_fenetres()
    volumes = {nom: (len(y), int(y.sum())) for nom, (X, y) in jeux.items()}
    # mesuré avec le corrigé : entraînement 60 699 fenêtres dont 1 443 positives, validation 10 704 dont 285, test 23 156 dont 616.
    # Avec un autre tirage des employeurs (10 graines) : 60 000 à 62 200, 10 200 à 11 200, 21 800 à 23 200.
    assert 50_000 < volumes["entrainement"][0] < 70_000 and 8_000 < volumes["validation"][0] < 15_000 and 18_000 < volumes["test"][0] < 28_000, volumes
    for nom, (X, y) in jeux.items():
        assert X.shape[1:] == (12, 3) and len(X) == len(y)
        assert 0.01 < y.mean() < 0.045, f"{nom} : {y.mean():.1%} de fenêtres positives, attendu entre 2 et 3 % (mesuré : de 1,9 à 3,2 % sur 10 graines)"


# ---------------------------------------------------------------- trou 3 : le calcul du réseau
def test_trou_3_forme_de_la_sortie():
    torch = pytest.importorskip("torch")
    torch.manual_seed(0)
    r = reseau.Reseau()
    assert r(torch.randn(5, 12, 3)).shape == (5,), "5 fenêtres en entrée : 5 nombres en sortie, forme (5,) et non (5, 1)"
    assert r(torch.randn(1, 12, 3)).shape == (1,), "une seule fenêtre : la sortie garde la forme (1,). Employez .squeeze(1), pas .squeeze()"


def test_trou_3_deux_couches_cachees_et_une_sortie_brute():
    torch = pytest.importorskip("torch")
    torch.manual_seed(0)
    r, x = reseau.Reseau(), torch.randn(50, 12, 3)
    r(x).sum().backward()
    for nom, poids in r.named_parameters():
        assert poids.grad is not None and poids.grad.abs().sum() > 0, f"« {nom} » ne participe pas au calcul : les trois couches doivent servir"
    with torch.no_grad():
        # une fonction sans relu est une droite : f(x) + f(-x) vaudrait toujours 2 × f(0)
        ecart = (r(x) + r(-x) - 2 * r(torch.zeros(50, 12, 3))).abs().max()
        assert ecart > 1e-3, "sans torch.relu entre les couches, le réseau n'est qu'une droite : trois couches n'en valent qu'une"
        # on règle la dernière couche pour qu'elle réponde toujours -5 : la sortie du réseau doit valoir -5
        r.sortie.weight.zero_()
        r.sortie.bias.fill_(-5.0)
        assert torch.allclose(r(x), torch.full((50,), -5.0)), \
            "la sortie doit rester un nombre quelconque, ici -5 : ni relu (qui donnerait 0) ni sigmoïde (0,007) après la dernière couche"


# ---------------------------------------------------------------- trou 4 : le pas d'entraînement
def test_trou_4_trois_pas_calculables_a_la_main():
    torch = pytest.importorskip("torch")
    modele = torch.nn.Linear(1, 1, bias=False)                  # un seul poids w : la sortie vaut w × x
    with torch.no_grad():
        modele.weight.fill_(8.0)
    optimiseur = torch.optim.SGD(modele.parameters(), lr=0.25)
    x, y = torch.ones(1, 1), torch.zeros(1, 1)
    # entrée 1, cible 0 : la perte vaut w², son gradient 2w. Un pas de 0,25 retire 0,25 × 2w : le poids est divisé par deux.
    # Poids : 8 → 4 → 2 → 1. Pertes mesurées avant chaque pas : 64, 16, 4.
    pertes, poids = [], []
    for _ in range(3):
        pertes.append(reseau.pas_d_entrainement(modele, optimiseur, torch.nn.MSELoss(), x, y))
        poids.append(modele.weight.item())
    assert isinstance(pertes[0], float), "renvoyez perte.item() : un nombre ordinaire, pas un tenseur"
    assert poids[0] == pytest.approx(4.0), f"après un pas, le poids devait passer de 8 à 4. Trouvé {poids[0]} : backward() puis step() ?"
    assert poids == pytest.approx([4.0, 2.0, 1.0]), \
        f"poids attendus 4, 2, 1 ; trouvés {poids}. Sans optimiseur.zero_grad(), les gradients s'additionnent d'un pas à l'autre (8 → 4 → -2)"
    assert pertes == pytest.approx([64.0, 16.0, 4.0])


def test_trou_4_la_perte_baisse_en_vingt_pas():
    torch = pytest.importorskip("torch")
    torch.manual_seed(0)
    x = torch.randn(200, 12, 3)                                 # 200 fausses fenêtres
    y = (x[:, :, 0].mean(dim=1) > 0).float()                    # cible facile : la première série est-elle positive en moyenne ?
    modele = torch.nn.Sequential(torch.nn.Flatten(), torch.nn.Linear(36, 1), torch.nn.Flatten(0))
    optimiseur = torch.optim.Adam(modele.parameters(), lr=0.05)
    pertes = [reseau.pas_d_entrainement(modele, optimiseur, torch.nn.BCEWithLogitsLoss(), x, y) for _ in range(20)]
    # mesuré avec le corrigé : de 0,72 au premier pas à 0,15 au vingtième
    assert pertes[-1] < 0.5 * pertes[0], f"la perte devait baisser de plus de moitié en 20 pas : {pertes[0]:.2f} → {pertes[-1]:.2f}"


# ---------------------------------------------------------------- trou 5 : l'arrêt précoce
def fausse_epoque(torch, modele, pertes_entrainement: list[float], pertes_validation: list[float]):
    """Imite l'entraînement : à l'époque n, le poids du modèle prend la valeur n et deux pertes écrites à l'avance sont renvoyées."""
    appels = []

    def une_epoque() -> tuple[float, float]:
        appels.append(len(appels) + 1)
        with torch.no_grad():
            modele.weight.fill_(float(len(appels)))             # modifié sur place, comme le fait un optimiseur
        return pertes_entrainement[len(appels) - 1], pertes_validation[len(appels) - 1]

    return une_epoque, appels


ENTRAINEMENT_QUI_BAISSE = [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1]
VALIDATION_QUI_REMONTE = [0.90, 0.70, 0.50, 0.60, 0.55, 0.80, 0.40, 0.90, 0.95, 1.00]     # meilleure époque : la 3, puis la 7


def test_trou_5_arret_sur_la_validation_et_meilleur_etat_restaure():
    torch = pytest.importorskip("torch")
    modele = torch.nn.Linear(1, 1)
    une_epoque, appels = fausse_epoque(torch, modele, ENTRAINEMENT_QUI_BAISSE, VALIDATION_QUI_REMONTE)
    journal = reseau.entrainer(modele, une_epoque, epoques_max=10, patience=2)
    # validation : 0,90 ; 0,70 ; 0,50 (meilleure) ; 0,60 (1 époque sans progrès) ; 0,55 (2 époques sans progrès : on arrête)
    assert len(appels) < 10, "l'entraînement est allé jusqu'au bout : la perte d'ENTRAÎNEMENT baisse toujours, c'est celle de VALIDATION qu'il faut surveiller"
    assert len(appels) == 5, \
        f"{len(appels)} époques faites, 5 attendues : 0,55 est mieux que 0,60 mais pas mieux que la MEILLEURE perte (0,50), ce n'est pas un progrès"
    assert list(journal.columns) == ["epoque", "perte_entrainement", "perte_validation"] and journal.epoque.tolist() == [1, 2, 3, 4, 5]
    assert journal.perte_validation.tolist() == VALIDATION_QUI_REMONTE[:5] and journal.perte_entrainement.tolist() == ENTRAINEMENT_QUI_BAISSE[:5]
    assert modele.weight.item() == pytest.approx(3.0), \
        (f"le réseau est dans l'état de l'époque {modele.weight.item():.0f}, pas de la meilleure (la 3) : load_state_dict(meilleur_etat) à la fin, "
         f"et une vraie COPIE au moment de garder l'état, copy.deepcopy(reseau.state_dict()), sinon l'état gardé continue de changer")


def test_trou_5_la_patience_est_un_parametre():
    torch = pytest.importorskip("torch")
    modele = torch.nn.Linear(1, 1)
    une_epoque, appels = fausse_epoque(torch, modele, ENTRAINEMENT_QUI_BAISSE, VALIDATION_QUI_REMONTE)
    reseau.entrainer(modele, une_epoque, epoques_max=10, patience=3)
    assert (len(appels), modele.weight.item()) == (6, 3.0), "patience de 3 : époques 4, 5 et 6 sans progrès, arrêt après la 6e, retour à l'état de la 3e"

    une_epoque, appels = fausse_epoque(torch, modele, ENTRAINEMENT_QUI_BAISSE, VALIDATION_QUI_REMONTE)
    reseau.entrainer(modele, une_epoque, epoques_max=10, patience=4)
    # patience de 4 : les époques 4, 5, 6 sont sans progrès, la 7 (0,40) bat le record ; puis 8, 9, 10 sans progrès et epoques_max est atteint
    assert (len(appels), modele.weight.item()) == (10, 7.0), "patience de 4 : on va jusqu'à epoques_max, et on revient à l'état de la 7e époque"


def test_trou_5_tant_que_la_validation_progresse_on_continue():
    torch = pytest.importorskip("torch")
    modele = torch.nn.Linear(1, 1)
    # ici c'est la perte d'entraînement qui remonte, et la validation qui progresse à chaque époque
    une_epoque, appels = fausse_epoque(torch, modele, [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2], [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3])
    journal = reseau.entrainer(modele, une_epoque, epoques_max=6, patience=2)
    assert len(appels) == len(journal) == 6, \
        f"{len(appels)} époques faites, 6 attendues : la validation progressait encore (arrêt sur la perte d'entraînement ?) et epoques_max vaut 6"
    assert modele.weight.item() == pytest.approx(6.0), "la meilleure époque est la dernière : c'est son état qu'on garde"


# ---------------------------------------------------------------- l'ensemble : le réseau apprend quelque chose
def test_l_ensemble_le_reseau_fait_mieux_que_la_regle_simple():
    pytest.importorskip("torch")
    bilan = reseau.chaine_complete(graine=0)
    journal, mesures = bilan["journal"], bilan["precision_moyenne_test"]
    assert 5 <= len(journal) <= reseau.EPOQUES_MAX and journal.perte_validation.min() < journal.perte_validation.iloc[0]
    assert len(journal) - bilan["meilleure_epoque"] <= reseau.PATIENCE, \
        "l'entraînement a continué plus de PATIENCE époques après la meilleure époque de validation : il devait s'arrêter"
    # mesuré avec le corrigé, sur le test : règle simple 0,278 ; réseau de 0,68 à 0,70 selon la graine du réseau (4 graines).
    # Avec un autre tirage des employeurs (7 graines) : règle simple de 0,30 à 0,36, réseau de 0,70 à 0,76.
    assert mesures["reseau"] > 0.5 and mesures["reseau"] > mesures["regle_simple"] + 0.2, \
        f"précision moyenne sur le test : réseau {mesures['reseau']}, règle simple {mesures['regle_simple']}. Attendu : réseau vers 0,68"
