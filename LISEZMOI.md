# Accords de guitare — projet APK

## Obtenir l'APK (sans rien installer sur le PC)
1. Créez un dépôt GitHub (gratuit) et envoyez-y **tout le contenu de ce dossier**
   (y compris le dossier caché `.github`).
2. Onglet **Actions** → « Construire l'APK » → **Run workflow**.
3. Après 20 à 40 minutes (le premier build est long), téléchargez l'artefact
   **AccordsGuitare-apk** : il contient le fichier `.apk`.
4. Copiez-le sur le téléphone, ouvrez-le, autorisez « sources inconnues ».

## Alternative : Linux / WSL
    pip install buildozer cython
    buildozer android debug     # APK dans ./bin/

## Si le build échoue sur « pygame »
Dans `buildozer.spec`, essayez `requirements = python3,pygame-ce,android`
(ou l'inverse), selon la version de python-for-android récupérée.

## Version 5.1
- Accords à barré remplacés par des versions simplifiées sans barré (F, Fm, Bb, B, Bm, Cm, Gm, F#m, F7) : nouvelles images et nouveaux sons.
- Page d'accueil : boutons BIBLIOTHÈQUE et FIN (quitter l'appli).
- Pendant le jeu : plus de bouton RÉGLAGES ; FIN ramène à l'accueil.
- Bibliothèque : liste à gauche (lettre + nom français), image et sons à droite ; section « Accords barrés » avec les versions d’origine.
- Boutons : « RETOUR AU MENU » (en jeu et en fin de séquence) et « QUITTER » (page d’accueil).
