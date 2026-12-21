# Aperçus simultanés — CAST-102 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** afficher des modèles indépendants dans plusieurs dossiers sans saturer Windows ni fermer un aperçu existant pour en ouvrir un autre.

**Architecture:** garder un processus isolé par aperçu. Remplacer le verrou unique par des places à durée de vie liée aux handles, communes aux processus de la session ; une réservation distincte pour le chargement, libérée au signal `ready`. Admission sans attente bloquante, reprise par minuterie du volet.

**Tech Stack:** Windows x64, C++17 MSVC, COM, Job Objects, Python/PySide6 existant.

**Spec:** `C:/Users/Admin/Projects/DracoConv/Audit-CAST-102.md`, option B, phase Explorateur seule. CAST-103 (viewer autonome) puis CAST-104 (ergonomie) hors périmètre de cette livraison.

## Global Constraints

- 1, 2 ou 3 volets, par défaut 3 ; un modèle par volet. Trois rendus au total, miniatures comprises. Un chargement lourd à la fois, rendus à la demande.
- 3 Gio par job complet, 4 processus maximum par job, 9 Gio cumulés au plus pour les jobs, pas pour tout Windows ni la mémoire vidéo. 90 s pour le démarrage effectif, pas pour la consultation. Préserver isolation Low, limites des formats et récupération après crash.
- Aucune inscription dans le registre, installation, fermeture d’Explorer ni publication sans accord. Branche isolée depuis `385a6c5`. Ne pas modifier DracoConv.

## Review Focus

1. Deux objets COM sur un même thread ne doivent pas contourner le plafond.
2. Appels concurrents depuis hôtes de niveaux d’intégrité différents : pas de deuxième compteur indépendant.
3. Fermeture, plantage, échec de démarrage : récupérer toutes les places sans tuer un autre rendu.
4. Conversion en cours : tenir compte de la capacité d’engagement et de la RAM physique ; pas de nouvelle charge si données inconnues.
5. Défilement rapide : limiter les copies temporaires, ne jamais relancer une ancienne sélection.

---

### Task 1 — Admission et budgets

**Files:** créer `windows/preview/admission.h`, `windows/preview/probes/admission_probe.cpp` ; modifier `windows/preview/build.ps1`.

**Interfaces:** `unsigned previewLimit(int value)` ; `bool hasBudget(uint64_t physicalFree, uint64_t commitFree, unsigned occupied)` en octets ; `Admission::tryAcquire(bool thumbnail, unsigned limit)` renvoie `HRESULT` ; `loaded()` libère la place de chargement, `reset()` libère tout, appels idempotents.

- [ ] Écrire les assertions dans la sonde, avec noms de test séparés. Exemples en Gio (`G = 1ull << 30`) :
```cpp
assert(previewLimit(0)==1 && previewLimit(2)==2 && previewLimit(4)==1);
assert(!hasBudget(20*G,4*G,0) && !hasBudget(4*G,20*G,0));
assert(hasBudget(11*G,11*G,2) && !hasBudget(11*G,11*G,3));
assert(!hasBudget(11*G,10*G,2));
```
- [ ] `powershell.exe -NoProfile -File windows/preview/build.ps1 -AdmissionOnly` : constater l’absence de la politique avant implémentation.
- [ ] Utiliser le réglage `[limits] previews` de `preview.ini`, absence = 3, valeur invalide = 1. Choix prudent proposé : laisser au moins 2 Gio sur les deux mesures après avoir compté 3 Gio par place occupée et nouvelle, même si cela surestime les réservations. Contrôle atomique sous verrou très court sans attente ; repli sur refus si erreur. Baux exclusifs de session dans LocalLow avec noms fixes, sans dépendance au thread. Ne jamais écraser ou suivre un lien de fichier de réservation. Vérifier les droits croisés Low/Medium.
- [ ] Tester le plafond sur un thread et entre processus : `S_OK` après chaque `loaded()` jusqu’au plafond, puis `ERROR_BUSY`, reprise après `reset()` et sortie forcée d’une sonde. Tester le même compteur avec miniatures et des hôtes Low/Medium. Échec de lecture mémoire : aucun lancement.
- [ ] Recompiler puis exécuter `windows/preview/build/admission_probe.exe` : code 0 et toutes assertions exécutées. Commit local ciblé sur la branche de travail.

### Task 2 — Cycle de vie réel du volet

**Files:** modifier `windows/preview/bridge.cpp`, `windows/preview/probes/preview_probe.cpp`, `windows/preview/build.ps1`, `README.md`, `README.en.md` ; vérifier `explorer_preview/step_preview.py` et `explorer_preview/preview_temp.py`.

**Interfaces:** `Handler` possède son `Admission` et sa réservation de copie. `launch()` appelle `tryAcquire`, `monitor()` appelle `loaded()` à `ready`, `stopHelper()` appelle `reset()` après arrêt. Le même chemin couvre les miniatures sans bloquer leur hôte en cas de saturation.

- [ ] Étendre la sonde COM locale (sans inscription) avec `--multi` : `assert(readyCount==3 && waitingCount==1)` puis fermeture du deuxième volet, `assert(fourthReady && readyCount==3)`. Compter les fenêtres enfants réellement prêtes, pas seulement `S_OK`. Essai négatif sur la DLL de base dans un dossier de test.
- [ ] Réserver avant copie dans `Initialize` un maximum de quatre flux de volets et un de miniature par session, chacun ≤ 200 Mio ; refuser le surplus avant lecture, libérer sur chaque sortie. Conserver les limites spécifiques du décodeur. Afficher l’attente dans la limite de ces flux. Sérialiser les chargements jusqu’à `ready` ou sortie. En cas de saturation, réessayer après 1 s sans bloquer le fil UI ; annuler sur `Unload` ou changement de sélection. Distinguer ressources insuffisantes, saturation et erreurs définitives en français et anglais. Contrôler `SetTimer` et toutes les branches d’échec.
- [ ] Tester `Unload` pendant attente, défilement, crash, délai, entrée vide, même STL dans deux dossiers, STEP et 3MF, miniature concurrente, modes 1/2/3. Après la fermeture : aucun processus auxiliaire, aucune réservation retenue. Vérifier cache et temporaires après nouvelle ouverture.
- [ ] `powershell.exe -NoProfile -File windows/preview/build.ps1` puis `windows/preview/build/preview_probe.exe --multi` : sortie 0, matrice précédente vérifiée. `python -m pytest -o addopts= -q -rs` avec l’environnement du viewer : zéro échec, consigner les ignorés. Refaire le test DracoConv séparément puis un lot sur copies pendant visualisation ; mesurer pics CPU, engagement, RAM, GPU et disque. Consigner ce qui n’a pas pu être mesuré.
- [ ] Documenter réglages, limites et retour au mode unique. Commit local ciblé. Relecture indépendante du diff et nouvelle validation après corrections. Test Windows réel uniquement après accord pour l’intégration réversible : deux fenêtres Explorer, quatre sélections, attente puis reprise, mesures et rotations indépendantes, contrôle d’intégrité Low et retour arrière. Ne pas qualifier une sonde COM seule de validation Explorer.