"""
Programme principal du bras manipulateur ROS-to (6 DDL).
Implémente la machine à états du cycle Pick and Place.
"""

import time
import hardware

def executer_cycle() -> None:
    """Exécute un cycle complet de prise et dépose d'un plat."""
    etat = "ATTENTE"
    uid_plat = ""

    while True:
        # Vérification prioritaire de la sécurité à chaque itération
        if not hardware.verifier_securite():
            print("[ALERTE SECURITE] Intrusion ou fin de course déclenchée. Arrêt.")
            break
        
        if etat == "ATTENTE":
            hardware.deplacer_axes(hardware.POSITIONS["REPOS"])
            hardware.commander_pince(fermer=False)
            if hardware.detecter_plat():
                print("[ETAT] Plat détecté sur le tapis.")
                etat = "IDENTIFICATION"
            
        elif etat == "IDENTIFICATION":
            uid_plat = hardware.lire_rfid()
            print(f"[ETAT] Plat identifié : {uid_plat}")
            etat = "SAISIE"
        
        elif etat == "SAISIE":
            hardware.deplacer_axes(hardware.POSITIONS["APPROCHE_TAPIS"])
            time.sleep(0.5)
            hardware.deplacer_axes(hardware.POSITIONS["SAISIE_PLAT"])
            hardware.commander_pince(fermer=True)
            force = hardware.lire_force_pince()
            print(f"[ETAT] Saisie confirmée (Force FSR402 : {force}N)")
            etat = "DEPOT"
        
        elif etat == "DEPOT":
            hardware.deplacer_axes(hardware.POSITIONS["DEPOT_CAISSE"])
            time.sleep(0.5)
            hardware.commander_pince(fermer=False)
            print(f"[ETAT] Plat {uid_plat} déposé en caisse.")
            hardware.deplacer_axes(hardware.POSITIONS["REPOS"])
            break # Fin d'un cycle de démonstration
        
        time.sleep(0.2)

if __name__ == "__main__":
    print("=== Démarrage du contrôleur ROS-to ===")
    executer_cycle()
