# Journal des versions

## 0.5.0 — décembre 2026

- Volet d'aperçu : jusqu'à trois volets ouverts en même temps, au lieu d'un seul. Un volet de plus attend, puis se charge seul dès qu'une place se libère. Réserve de mémoire, un seul chargement lourd à la fois et maillage STEP partagé entre miniature et aperçu.
- Conservation des indices et des couleurs, sélection par blocs, nuages de points Draco et redimensionnements limités aux changements utiles.
- Panoramique, zoom au pointeur, pivot sur double-clic et commandes flottantes masquables.
- Draco Viewer, dans le menu Démarrer ou par le bouton ↗ du volet : fenêtres indépendantes, fichiers récents, navigation par dossier, diagnostic et estimation de masse.
- Viewer et commandes flottantes en français ou en anglais selon la langue de Windows. Les flèches passent au-delà d'un fichier illisible, et la fenêtre se ferme même pendant un chargement.
- Une mise à jour garde les limites réglées dans `preview.ini`.

## 0.4.0 — novembre 2026

- Volet d'aperçu : mesure de distance (touche M, deux clics sur le modèle), en millimètres avec les écarts X, Y et Z.

## 0.3.1 — novembre 2026

- Correction : certains OBJ (fichiers texte) étaient pris pour un STL tronqué et s'affichaient vides, avec des dimensions absurdes.

## 0.3.0 — novembre 2026

- Volet d'aperçu : vues prédéfinies aux touches 0 à 6, comme dans Bambu Studio, OrcaSlicer et PrusaSlicer (1 dessus, 2 dessous, 3 face, 4 arrière, 5 gauche, 6 droite, 0 ou R vue de départ).

## 0.2.2 — novembre 2026

- Le runtime Visual C++ de Microsoft est inclus à côté du lecteur STEP : miniatures et aperçu des STEP marchent sur un PC où le « Visual C++ Redistributable » n'est pas installé.

## 0.2.1 — novembre 2026

- L'installateur signale « 3D Viewer » de Microsoft s'il est installé (il garde le volet d'aperçu des STL, OBJ et 3MF) et propose d'ouvrir « Applications installées » pour le retirer.
- README : cette consigne est remontée dans la section Installation.

## 0.2.0 — novembre 2026

- Nouveaux formats : PLY, glTF (GLB, et GLTF à données intégrées ; compression Draco comprise), AMF (ZIP compris).
- Couleurs des projets Bambu Studio, OrcaSlicer et PrusaSlicer : filament de chaque objet et pièce, peinture multicolore.
- Dimensions en millimètres et nombre de triangles en bas du volet d'aperçu.
- Textes en français ou en anglais selon la langue de Windows.
- Clic droit sur un dossier : « Refaire les miniatures 3D », sans toucher aux fichiers.

## 0.1.0 — novembre 2026

Première version publiée séparément de dracoconv.

- Miniatures et aperçu 3D des `.drc`, `.step`, `.stp`, `.stl`, `.obj` et `.3mf` dans l'Explorateur Windows.
- STEP : couleurs des pièces et des faces, vitrages translucides, assemblages jusqu'à 200 Mo, cache court du maillage.
- Isolation : processus séparé à faible intégrité, limites de mémoire et de temps, nettoyage des dossiers temporaires après plantage.
- Installateur Windows autonome (Python embarqué, OpenCascade inclus), par utilisateur ; retrait réversible.
