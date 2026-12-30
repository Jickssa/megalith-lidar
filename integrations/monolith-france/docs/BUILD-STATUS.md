# État de validation — Monolith International 2.0

## Harmonisation initiale de l'Atlas France

Branche : `feature/monolith-international-next`  
Dernier HEAD de code validé : `96e0587490d1674075f62fb6a12caf725dd4bb11`  
PR : [#2](https://github.com/Jickssa/megalith-lidar/pull/2) — ouverte, brouillon, non fusionnée.

### Changements intégrés

- Interface France organisée en trois espaces : Carte & LiDAR, Liste des candidats, Détails du site.
- Sélection synchronisée entre résultats, marqueurs, tableau et inspecteur.
- Modèle de candidat normalisé avec source, catégorie, nature et état de vérification ; aucun score archéologique français n'est inventé.
- Carnet GeoJSON intégré à l'espace Détails du site.
- Design cartographique clair inspiré du langage visuel de l'Atlas britannique, avec thème sombre mémorisé et mise en page responsive.
- Script Codespaces : installation de `jsonschema` et exécution des tests JavaScript.
- README, changelog et manifeste alignés sur la version 2.0.0.

### Validation GitHub Actions — commit a6b634fe760998a8dc9cf870a8dab10bb5650e60

Les deux déclenchements sont terminés en succès :

| Événement | Run | Résultat |
|---|---:|---|
| Push | [45381106088](https://github.com/Jickssa/megalith-lidar/actions/runs/45381106088) | <span style="color:green">success</span> |
| Pull request #2 | [45381119538](https://github.com/Jickssa/megalith-lidar/actions/runs/45381119538) | <span style="color:green">success</span> |

Les deux exécutions ont validé :
- validation statique du paquet ;
- syntaxe JavaScript ;
- tests de logique Web ;
- compilation syntaxique Python ;
- fixture de régression de l'installateur ;
- compilation Android Debug ;
- présence des routes et ressources Web dans l'APK ;
- intégrité CRC de l'archive APK ;
- contrôle `zipalign` ;
- vérification `apksigner`.

### APK Debug et artefacts

L'APK construite par les deux événements possède le même SHA-256 binaire :

`09303ed07eb77cdcea2576facf983734045f10c1913f7df0c984726c8eaaf972`

Artefact du run Push :
- ID : `14912074868`
- [Télécharger l'artefact](https://github.com/Jickssa/megalith-lidar/actions/runs/45381106088/artifacts/14912074868)
- Taille de l'archive artefact : 19 001 420 octets.
- SHA-256 de l'archive artefact : `bc21fa3d5db769bf0db12f9e3c9201d358c7e810ee27393feb4079f5f2d6f161`.

Artefact du run PR :
- ID : `14914890180`
- [Télécharger l'artefact](https://github.com/Jickssa/megalith-lidar/actions/runs/45381119538/artifacts/14914890180)
- Taille de l'archive artefact : 19 001 422 octets.
- SHA-256 de l'archive artefact : `5748dcc62235572cd82e02248698299798d232d522479965e2eb0df644fc61bc`.

Les SHA-256 des archives artefacts sont différents car les ZIP d'artefacts sont produits par deux exécutions distinctes ; ils ne doivent pas être confondus avec le SHA-256 du fichier APK, identique pour les deux runs.

### Limites non couvertes

- Les modèles, données d'entraînement et moteurs de détection UK restent inchangés ; le rendu cartographique et la présentation de la progression ont évolué. Le shell JavaScript UK/FR n'est pas encore partagé.
- L'agrégation visuelle des marqueurs UK et la suppression du ratio national codé en dur sont livrées. L'origine mathématique complète de l'ancien dépassement de 100 % reste à établir par audit des surfaces et éventuels recouvrements de carrés.
- La zone sombre de la carte France nécessite un diagnostic réel des tuiles et du rendu.
- POI IGN non validé et détection IA France désactivée.
- Tests réseau et emprises de référence LiDAR restent à réaliser.
- Aucun test d'installation/mise à jour sur appareil Android physique, aucune vérification de compatibilité du certificat de signature avec une installation existante ne sont revendiqués.
- `MainActivity.onDestroy()` libère désormais les callbacks de permission et de sélecteur, neutralise le passage de relais des exports asynchrones après destruction, arrête et détruit le WebView. La validation de cette modification repose sur les contrats statiques et le build Android ; aucun test d'appareil physique n'est revendiqué.


## Tranche suivante — agrégation UK et diagnostic des tuiles France

- Le moteur UK conserve ses données, filtres, tables, sélection et inspecteur. Sous le zoom 11, les candidats sont regroupés visuellement par cellule écran ; cliquer un groupe augmente le zoom, puis les marqueurs détaillés historiques réapparaissent au zoom 11. Les groupes sont recalculés après chaque déplacement et changement de zoom. Les objets GeoJSON ne sont ni supprimés ni fusionnés.
- La progression UK présente les carrés terminés et la surface calculée par le producteur (`total_scanned_area_km2`), sans ratio national codé en dur.
- Le profil GB précise que le territoire déclaré est le Royaume-Uni, tandis que la campagne actuellement publiée couvre l'Angleterre.
- Le module France affiche les chargements, tuiles reçues et erreurs des fonds et couches LiDAR. Une réponse HTTP réussie ne prouve pas à elle seule que la tuile contient une donnée LiDAR utile.
- Validation GitHub Actions de cette tranche : en attente.


## Installateur — remplacement transactionnel des assets

- Les arbres runtime `web`, `config` et `docs` sont copiés vers un répertoire de staging situé sur le même système de fichiers que le dépôt hôte.
- Leur remplacement s'effectue par `os.replace()` ; en cas d'exception capturée au cours des échanges, les arbres déjà remplacés sont supprimés et les sauvegardes restaurées.
- Une régression simule l'échec du deuxième renommage et vérifie le rétablissement du contenu antérieur des trois répertoires.


## Validation finale de la tranche — HEAD 1ce620e

Branche : `feature/monolith-international-next`  
PR #2 : ouverte, brouillon, non fusionnée.  
HEAD : `1ce620e14d9a2c9e50c820b12a9e2a8e7475b61d`.

Les workflows push et Pull Request ont réussi sur ce HEAD :

| Événement | Run | Résultat |
|---|---:|---|
| Push | [45535520209](https://github.com/Jickssa/megalith-lidar/actions/runs/45535520209) | success |
| PR #2 | [45535526503](https://github.com/Jickssa/megalith-lidar/actions/runs/45535526503) | success |

Les deux exécutions ont validé le paquet, la syntaxe JavaScript, les tests Web, le test international (groupement UK, emprise GB, script inline UK), la syntaxe Python, le test de rollback de l'installateur, le build Android Debug, les assets APK, l'intégrité ZIP, `zipalign` et `apksigner` (signature v2 vérifiée).

### APK de ce HEAD

Les deux fichiers APK proviennent de builds distincts ; leurs empreintes binaires sont donc rapportées séparément.

| Événement | Artefact | SHA-256 APK | Taille ZIP artefact | Expiration |
|---|---:|---|---:|---|
| Push | [14986982721](https://github.com/Jickssa/megalith-lidar/actions/runs/45535520209/artifacts/14986982721) | `08c8fe178efc371b311653d6f3053220e0d4150c44df05bb1360a1942edae965` | 19 006 598 octets | 2026-12-09 02:49 UTC |
| PR | [14986891901](https://github.com/Jickssa/megalith-lidar/actions/runs/45535526503/artifacts/14986891901) | `18701045a512668f3198ca67cbe2c88b69a0c6c183299b349e9e14831d5d4413` | 19 006 598 octets | 2026-12-09 02:49 UTC |

SHA-256 des archives ZIP d'artefact :
- Push : `cf7a3ecffebeb0bc11bc84925c8db162d64fd764536832730fbcc91b0af6e7e6`.
- PR : `66abb07dbaaca9b00c650772be40abd14230c4d6b5a43ee8bb9cd74dc78bf7a0`.

Les archives et APK sont des builds distincts ; ne pas substituer l'empreinte de l'archive à celle de l'APK.


## Validation finale de la couche Android et du rendu cartographique — HEAD 3248ec2

La tranche inclut aussi le nettoyage du cycle de vie Android et le recalcul des groupes UK après déplacement de la carte.

| Événement | Workflow | Résultat |
|---|---|---|
| Push | [45536266046](https://github.com/Jickssa/megalith-lidar/actions/runs/45536266046) | success |
| PR #2 | [45536272196](https://github.com/Jickssa/megalith-lidar/actions/runs/45536272196) | success |

Les deux workflows valident les tests statiques, les suites JavaScript Web et internationales, le contrat du cycle de vie Android, le test transactionnel de l'installateur, la compilation Kotlin/Gradle, la présence des assets, le contrôle d'intégrité ZIP, `zipalign` et `apksigner` (signature v2 vérifiée).

### Artefacts APK du HEAD 3248ec2

Les builds push et PR ont des empreintes distinctes :

| Événement | Artefact | SHA-256 APK | Taille ZIP artefact | Expiration |
|---|---:|---|---:|---|
| Push | [14986489107](https://github.com/Jickssa/megalith-lidar/actions/runs/45536266046/artifacts/14986489107) | `d196e2c0637e97916d72a481c4de7ffc6c8d51f19233f1484440724d9c18f6a2` | 19 009 377 octets | 2026-12-09 02:55 UTC |
| PR | [14987515465](https://github.com/Jickssa/megalith-lidar/actions/runs/45536272196/artifacts/14987515465) | `73f86fc443b7e5c55839ee627fd8de436cdfa19a448822cc54a4429d91810fbb` | 19 009 377 octets | 2026-12-09 02:55 UTC |

SHA-256 des ZIP d'artefacts :
- Push : `16bd1c23a7d83400dd7e0300844685bbcc8c16ca49b3b2cb947548884fbf6fe9`.
- PR : `eacc078abc4e9cbad7d90524a986b9ccd4487d84db65e5bcf012cd14d2583414`.

Ne pas assimiler les APK issues des deux builds distincts ni confondre l'empreinte du ZIP avec celle de l'APK.


## Contrats de profils territoriaux renforcés

Le schéma et le validateur contrôlent désormais la forme des bornes WGS84 `[ouest, sud, est, nord]`, l'inclusion du centre de carte, l'ordre `minZoom ≤ zoom ≤ maxZoom`, la cohérence de la langue par défaut entre catalogue et profil, les noms pour les langues déclarées et l'unicité des identifiants de sources. Les tests internationaux exercent ces invariants sur FR et GB.


## Validation finale des profils territoriaux — HEAD 96e0587

Les profils France et GB ont été contrôlés sur le nouveau schéma : bornes WGS84 en ordre `[ouest, sud, est, nord]`, centre contenu dans l'emprise, niveaux de zoom ordonnés, langue par défaut cohérente entre catalogue et profil, nom traduit pour chaque langue déclarée et identifiants de sources uniques.

Push : [45536902889](https://github.com/Jickssa/megalith-lidar/actions/runs/45536902889) — success.  
PR #2 : [45536912586](https://github.com/Jickssa/megalith-lidar/actions/runs/45536912586) — success.

Les deux workflows valident les tests internationaux, le paquet, le rollback installateur, la syntaxe JS/Python, la compilation Android, les assets APK, le CRC ZIP, `zipalign` et `apksigner` (signature v2).

| Événement | Artefact | SHA-256 APK | Taille ZIP artefact | Expiration |
|---|---:|---|---:|---|
| Push | [14987695617](https://github.com/Jickssa/megalith-lidar/actions/runs/45536902889/artifacts/14987695617) | `7efa312d329a65fbad5a318ebea0a474224188eadd7ce27e00fac6f809691db9` | 19 010 702 octets | 2026-12-09 03:01 UTC |
| PR | [14987163255](https://github.com/Jickssa/megalith-lidar/actions/runs/45536912586/artifacts/14987163255) | `806879d68e275e47f754a2f690a03fcb74f6ce00f7fdccf58853532f615b78a8` | 19 010 696 octets | 2026-12-09 03:01 UTC |

SHA-256 des ZIP d'artefacts :
- Push : `7f6e025e3b6ca6c5d5ab0e44b8eb8d6d925ad751b28058e1b861f4a2b926b505`.
- PR : `1ecbfd790547e78681c737fcda5228982eefd12e66ef88d8792c3cec85e2b3cf`.

Les APK push et PR sont issues de builds séparés ; leurs empreintes ne sont pas supposées identiques.

## Validation CI — PR #3, run 250 (25 novembre 2026)

Branche de correction : `fix/monolith-international-release-safety`  
Commit de la PR au moment du run : `0f1348e704cb26349295868a61c8623cbc9662ff`  
Merge ref construit par GitHub Actions : `4993c24f19bb94f58da70784729b4aec8c60f049`  
Run : https://github.com/Jickssa/megalith-lidar/actions/runs/45714566991

Les deux jobs du run 250 ont terminé en succès :
- Validation statique France, syntaxe JS/Python, tests web, contrats internationaux et test de régression de l'installateur : succès.
- Compilation Android Debug `assembleDebug` : `BUILD SUCCESSFUL`, 34 tâches exécutées.
- Contrôle des ressources internationales, intégrité ZIP, `zipalign` et `apksigner verify` : succès.

Artefact Debug : https://github.com/Jickssa/megalith-lidar/actions/runs/45714566991/artifacts/15069122341  
ID : `15069122341`  
Taille archive artefact : 19 011 368 octets  
Taille APK : 19 052 391 octets  
SHA-256 APK : `f4282fec8bf80085123a3146557142bd577c738f3a391a21b5b0c124acb68d7c`

Inspection de l'APK téléchargée : CRC ZIP valide ; présence du sélecteur, pages UK/France, profils FR/GB, langues `fr-FR`/`en-GB`, application France, Leaflet, marqueurs et corpus UK (candidats, voies romaines, routes, comtés, enclosures, exports OsmAnd). Le DEX contient la chaîne `/assets/web/atlas-home.html`.

Limites : cette APK est une APK Debug signée par le mécanisme Debug du build, pas une APK Release ; son certificat n'est pas une preuve de continuité avec la clé officielle historique. Aucun test d'installation sur appareil physique, aucun run Release R8, aucune signature officielle, aucun tag et aucune publication n'ont été réalisés.

## Release candidate 3.3.0

Préparation sur la PR #3 : `versionName 3.3.0`, `versionCode 321`, changelog `321.txt`. Le workflow `release.yml` a été converti en déclenchement manuel de build candidat non publiant. Ses vérifications sont en cours de renforcement ; il ne doit pas être considéré comme validé tant qu'un run Release candidate n'a pas réussi.
## Validation Android Debug — PR #3 / run 250

Branche de correction : `fix/monolith-international-release-safety`.
Commit PR : `0f1348e704cb26349295868a61c8623cbc9662ff` ; merge ref du run : `4993c24f19bb94f58da70784729b4aec8c60f049`.
Run : https://github.com/Jickssa/megalith-lidar/actions/runs/45714566991

Les deux jobs sont terminés en succès : validation statique France/international et compilation Android Debug. `assembleDebug` a terminé avec `BUILD SUCCESSFUL` (34 tâches exécutées). Le test APK a contrôlé les routes internationales, les ressources France et l'intégrité ZIP ; `zipalign -c -v 4` et `apksigner verify --verbose` ont réussi.

Artefact Debug : https://github.com/Jickssa/megalith-lidar/actions/runs/45714566991/artifacts/15069122341 (ID `15069122341`).
- APK : 19 052 391 octets.
- SHA-256 APK : `f4282fec8bf80085123a3146557142bd577c738f3a391a21b5b0c124acb68d7c`.
- SHA-256 recalculé après téléchargement : identique.
- Archive ZIP artefact : 19 011 368 octets ; digest GitHub `sha256:8414e38d85602b76718d5dce503541d948f8090a1836f3868deea9846cd8733f` (à ne pas confondre avec le SHA de l'APK).

Inspection indépendante de l'APK : CRC ZIP valide ; sélecteur `atlas-home.html`, pages France/UK, atlas France, profils `FR.json` et `GB.json`, langues FR/EN, Leaflet et marqueurs ; données UK de candidats, romaines, enclosures, routes, comtés et exports OsmAnd ; chaîne du sélecteur présente dans les DEX. Le profil France a `aiDetection: false` ; le profil UK précise une campagne active limitée à l'Angleterre.

Cette APK reste une Debug signée par le mécanisme de build Debug. Le certificat de debug n'est pas la preuve du certificat officiel historique. Pas de test sur appareil physique, pas de build Release validé et pas de publication à ce stade.

## Préparation Release candidat 3.3.0

Version préparée : `versionName 3.3.0`, `versionCode 321`, changelog `321.txt`, tag réservé `v3.3.0`. Le workflow candidat a été corrigé pour installer France avant le build, vérifier les ressources UK/France, valider les routes au bon niveau (HTML/JS pour GB, DEX pour START_URL) et vérifier zipalign. Le run candidat Release doit encore être exécuté depuis un commit contenant ces changements et les corrections de la PR intégrées dans la branche source.
## Validation Android Debug — PR #3 / run 260

Branche : `fix/monolith-international-release-safety`  
Commit validé : `135efda8a856e606cde99fa99b031a67328ad376`  
Run : https://github.com/Jickssa/megalith-lidar/actions/runs/45728033935

Jobs terminés en succès : validation statique, syntaxe du workflow Release par Ruby/Psych, validateurs France, tests JavaScript et contrats internationaux, py_compile, test de régression installateur, compilation Android Debug, contrôle d'assets, zipalign et apksigner.

Artefact Debug : https://github.com/Jickssa/megalith-lidar/actions/runs/45728033935/artifacts/15075352503 (ID `15075352503`).
- APK : 19 054 091 octets.
- SHA-256 APK : `7165081ae7b62e0865eb30b99826f1aa7b488ea3578e5969ca49d87739ac96ff`.
- SHA-256 recalculé après téléchargement : identique.
- ZIP APK testé : CRC valide.
- Ressources requises : 40/40 ; sélecteur FR/GB, profils FR/GB, langues FR/EN, Leaflet, données UK et ressources France.
- Route `atlas-home.html` présente dans les DEX ; profil FR avec `aiDetection: false`.

Attention : il s'agit d'une APK Debug signée par le mécanisme Debug Android, pas de l'APK Release distribuable. Elle ne constitue pas une preuve de signature historique.

## Référence de certificat historique

Le dépôt amont public `GlassOnTin/megalith-lidar` publie une release v3.2.0. Son APK officiel porte le package `uk.megalith.lidar`, versionCode 320 / versionName 3.2.0. L'APK est publiée à `https://github.com/GlassOnTin/megalith-lidar/releases/download/v3.2.0/megalith-lidar-v3.2.0.apk` et GitHub annonce le digest `cf6362d6c5513c08740f2b0f58ac3178f29b11f0584117a2b3bd2911d6bdd3dd`. Le workflow candidate récupère désormais ce binaire public, vérifie son digest et ses métadonnées Android, puis extrait son certificat via `apksigner`. La signature Release v3.3.0 devra correspondre exactement à cette empreinte avant publication.

Le workflow `release.yml` comprend `build-only` (par défaut, unsigned candidate) et `publish` (job distinct exigeant confirmation explicite, quatre secrets présents, HEAD stable, tag libre et certificat historique). Il ne déclenche aucune publication en mode build-only.

Le dernier correctif du contrôle de tag (sémantique `git ls-remote`: code 0 + sortie vide signifie tag absent) est postérieur au run #260 et doit encore être validé par CI.
## Validation CI — PR #3 / run 262

Commit du run : `d2e47e04c9a8279659ac31f88b57fab2c34207fb`  
Run : https://github.com/Jickssa/megalith-lidar/actions/runs/45728327008

Les deux jobs ont terminé en succès : le job statique (dont le parse YAML de `release.yml`) et le build Android Debug (`assembleDebug`, ressources APK, zipalign, apksigner et upload).

Artefact Debug : https://github.com/Jickssa/megalith-lidar/actions/runs/45728327008/artifacts/15075911482 (ID `15075911482`).
- APK : 19 055 023 octets.
- SHA-256 APK : `9814f8440cc18707418d75e0a527c0b05793073e10964dee3e9ce3a2e0c0bfbb`.
- SHA-256 sidecar recopié et vérifié après téléchargement : identique.
- CRC ZIP : valide.
- Ressources contrôlées : 40/40 présentes ; routes FR et GB présentes ; `aiDetection` France reste `false` ; route Android de démarrage présente dans les DEX.

Le commit `135efda8...` a aussi passé run 260 avec succès. La correction la plus récente du test d'absence de tag (`git ls-remote`: statut 0 + sortie vide signifie tag inexistant) est intégrée dans le commit `e0015f8...`, inclus dans `d2e47e04...` et donc couverte par run 262.

## Release candidate 3.3.0 — état

Le workflow `release.yml` a deux modes : `build-only` (défaut, candidate Release non signée, sans tag ni publication) et `publish` (job distinct exigeant `PUBLISH_PUBLIC_RELEASE`, quatre secrets présents, SHA de branche immuable, tag libre, certificat historique).

Le runner télécharge l'APK publique amont `GlassOnTin/megalith-lidar` v3.2.0, vérifie son digest GitHub `cf6362d6c5513c08740f2b0f58ac3178f29b11f0584117a2b3bd2911d6bdd3dd`, le package `uk.megalith.lidar` / code 320 / nom 3.2.0, puis calcule l'empreinte du certificat via `apksigner`. L'APK signée 3.3.0 devra avoir la même empreinte.

Limites : le workflow Release candidate a été déclenché en mode `build-only` et a produit une candidate non signée inspectée ; aucune APK signée 3.3.0, aucun tag `v3.3.0` et aucune GitHub Release n'existent dans le fork. Les secrets n'ont pas été listés avec succès via l'intégration disponible et aucune valeur n'a été consultée. Aucun test physique Android.
## Validation Android Debug — PR #3 / run 263

Commit : `9f9fd09c8e2ac3d7d2e1fec04df77f3fe6a9c935`  
Run : https://github.com/Jickssa/megalith-lidar/actions/runs/45728603246

Jobs terminés en succès : validation statique, syntaxe YAML du workflow Release, validateurs France, tests JS et contrats internationaux, syntaxe Python, test de régression de l'installateur, compilation Android Debug, vérification APK, zipalign, apksigner et upload.

Artefact Debug : https://github.com/Jickssa/megalith-lidar/actions/runs/45728603246/artifacts/15075971894 (ID `15075971894`).
- APK : 19 055 755 octets.
- SHA-256 APK : `8bffe5b982522a9fde083a676c44c583f5caef1338063fe5e6230fbbcd9ce777`.
- SHA-256 sidecar recalculé après téléchargement : identique.
- CRC ZIP valide ; 40/40 ressources présentes ; FR/GB routes présentes ; IA France toujours désactivée ; route de démarrage présente dans les DEX.

Les runs #260, #262 et #263 sont en succès. Le run #263 valide le dernier commit de la PR #3.

## Réconciliation du 30 décembre 2026

- HEAD feature réconcilié : `636fd16e9deffe344ceb28e02b0e7f385cf49743`.
- Fusion explicite de `main` dans la branche feature : effectuée.
- `main` n'est désormais plus en retard sur la feature ; la feature reste 208 commits en avance sur `main`.
- PR #2 : désormais déclarée fusionnable automatiquement.
- PR #6 : ouverte pour les contrôles de sécurité du workflow Release.
- Run build-only réel : https://github.com/Jickssa/megalith-lidar/actions/runs/52761761842
- Run build-only final sur le HEAD réel : https://github.com/Jickssa/megalith-lidar/actions/runs/52763486129
- SHA final validé : `4366ef98755c1dfb5d86d6b6c5871b0ed6e2e59e`
- Résultat : succès du build R8, des contrôles R8, des ressources, de l'intégrité ZIP/APK et de `zipalign`.
- Artefact candidate non signée : `megalith-lidar-release-candidate-v3.3.0`, taille 14 049 949 octets.
- Aucun tag `v3.3.0`, aucune Release publique, aucun artefact signé et aucun test physique Android.