# Projet ROS-to — Bras articulé Pick & Place (6 DDL)

Code de commande et de simulation logique du bras robotisé à 6 degrés de liberté conçu pour l'automatisation du conditionnement de plats en restauration.

## Structure du dépôt
- `src/main.py` : Machine à états principale (logique de décision et séquencement).
- `src/hardware.py` : Interface matérielle simulée (capteurs IR, RFID RC522, force FSR402 et bus I2C PCA9685).
- `cad_step/` : Modèles 3D exportés au format `.step` pour la simulation sous SolidWorks Motion.

## Exécution rapide
```bash
python src/main.py