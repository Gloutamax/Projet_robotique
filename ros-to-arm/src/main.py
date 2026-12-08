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

def deplacer_progressivement(
    angles_depart: list[int],
    angles_cible: list[int],
    nb_etapes: int = 5,
    delai: float = 0.08,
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
        time.sleep(0.2)

        force = hardware.lire_force_pince()
        print(f"-> Mesure FSR402 : {force} N")
        
        if force < SEUIL_FORCE_MIN:
            print("[ATTENTION] Force insuffisante (saisie dans le vide). Réouverture...")
            hardware.commander_pince(fermer=False)
            time.sleep(0.3)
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
            
def executer_cycle() -> None:
    """Exécute un cycle complet de prise et dépose d'un plat."""
    etat = "ATTENTE"
    infos_plat = DESTINATION_DEFAUT
    angles_actuels = list(hardware.POSITIONS["REPOS"])

    hardware.deplacer_axes(angles_actuels)
    hardware.commander_pince(fermer=False)

    while True:
        # Vérification prioritaire de la sécurité à chaque itération
        if not hardware.verifier_securite():
            print("[ALERTE SECURITE] Intrusion ou fin de course déclenchée. Arrêt.")
            break
        
        if etat == "ATTENTE":
            if hardware.detecter_plat():
                print("[ETAT : ATTENTE --> IDENTIFICATION]Plat détecté.")
                etat = "IDENTIFICATION"
            
        elif etat == "IDENTIFICATION":
            uid_lu = hardware.lire_rfid()
            # Recherche du tag dans le catalogue, sinon renvoie DESTINATION_DEFAUT
            infos_plat = CATALOGUE_PLATS.get(uid_lu, DESTINATION_DEFAUT)
            print(f"[ETAT : IDENTIFICATION -> SAISIE] Tag '{uid_lu}' -> {infos_plat['nom']}")
            etat = "SAISIE"
        
        elif etat == "SAISIE":
            saisie_reussie, angles_actuels = tenter_saisie(angles_actuels)
            if saisie_reussie:
                etat = "DEPOT"
            else:
                print("[ETAT : SAISIE --> ATTENTE] Echec de saisie, retour au repos.")
                angles_actuels = deplacer_progressivement(
                    angles_actuels, hardware.POSITIONS["REPOS"]
                )               
                break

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
            break
        
        time.sleep(0.1)

if __name__ == "__main__":
    print("=== Démarrage du contrôleur ROS-to ===")
    executer_cycle()
