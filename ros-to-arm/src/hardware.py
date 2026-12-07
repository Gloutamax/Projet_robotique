"""
Module d'abstraction matérielle (HAL) pour le bras ROS-to.
Gère la lecture des capteurs (GPIO, SPI, ADC) et le pilotage PWM (I2C / PCA9685)
"""

# Définition des positions de référence des 6 axes en degrés [Axe1, Axe2, Axe3, Axe4, Axe5, Axe6]
POSITIONS = {
    "REPOS": [0, 45, 90, 0, 45, 0],
    "APPROCHE_TAPIS": [0, 75, 110, 0, 30, 0],
    "SAISIE_PLAT": [0, 85, 120, 0, 20, 0],
    "DEPOT_CAISSE": [90, 70, 105, 0, 35, 0],
}

def verifier_securite() -> bool:
    """Vérifie la barrière immatérielle IR et les fins de course"""
    # TODO (Coéquipier 2) : Lire les roches GPIO de sécurité
    return True

def detecter_plat() -> bool: 
    """Vérifie si un plat est présent devant le capteur infrarouge"""
    # TODO (Coéquipier 2) : Lire l'état du capteur IR sur GPIO
    return True

def lire_rfid() -> str:
    """Lit l'identifiant du tag RFID du plat via le bus SPI"""
    # TODO (Coéquipier 2) : Implémenter la lecture RC522
    return "PLAT_STANDARD_01"

def lire_force_pince() -> float:
    """Lit la pression sur le capteur FSR402 via le convertisseur ADC."""
    # TODO (Coéquipier 2) : Convertir la valeur analogique en Newtons
    return 5.0

def deplacer_axes(angles: list[int]) -> None:
    """Envoie les consignes d'angles (6 DDL) au contrôleur PWM PCA9685 via I2C."""
    # TODO (Coéquipier 2) : Convertir les angles en signaux PWM
    print(f"[PWM - I2C] Consigne 6 axes : {angles}")

def commander_pince(fermer: bool) -> None:
    """Ouvre ou ferme le servomoteur de la pince (Canal 6 du PCA9685)."""
    etat = "FERMEE" if fermer else "OUVERTE"
    print(f"[PINCE] Etat demandé : {etat}")

if __name__ == "__main__": 
    # Test autonome du module matériel
    print("---Test unitaire hardware.py---")
    print("Securité OK :", verifier_securite())
    print("Plat détecté :", detecter_plat())
    print("Tag RFID :", lire_rfid())
    deplacer_axes(POSITIONS["REPOS"])
    commander_pince(False)
