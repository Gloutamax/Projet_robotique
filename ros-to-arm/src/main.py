"""
Programme principal du bras manipulateur ROS-to (6 DDL).
Implémente la machine à états du cycle Pick and Place.
"""

import time
import hardware

# Base de données simulée associant un tag RFID à une destination
CATALOGUE_PLATS = {
    "RFID_CHAUD_01": {"nom": "Plat Chaud (Burger/frites)", "cible": "CAISSE_CHAUD"},
    "RFID_FROID_02": {"nom": "Plat Froid (Salade/Dessert)", "cible": "CAISSE_FROID"},
}
# Destination par défaut si le tag RFID n'est pas reconnu
DESTINATION_DEFAUT = {"nom": "Plat Inconnu", "cible": "ZONE_REJET"}

# Positions de dépôt spécifiques (en attendant que hardware.py les intègre)
POSITIONS_DEPOT = {
    "CAISSE_CHAUD": [90, 70, 105, 0, 35, 0],
    "CAISSE_FROID": [-90, 70, 105, 0, 35, 0],
    "ZONE_REJET": [180, 65, 100, 0, 40, 0],
}

# Sueils de sécurité pour le capteur de force FSR402 (en Newtons)
SEUIL_FORCE_MIN = 2.0 # En dessous : saisie dans le vide
SEUIL_FORCE_MAX = 12.0 # Au-dessus : risque d'écrasemen
MAX_TENTATIVES = 2 # Nombre d'essais avant abandon

# File de simulation pour la démonstration 
SCENARIO_DEMO = [
    "RFID_CHAUD_01",
    "RFID_FROID_02",
    "RFID_INCONNU_99",
    "RFID_CHAUD_01",
]

def deplacer_progressivement(
    angles_depart: list[int],
    angles_cible: list[int],
    nb_etapes: int = 5,
    delai: float = 0.06,
) -> list[int]:
    """
    Interpole linéairement le mouvement entre deux positions sur les 6 axes
    pour éviter les à-coups mécaniques. Renvoie la position finale atteinte.
    """
    for etape in range(1, nb_etapes + 1):
        ratio = etape / nb_etapes
        angles_intermediaires = [
            round(depart + (cible - depart) * ratio)
            for depart, cible in zip(angles_depart, angles_cible)
        ]
        hardware.deplacer_axes(angles_intermediaires)
        time.sleep(delai)
    
    return list(angles_cible)
    
def tenter_saisie(angles_actuels: list[int]) -> tuple[bool, list[int]]:
    """
    Gère l'approche, la fermeture de la pince et la vérification de la force.
    Renvoie True si le plat est correctement saisi, False sinon.
    """
    for essai in range(1, MAX_TENTATIVES + 1):
        print(f"-> Tentative de saisie {essai}/{MAX_TENTATIVES}...")
        angles_actuels = deplacer_progressivement(
            angles_actuels, hardware.POSITIONS["APPROCHE_TAPIS"]
        )
        angles_actuels = deplacer_progressivement(
            angles_actuels, hardware.POSITIONS["SAISIE_PLAT"]
        )

        hardware.commander_pince(fermer=True)
        time.sleep(0.15)

        force = hardware.lire_force_pince()
        print(f"-> Mesure FSR402 : {force} N")
        
        if force < SEUIL_FORCE_MIN:
            print("[ATTENTION] Force insuffisante (saisie dans le vide). Réouverture...")
            hardware.commander_pince(fermer=False)
            time.sleep(0.2)
        elif force > SEUIL_FORCE_MAX:
           print("[ALERTE] Force excessive (risque d'écrasement) ! Relâchement.") 
           hardware.commander_pince(fermer=False)
           return False, angles_actuels
        else:
            print("[OK] Saisie validée dans la plage nominale.")
            # On relève légèrement le bras (position d'approche) avant de pivoter
            angles_actuels = deplacer_progressivement(
                angles_actuels, hardware.POSITIONS["APPROCHE_TAPIS"]
            )
            return True, angles_actuels
        
        return False, angles_actuels
            
def executer_cycle_unitaire(
    angles_actuels: list[int], tag_simule: str | None = None
) -> tuple[str, list[int]]:
    """Exécute un cycle complet de prise et dépose d'un plat."""
    etat = "ATTENTE"
    infos_plat = DESTINATION_DEFAUT

    while True:
        # Vérification prioritaire de la sécurité à chaque itération
        if not hardware.verifier_securite():
            print("[ALERTE SECURITE] Intrusion ou fin de course déclenchée. Arrêt.")
            return "ARRET_URGENCE", angles_actuels
        
        if etat == "ATTENTE":
            if hardware.detecter_plat():
                print("[ETAT : ATTENTE --> IDENTIFICATION]Plat détecté.")
                etat = "IDENTIFICATION"
            
        elif etat == "IDENTIFICATION":
            # Utilise le tag du scénario de démo s'il est fourni, sinon interroge le lecteur SPI
            uid_lu = tag_simule if tag_simule is not None else hardware.lire_rfid()
            infos_plat = CATALOGUE_PLATS.get(uid_lu, DESTINATION_DEFAUT)
            print(f"[ETAT : IDENTIFICATION -> SAISIE] Tag '{uid_lu}' -> {infos_plat['nom']}")
            etat = "SAISIE"
        
        elif etat == "SAISIE":
            saisie_reussie, angles_actuels = tenter_saisie(angles_actuels)
            if saisie_reussie:
                etat = "DEPOT"
            else:
                print("[ETAT : SAISIE --> REPOS] Echec de saisie, retour en position initiale.")
                angles_actuels = deplacer_progressivement(
                    angles_actuels, hardware.POSITIONS["REPOS"]
                )               
                return "ECHEC_SAISIE", angles_actuels

        elif etat == "DEPOT":
            cible = infos_plat["cible"]
            angles_cible = POSITIONS_DEPOT[cible]
            print(f"[ETAT : DEPOT] Transfert progressif vers {cible}...")
            angles_actuels = deplacer_progressivement(angles_actuels, angles_cible)
            
            hardware.commander_pince(fermer=False)
            print(f"[SUCCES] {infos_plat['nom']} déposé dans {cible}.")

            angles_actuels = deplacer_progressivement(
                angles_actuels, hardware.POSITIONS["REPOS"]
            )
            return cible, angles_actuels
        
        time.sleep(0.1)
        
def lancer_demonstration() -> None:
    """Lance le traitement complet de la file de plats et affiche le bilan."""
    bilan = {
        "CAISSE_CHAUD": 0,
        "CAISSE_FROID": 0,
        "ZONE_REJET": 0,
        "ECHEC_SAISIE": 0,
    }
    
    angles_bras = list(hardware.POSITIONS["REPOS"])
    hardware.deplacer_axes(angles_bras)
    hardware.commander_pince(fermer=False)

    for numero, tag in enumerate(SCENARIO_DEMO, start=1):
        print(f"\n--- Traitement du plateau {numero}/{len(SCENARIO_DEMO)}---")
        resultat, angles_bras = executer_cycle_unitaire(angles_bras, tag_simule=tag)

        if resultat == "ARRET_URGENCE":
            print("Interruption générale du service suite à une alerte sécurité.")
            break
        
        bilan[resultat] = bilan.get(resultat, 0) + 1
        time.sleep(0.4)
    
    print("\n==========================================")
    print("     BILAN DU CYCLE DE PRODUCTION     ")
    print("==========================================")
    for categorie, total in bilan.items():
        print(f"- {categorie:<15} : {total} plateau(x)")
    print("==========================================")

if __name__ == "__main__":
    print("=== Démarrage du contrôleur ROS-to ===")
    lancer_demonstration()
