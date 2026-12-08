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

def executer_cycle() -> None:
    """Exécute un cycle complet de prise et dépose d'un plat."""
    etat = "ATTENTE"
    infos_plat = DESTINATION_DEFAUT

    while True:
        # Vérification prioritaire de la sécurité à chaque itération
        if not hardware.verifier_securite():
            print("[ALERTE SECURITE] Intrusion ou fin de course déclenchée. Arrêt.")
            break
        
        if etat == "ATTENTE":
            hardware.deplacer_axes(hardware.POSITIONS["REPOS"])
            hardware.commander_pince(fermer=False)
            if hardware.detecter_plat():
                print("[ETAT : ATTENTE -> IDENTIFICATION] Plat détecté sur le tapis.")
                etat = "IDENTIFICATION"
            
        elif etat == "IDENTIFICATION":
            uid_lu = hardware.lire_rfid()
            # Recherche du tag dans le catalogue, sinon renvoie DESTINATION_DEFAUT
            infos_plat = CATALOGUE_PLATS.get(uid_lu, DESTINATION_DEFAUT)
            print(f"[ETAT : IDENTIFICATION -> SAISIE] Tag '{uid_lu}' -> {infos_plat['nom']}")
            etat = "SAISIE"
        
        elif etat == "SAISIE":
            hardware.deplacer_axes(hardware.POSITIONS["APPROCHE_TAPIS"])
            time.sleep(0.5)
            hardware.deplacer_axes(hardware.POSITIONS["SAISIE_PLAT"])
            hardware.commander_pince(fermer=True)
            force = hardware.lire_force_pince()
            print(f"[ETAT : SAISIE -> DEPOT] Plat saisi (Force FSR402 : {force} N)")
            etat = "DEPOT"
        
        elif etat == "DEPOT":
            cible = infos_plat["cible"]
            angles_cible = POSITIONS_DEPOT[cible]
            print(f"[ETAT : DEPOT] Transfert vers {cible}...")
            hardware.deplacer_axes(angles_cible)
            time.sleep(0.5)
            hardware.commander_pince(fermer=False)
            print(f"[SUCCES] {infos_plat['nom']} déposé dans {cible}.")
            hardware.deplacer_axes(hardware.POSITIONS["REPOSE"])
            break
        
        time.sleep(0.2)

if __name__ == "__main__":
    print("=== Démarrage du contrôleur ROS-to ===")
    executer_cycle()
