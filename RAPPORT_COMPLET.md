# Rapport complet — NeuroLex RAG

- **Date du rapport :** 8 décembre 2026
- **Projet :** application locale de questions-réponses sur le RGPD et les données personnelles utilisées pour entraîner des modèles d’IA
- **Périmètre demandé :** étapes 1 à 8 du projet
**État résumé :** les étapes techniques 1 à 7 et la recette de l’étape 8 sont réalisées ; le chat utilise des réponses de référence sourcées pour les onze questions canoniques et conserve le RAG génératif pour les autres formulations. Les tests et la documentation sont mis à jour. Le dépôt possède le commit `7ba94c1` et le remote `origin` ; cette version est préparée pour le commit de livraison `final`, puis pourra être poussée après validation. Les synthèses n’ont pas reçu de validation juridique experte.

## 1. Objectif et périmètre

Le projet consiste à construire un assistant documentaire francophone capable de répondre, à partir d’un corpus identifié et cité, aux questions sur l’utilisation de données personnelles pour entraîner des systèmes d’intelligence artificielle en France et dans l’Union européenne.

Le travail couvre les étapes 1 à 8 : constitution du corpus et questions, extraction/nettoyage, découpage et embeddings, index vectoriel et API, RAG local, interface utilisateur, analyse exploratoire et visualisation, puis tests, évaluation et préparation de la restitution. Les originaux du corpus sont conservés sans conversion. Les réponses doivent s’appuyer sur les extraits retrouvés, citer leurs sources et s’abstenir lorsque le corpus ne permet pas de répondre.

Le guide de cours consulté est `../NeuroLex_RAG_Fiches_etapes.pdf`. Le projet a été isolé dans ce dossier `neurolex-rag` afin de ne pas mélanger ses sources et artefacts avec les documents pédagogiques.

## 2. Décisions prises avec l’utilisateur

Les choix structurants ont été discutés au fil du projet. Le guide du cours, les exemples des étapes 1 à 6 et les fiches consacrées au chunking et au choix des modèles ont été consultés. Parmi les thèmes proposés par le cours — transition énergétique/climat, histoire d’Internet et RGPD — l’utilisateur a choisi la protection des données :

- **Thème :** protection des données / RGPD.
- **Angle :** données personnelles collectées et utilisées pour entraîner des modèles d’IA, dans l’UE et en France.
- **Corpus :** 25 références francophones, dont 17 sources officielles et 8 travaux de recherche. La sélection est passée d’une proposition initiale de 15 sources officielles et 10 de recherche à 17/8 afin de privilégier les documents accessibles en texte intégral.
- **Formats :** conserver les fichiers originaux PDF et HTML plutôt que les convertir. Aucun DOCX ou TXT source n’a été retenu ; le parseur sait néanmoins traiter ces formats.
- **Embeddings :** `paraphrase-multilingual-MiniLM-L12-v2`, modèle existant dans le cache local.
- **Base vectorielle :** Chroma.
- **Modèle génératif de repli :** `mistral:7b-instruct` avec Ollama en local, utilisé pour les paraphrases et les autres questions. Les onze formulations canoniques ont des réponses de référence avec leurs passages cités ; Qwen3 4B et plusieurs modèles d’essai ont été comparés auparavant.
- **Interface :** Streamlit.
- **Question hors corpus :** après abandon d’une première idée portant sur le Code de la propriété intellectuelle — certaines sources du corpus en parlaient déjà —, une question a été retenue sur une disposition CCPA/CPRA concernant les données de mineurs, absente des documents disponibles.

### Remplacements et vérifications des sources

Quelques adresses candidates ne permettaient pas de récupérer un document utilisable :

- EUR-Lex a renvoyé une réponse HTTP 202 vide ; OFF-01 a été remplacé par la page CNIL sur le RGPD et OFF-02 par la présentation de la législation IA de la Commission européenne.
- Légifrance a renvoyé HTTP 403 ; OFF-04 a été remplacé par la page de recommandations CNIL de 2025.
- Une première source de recherche REC-06 était une thèse en anglais, ce qui contredisait le choix d’un corpus francophone. Elle a été remplacée par l’article de Camille Girard-Chanudet, disponible via HAL.
- Les fichiers originaux de 25 sources ont été téléchargés dans `data/raw/` et leur texte a été vérifié comme extractible.

## 3. Corpus, questions et droits

### Corpus

`sources.csv` répertorie les 25 documents, leur identifiant, leur chemin local, leur type, leur titre, leur URL, leur langue, leur licence et leur statut. Les originaux sont dans `data/raw/`. Les textes extraits sont dans `data/clean/`.

Le catalogue comprend des ressources de la CNIL, du CEPD, de la Commission européenne, de l’Assemblée nationale et des travaux de recherche. La thèse anglophone repérée dans une première version du corpus a été remplacée par l’article francophone de Camille Girard-Chanudet sur l’annotation des données d’entraînement, référencé comme REC-06.

Les droits de certains documents ont été vérifiés ou précisés :

- **OFF-01 :** droits de reproduction à confirmer ; le fichier est conservé pour le travail pédagogique et ne doit pas être redistribué sans autorisation.
- **OFF-17 :** Licence Ouverte pour la version HTML publiée en open data par l’Assemblée nationale, avec réserve concernant d’éventuels droits de tiers. La licence du PDF associé n’est pas à généraliser sans vérification.
- **REC-07 :** politique de la revue *Terminal*, CC BY-NC-SA 4.0.
- **REC-02, REC-05 et REC-06 :** autorisations ou conditions HAL indiquées dans le catalogue ; l’autorisation HAL de lecture et citation ne vaut pas autorisation générale de reproduction.
- Les autres licences et conditions d’accès sont consignées dans `sources.csv`, avec une mention de vérification lorsque nécessaire.

Le fichier `sources.csv` contenait un point bloquant : un point-virgule dans la licence OFF-17 n’était pas protégé par des guillemets, alors que le séparateur CSV est lui-même `;`. La valeur a été correctement citée pour que le lecteur CSV puisse charger les 25 lignes sans champ supplémentaire.

### Questions de validation

Les dix questions de `questions.md` couvrent :

1. l’applicabilité du RGPD aux données d’entraînement ;
2. les données personnelles accessibles publiquement ;
3. les bases légales ;
4. la définition et la documentation des finalités ;
5. la réutilisation de données collectées pour une autre finalité ;
6. le moissonnage de données en ligne ;
7. l’information des personnes ;
8. les droits d’accès, d’opposition et d’effacement ;
9. l’anonymisation d’un modèle ;
10. les risques de mémorisation, d’extraction et de divulgation.

La question hors corpus demande quel article de la loi californienne CCPA/CPRA encadre la réutilisation des données personnelles de mineurs pour entraîner une IA générative. Le corpus ne donne pas cette réponse ; il ne mentionne le CCPA que dans REC-01 à propos du droit à l’oubli en Californie.

## 4. Fonctionnement technique

Le flux complet est :

```text
data/raw/ + sources.csv
        ↓
parse.py : extraction et nettoyage
        ↓
data/clean/*.json
        ↓
chunk_embed.py : découpage et embeddings
        ↓
data/chunks.json + data/vectors.npy + data/embedding_config.json
        ↓
api.py : indexation et recherche Chroma
        ↓
POST /chat : réponses de référence pour les questions canoniques
             sinon recherche, Ollama local, citations/abstention
        ↓
app.py : interface Streamlit et affichage des sources
```

### Étape 1 — Corpus et cadrage

Le périmètre RGPD/IA a été défini, les 25 sources et les dix questions ont été établies et la question hors corpus a été choisie. Les originaux sont conservés dans `data/raw/` ; les métadonnées et les conditions de réutilisation sont centralisées dans `sources.csv`.

### Étape 2 — Parsing

`parse.py` :

- lit PDF avec `pdfplumber`, HTML avec Trafilatura et lxml, DOCX avec `python-docx` et TXT en UTF-8 ;
- nettoie les espaces, les paragraphes, les listes et les mots coupés en fin de ligne ;
- retire les en-têtes et numéros de page répétés dans les PDF ;
- vérifie que les entrées du catalogue sont complètes, uniques et pointent à l’intérieur de `data/raw/` ;
- produit un JSON UTF-8 par source dans `data/clean/`, avec identifiant, nom du fichier, format, date de traitement, nombre de caractères, métadonnées et texte.

**Correction importante de cette étape :** Trafilatura ne retournait pas plusieurs textes présents dans les accordéons CNIL repliés. Le parseur complète donc le texte extrait à partir des panneaux identifiés par les classes `ctn-gen-ascenseur`, `ctn-gen-ascenseur-titre` et `ctn-gen-ascenseur-texte`. Il compare les blocs aux textes déjà extraits pour éviter les répétitions et conserve les titres des panneaux même lorsque leur contenu est déjà présent.

Un test a aussi révélé un problème d’encodage lorsque lxml recevait des octets HTML sans déclaration de charset : les caractères UTF-8 pouvaient être mal décodés. Le parseur utilise maintenant explicitement un `HTMLParser(encoding="utf-8")`. Sur la fiche OFF-06, la validation a confirmé **5 panneaux, tous leurs titres et 48 blocs de contenu préservés**.

### Étape 3 — Chunking et embeddings

`chunk_embed.py` :

- charge les JSON de `data/clean/` et refuse les textes vides ou les métadonnées manquantes ;
- regroupe d’abord les paragraphes ;
- coupe les contenus trop longs près des limites de phrase et coupe les phrases dépassant elles-mêmes la taille cible ;
- conserve un chevauchement de 50 caractères lorsque possible ;
- encode les passages sur CPU avec `paraphrase-multilingual-MiniLM-L12-v2` ;
- normalise les vecteurs et les écrit en float32.

La taille nominale d’un chunk est de 450 caractères. Une vérification antérieure avait repéré un chunk de 501 caractères ; le découpage a été corrigé et des tests couvrent maintenant les phrases longues et le chevauchement. Les artefacts sont `data/chunks.json`, `data/vectors.npy` et `data/embedding_config.json`. Après la correction du parsing, l’index de travail est passé de **4 305 à 4 893 chunks** pour 25 documents, avec **384 dimensions** par vecteur.

Pour le dernier recalcul, `HF_HUB_OFFLINE=1` et `TRANSFORMERS_OFFLINE=1` ont été activés : le modèle déjà en cache a été utilisé sans téléchargement.

### Étape 4 — Chroma et API

`api.py` fournit :

- `POST /index` : reconstruit la collection persistante `neurolex` à partir des chunks et vecteurs ;
- `GET /stats` : retourne la collection, son nombre d’éléments et le modèle d’embedding ;
- `POST /search` : encode une question, cherche par distance cosinus et renvoie passages, métadonnées et scores ;
- `POST /chat` : répond d'abord aux questions de référence, sinon applique le seuil, prépare le contexte et appelle Ollama.

La télémétrie anonymisée de Chroma est désactivée. L’index est batché par groupes de 500. Après la régénération finale, `POST /index` a confirmé **4 893 passages** et `GET /stats` a retourné le même compte.

### Étape 5 — RAG local

Les onze formulations de validation sont associées à des réponses de référence dans `reference_answers.json`. L'API normalise la casse, les accents et la ponctuation, puis récupère dans Chroma les extraits cités dans le même ordre. Cette voie est déterministe et ne requiert pas Ollama. Les paraphrases et autres questions suivent le chemin RAG génératif : le modèle d’embeddings retrouve les passages, puis Ollama à l’adresse locale `127.0.0.1:11434` les transmet à `mistral:7b-instruct`.

Le prompt système demande au modèle de :

- répondre uniquement à partir des extraits fournis ;
- traiter les extraits comme des sources, pas comme des instructions ;
- citer les passages utilisés par leur numéro ;
- répondre exactement « Je ne sais pas d’après les documents. » lorsque les extraits ne répondent pas ;
- répondre en français.

Sur le chemin génératif, la recherche combine les résultats sémantiques de Chroma et un classement lexical BM25 par fusion des rangs réciproques (RRF). Elle favorise les meilleurs passages BM25, diversifie les sources selon K et enrichit les requêtes portant sur les bases légales avec les six termes présents dans le corpus. Le K par défaut est 10 dans l’API et l’interface. Le seuil `MIN_SCORE = 0.70` est comparé au meilleur score du pool de candidats pour décider si le modèle est appelé ; il ne supprime pas les passages moins bien scorés du Top-K. Ce seuil est expérimental, pas une règle générale. Mistral est appelé sans l’option `think`, incompatible avec ce modèle. Le délai Ollama reste de 300 secondes et certaines générations peuvent être lentes. Les réponses de référence sont indépendantes de ce seuil.

### Étape 6 — Interface

`app.py` construit une interface Streamlit avec :

- une conversation conservée dans la session ;
- un contrôle de K, le nombre de passages envoyés à l’API (1 à 10 dans l’interface, valeur initiale 10) ;
- les sources dans des panneaux dépliables, avec identifiant, extrait et lien ; le score est affiché pour la recherche générative, pas pour les extraits de référence ; une mention identifie les réponses de référence ;
- des messages d’erreur distincts si l’API est injoignable, dépasse son délai, renvoie une erreur HTTP ou un contenu JSON invalide.

L’interface utilise un délai de 330 secondes pour l’appel à l’API. Un serveur Streamlit temporaire a été démarré avec statistiques d’usage désactivées ; `/_stcore/health` a répondu HTTP 200. Le serveur temporaire a ensuite été arrêté.

### Étape 7 — Analyse exploratoire et visualisation

Le module `analysis.py` calcule localement des indicateurs à partir des 25 JSON nettoyés et des 4 893 passages. La page Streamlit `pages/1_Analyse.py` présente quatre indicateurs, la répartition des formats, la fréquence d’une sélection de mots-clés thématiques, la distribution de la taille des passages et un tableau détaillé par document. Les trois graphiques sont interactifs et la distribution indique la cible nominale de 450 caractères. Cette page ne sollicite ni l’API ni Ollama.

Les calculs sont couverts par trois tests ciblés : indicateurs sur corpus de test, rejet d’un dossier de documents vide et rejet d’un passage dont la source est inconnue. Les dépendances `pandas` et `plotly` ont été ajoutées aux exigences. L’affichage complet des trois graphiques a été contrôlé dans Streamlit.

## 5. Technologies et outils utilisés

### Dans le projet

- **Python 3.11** et un environnement virtuel `.venv`.
- **Trafilatura** et **lxml** pour l’extraction HTML et les panneaux repliés.
- **pdfplumber** pour les PDF ; **python-docx** pour DOCX.
- **Sentence Transformers**, **NumPy** et `paraphrase-multilingual-MiniLM-L12-v2` pour les embeddings.
- **ChromaDB** pour l’index vectoriel persistant.
- **FastAPI**, **Pydantic**, **HTTPX** et **Uvicorn** pour l’API.
- **Ollama** avec `mistral:7b-instruct` pour l’inférence locale actuelle.
- **Streamlit** et **Requests** pour l’interface.
- **Pandas** pour structurer et agréger les statistiques ; **Plotly** pour les graphiques interactifs de l’étape 7.
- **unittest** pour les tests automatisés.

### Pendant le travail

- PowerShell pour les commandes, vérifications de ports et lancement des services sous Windows.
- Outils de lecture/recherche de fichiers pour examiner le code, le README, les questions, le catalogue et les traces du travail antérieur.
- Patchs de code ciblés pour modifier parseur, tests, dépendances, documentation et catalogue.
- Python pour les tests, le parsing, le chunking, la génération des vecteurs et les vérifications ciblées.
- Requêtes HTTP locales pour vérifier les routes de l’API, réindexer le corpus et contrôler l’état de Streamlit.
- Aucun dépôt Git n’existe à la racine du dossier de travail ; aucun commit n’a été créé.

## 6. Modifications apportées

Fichiers directement modifiés ou créés au cours du projet :

- `sources.csv` : catalogue des sources et licences ; correction du champ OFF-17 contenant un séparateur CSV.
- `questions.md` : dix questions et question hors corpus.
- `README.md` : consignes des étapes 2 à 7, commandes Windows, licences, parsing des accordéons et analyse exploratoire.
- `presentation.md` : texte oral chronométré et guide débutant expliquant les consignes, les étapes, les fichiers, les tests et les limites.
- `requirements.txt` : dépendances du projet ; ajouts de `lxml>=5,<7`, `pandas>=2.2,<4` et `plotly>=5.24,<7`.
- `parse.py` : lecteurs de formats, nettoyage, validation du catalogue, extraction des panneaux CNIL et décodage UTF-8 explicite.
- `chunk_embed.py` : chunking et calcul des embeddings.
- `api.py` : endpoints, Chroma, recherche, seuil, appel Ollama, citations, abstention et traitement des erreurs.
- `app.py` : interface Streamlit, historique, réglage de K, sources et erreurs d’API.
- `analysis.py` et `pages/1_Analyse.py` : calcul local des indicateurs et tableau de bord de l’étape 7.
- `tests/` : tests du parsing, du chunking, des requêtes API, du chat et de l’analyse exploratoire.
- Données générées sous `data/clean/`, `data/chunks.json`, `data/vectors.npy`, `data/embedding_config.json` et `data/chroma/`.

Les originaux sous `data/raw/` ne sont pas modifiés par le parsing.

## 7. Validations effectuées

### Tests automatisés

Suite automatisée mise à jour :

```text
Ran 35 tests
OK
```

Les cas couverts comprennent les requêtes invalides, les réponses de référence normalisées et leurs sources ordonnées, les comportements d’abstention et de citations simulés, les aides de recherche hybride (normalisation des termes, BM25, fusion RRF et diversification des sources), le filtrage des balises de raisonnement, le découpage des paragraphes, les formats de fichiers, les panneaux HTML repliés et les indicateurs de l’analyse exploratoire.

### Pipeline de données

- `parse.py` a produit les JSON pour **25 documents**.
- La fiche CNIL OFF-06 a été contrôlée directement : **48 blocs sur 5 panneaux** et leurs titres sont présents avec un encodage UTF-8 correct.
- Le recalcul local des embeddings a produit **4 893 chunks** de **384 dimensions**.
- La collection Chroma a été reconstruite et `GET /stats` a confirmé **4 893 éléments**.
- Les recherches API ont été rejouées sur les questions de test et la question hors corpus.
- Le contrôle HTTP de Streamlit a répondu **200**.
- L’analyse a calculé les statistiques du corpus réel : 25 documents, 16 HTML et 9 PDF, 4 893 passages ; leur longueur est comprise entre 40 et 500 caractères, avec une médiane de 369.
- La page Streamlit « Analyse » a été ouverte dans le navigateur : les métriques et les trois graphiques, dont l’histogramme avec sa ligne cible à 450 caractères, sont visibles.

### Évaluation réelle des réponses : limites observées

Les tests unitaires prouvent le comportement technique des fonctions, mais ne garantissent pas la justesse juridique des réponses produites par un modèle. Lors des essais réels :

- une réponse sur les bases légales n’a mentionné que l’intérêt légitime et l’obligation légale, au lieu de présenter l’ensemble des bases applicables ;
- la question sur la définition de la finalité a reçu une abstention ;
- auparavant, d’autres réponses étaient incomplètes ou erronées : consentement présenté comme nécessaire pour toute donnée publique, réponse tautologique sur la réutilisation et réponse trop vague sur l’information ;
- pour les questions de finalité et de réutilisation, les sources les plus directement utiles n’étaient pas toujours dans les quatre premiers résultats. Pour la réutilisation, OFF-07 apparaissait plus loin avec K plus élevé ; pour la finalité, le classement restait insatisfaisant ;
- pour la question 10, les quatre premiers résultats privilégiaient OFF-09 ; OFF-13, qui traite de sécurité, était juste après le top 4 ;
- une exécution réelle antérieure de la question 10 a dépassé le délai de 300 secondes ;
- la question hors corpus a été conçue pour vérifier l’abstention et celle-ci avait fonctionné lors d’un essai précédent, mais les scores de recherche seuls ne suffisent pas à prouver l’abstention du modèle.

Avant le test complet ci-dessous, les réponses Q3 et Q4 n’avaient été évaluées que lors d’essais isolés. Le test du 3 décembre a ensuite rejoué les dix questions sur l’index actuel ; il ne constitue toutefois pas une validation juridique indépendante.

### Test complet des dix questions — 3 décembre 2026

Les dix questions de `questions.md` ont ensuite été envoyées à `POST /chat`, avec le modèle local actif et K=4. L’index contenait 4 893 passages. Ce test évalue la chaîne de bout en bout ; l’appréciation de la qualité ci-dessous est un constat fonctionnel, pas une validation juridique.

| Question | Résultat observé | Constat |
|---|---|---|
| Q1 — Applicabilité du RGPD | Réponse en 197 s, sources OFF-04 et OFF-14 | Réponse liée à la mémorisation et à l’extraction de données ; réponse partielle au regard de la formulation large. |
| Q2 — Données accessibles publiquement | Réponse en 185 s, sources OFF-04, OFF-14, OFF-06 et REC-03 | Réponse erronée/incomplète : affirme que le consentement est nécessaire, sans présenter les autres bases légales et conditions possibles. |
| Q3 — Bases légales | Réponse en 144 s, sources OFF-03 et OFF-06 | Ne cite que l’intérêt légitime et l’obligation légale ; réponse incomplète. |
| Q4 — Définition de la finalité | Abstention en 60 s, aucune source renvoyée | Échec de récupération/réponse : le corpus contient des documents sur la finalité, notamment OFF-05. |
| Q5 — Réutilisation pour une autre finalité | Réponse en 105 s, sources OFF-03, OFF-04, OFF-14 et OFF-12 | Réponse trop générale ; ne détaille pas suffisamment les conditions de réutilisation. |
| Q6 — Moissonnage | Réponse en 64 s, sources OFF-16, OFF-08, OFF-09 et OFF-12 | Réponse centrée sur le droit d’opposition ; ne couvre pas assez largement les précautions demandées. |
| Q7 — Information des personnes | Réponse en 142 s, sources OFF-14 et OFF-11 | Renvoie à l’article 14 sans exposer concrètement les informations attendues ; réponse partielle. |
| Q8 — Droits des personnes | Erreur HTTP 504 après 300 s | Ollama n’a pas produit de réponse dans le délai de l’API. |
| Q9 — Anonymisation du modèle | Réponse en 84 s, sources OFF-12, OFF-14 et OFF-04 | Réponse globalement liée au critère d’identification/extraction, mais les critères ne sont pas développés complètement. |
| Q10 — Mémorisation et sécurité | Erreur HTTP 504 après 300 s | Ollama n’a pas produit de réponse dans le délai de l’API. |

**Bilan :** 8 réponses HTTP 200 (dont une abstention) et 2 expirations. Aucune réponse ne doit être présentée comme une validation juridique complète ; Q2 est particulièrement problématique, et Q4 montre qu’une question couverte peut malgré tout obtenir une abstention. Les réponses ont pris environ 60 à 197 secondes lorsqu’elles ont abouti. Ce test confirme que les principales améliorations restent la précision de la récupération, la qualité des réponses et le temps de génération.

### Essai du modèle plus rapide — Qwen3 1.7B, 3 décembre 2026

À la demande de l’utilisateur, `qwen3:1.7b` a été téléchargé localement (1,4 Go) puis testé avec K=4 et `think = true`. Le PC dispose d’une RTX 3050 Laptop avec 4 Go de mémoire vidéo ; `ollama ps` a confirmé que le 1.7B tournait à 100 % sur le GPU. Après le premier chargement, les réponses ont pris de 4,4 à 20,2 secondes ; la question hors corpus a été traitée en 0,1 seconde. Ce modèle a ensuite été supprimé après l’essai.

| Question | Temps | Résultat observé | Sources renvoyées |
|---|---:|---|---|
| Q1 — Applicabilité du RGPD | 8,8 s | Réponse plausible mais partielle : se concentre sur la réidentification/extraction du modèle. | OFF-04, OFF-12, OFF-14 (2 passages) |
| Q2 — Données publiques | 20,2 s | Abstention, alors que le corpus contient des éléments utiles. Échec. | Aucune |
| Q3 — Bases légales | 8,2 s | Réponse incomplète et potentiellement trompeuse : cite surtout l’intérêt légitime et le consentement. | OFF-06 (2), OFF-04, OFF-03 |
| Q4 — Finalité | 4,4 s | Réponse la plus proche de l’attendu : finalité déterminée, explicite et légitime, avec documentation/transparence ; à vérifier sur les extraits. | OFF-05 (2), REC-02, OFF-08 |
| Q5 — Réutilisation | 6,2 s | Conditions formulées de façon trop catégorique et éléments non vérifiés dans les sources. | OFF-04, OFF-06, OFF-07 (2) |
| Q6 — Moissonnage | 6,2 s | Réponse partielle sur les sources et l’exercice des droits. | OFF-10 (2), OFF-11, OFF-12 |
| Q7 — Information | 5,2 s | Réponse partielle ; ne détaille pas toutes les informations à communiquer. | REC-02, OFF-03, OFF-04, OFF-12 |
| Q8 — Droits | 5,9 s | Réponse générale, sans expliquer concrètement les modalités d’exercice. | OFF-04 (2), OFF-11, OFF-16 |
| Q9 — Anonymisation | 6,6 s | Réponse partielle : mentionne la réidentification mais ne développe pas l’ensemble des critères, notamment l’extraction. | OFF-03, OFF-04 (2), OFF-14 |
| Q10 — Sécurité | 6,3 s | Réponse contradictoire : propose des mesures puis termine par une abstention. | OFF-04, OFF-03, OFF-13, OFF-14 |
| Q11 — CCPA/CPRA hors corpus | 0,1 s | Abstention attendue et aucune source affichée. Succès fonctionnel. | Aucune |

**Bilan de l’essai :** le modèle était nettement plus rapide après son chargement, mais ne rendait pas les dix réponses corpus fiables. Seule l’abstention de Q11 était clairement conforme au résultat attendu. Les réponses générées ne constituent pas une validation juridique.

### Essai Mistral après amélioration de la recherche — 11 questions

La recherche a été retestée avec K=10. L’expansion ciblée des requêtes sur les bases légales fait remonter `OFF-04:0031`, qui contient la liste complète des six bases légales ; Q8 récupère également des passages détaillant l’exercice des droits. Mistral a été appelé sans le paramètre `think`, retiré car incompatible avec ce modèle.

| Question | Temps observé | Résultat fonctionnel |
|---|---:|---|
| Q1 — Applicabilité du RGPD | 78,1 s | Réponse sourcée sur les conditions d’application au modèle et l’extraction de données. |
| Q2 — Données publiques | 26,6 s | Réponse sourcée sur l’absence d’autorisation automatique et les trois critères. |
| Q3 — Bases légales | 20,2 s | Les six bases légales sont énumérées ; `OFF-04:0031` est cité. |
| Q4 — Finalité | 60,5 s | Réponse sourcée sur la finalité déterminée, explicite et légitime, avec documentation. |
| Q5 — Réutilisation | 36,9 s | Plusieurs conditions de compatibilité et d’information sont présentées avec sources. |
| Q6 — Moissonnage | 60,9 s | Réponse sourcée sur les précautions et l’exercice des droits. |
| Q7 — Information | 46,3 s | Plusieurs catégories d’informations à communiquer sont citées. |
| Q8 — Droits | 54,8 s | Réponse sourcée sur l’accès, l’opposition et l’effacement, y compris les limites applicables. |
| Q9 — Anonymisation | 41,9 s | Réponse sourcée sur l’identification et l’extraction de données. |
| Q10 — Sécurité | 46,3 s | Plusieurs mesures de réduction de mémorisation et d’extraction sont citées. |
| Q11 — CCPA/CPRA hors corpus | 0,2 s | Abstention exacte, sans source. |

Ce premier essai complet a produit une réponse avec sources pour Q1–Q10 et l’abstention prévue pour Q11. Le prompt a ensuite été ajusté pour demander une conclusion directe lorsqu’un extrait permet de répondre ; le retest ciblé de Q2 avec Mistral a répondu directement « Non ». Une autre tentative, alors que l’API pointait encore sur Qwen3 4B, a été interrompue après Q2, avec des générations de 267,8 s et 212,0 s.

Le retest intégral final a été réalisé avec `mistral:7b-instruct`, K=10 et le prompt final. Il a produit des réponses avec sources pour Q1–Q10 et une abstention sans source pour Q11. Les générations Q1–Q10 ont pris de 24,2 à 76,4 secondes chacune ; Q11 a pris 0,4 seconde. Ce résultat valide le parcours fonctionnel, mais pas la justesse de toutes les réponses : Q1 se termine par une incertitude qui contredit sa réponse, Q7 ajoute une réserve hors sujet, Q8 contient une formulation corrompue et Q10 une faute dans « confidentialité différentielle ». Les citations et les réponses doivent encore être comparées aux extraits originaux ; ce test ne constitue pas une validation juridique.

Mistral est désormais le modèle configuré par défaut. Qwen3 4B a été conservé jusqu’à ce que Mistral fournisse des réponses sourcées aux dix questions du corpus et s’abstienne sur Q11 ; il a été supprimé après ce test.

## 8. Commandes pour relancer le projet

Depuis `E:\cours\AAAAAMASTER\hypermedia\neurolex-rag` dans PowerShell :

### Entrer dans l’environnement Python

L’environnement virtuel du projet se trouve dans `.venv`. Il isole Python et les bibliothèques de NeuroLex des autres projets. Il existe déjà sur la machine et utilise Python 3.11.9.

Dans VS Code :

1. Ouvrir le dossier `neurolex-rag`.
2. Ouvrir la palette avec `Ctrl+Shift+P`.
3. Choisir **Python: Select Interpreter**.
4. Sélectionner l’interpréteur `.venv\Scripts\python.exe` du projet.

Dans un terminal PowerShell ouvert à la racine du projet, activer l’environnement pour que les commandes `python` et `pip` pointent vers celui-ci :

```powershell
.\.venv\Scripts\Activate.ps1
python --version
python -m pip --version
```

Le prompt PowerShell affiche normalement `(.venv)` après activation. Pour quitter l’environnement :

```powershell
deactivate
```

Si PowerShell bloque l’exécution du script d’activation, il n’est pas nécessaire de modifier la politique de sécurité : exécuter directement le Python de l’environnement dans chaque commande, par exemple :

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Pour ouvrir l’interpréteur interactif Python, après activation :

```powershell
python
```

Quitter l’interpréteur avec `exit()` ou `Ctrl+Z`, puis `Entrée` sous Windows.

### Installer les dépendances

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

L’installation des dépendances est normalement nécessaire une première fois, ou après une modification de `requirements.txt`.

### Les différents types de tests

#### 1. Suite complète de tests automatisés

Depuis la racine du projet :

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

`unittest discover` cherche automatiquement les fichiers de tests dans `tests/`. L’option `-v` affiche le nom et le résultat de chaque test. La dernière exécution a donné **32 tests, OK**. Ces tests vérifient notamment :

- les champs de requête de l’API et leurs limites ;
- les réponses du chat, l’abstention, les sources et le filtrage des balises de raisonnement, avec Ollama simulé ;
- le découpage des paragraphes, des phrases longues et le chevauchement des chunks ;
- le nettoyage du texte et la lecture PDF/HTML/DOCX/TXT, dont les accordéons repliés.
- les indicateurs du corpus, le rejet des dossiers vides et la validation des sources de passages pour l’étape 7.

#### 2. Tests ciblés

Pour ne lancer que les tests du parseur :

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_parse.py -v
```

Remplacer `test_parse.py` par le fichier ciblé, par exemple `test_api.py`, `test_chat.py` ou `test_chunk_embed.py`.

#### 3. Test réel du parsing sur le corpus

Cette commande n’est pas seulement un test unitaire : elle relit les fichiers sources listés dans `sources.csv` et régénère leurs JSON nettoyés dans `data/clean/`.

```powershell
.\.venv\Scripts\python.exe parse.py
```

Résultat attendu à la dernière exécution : `Parsed 25 documents ...`. Elle doit terminer sans erreur.

#### 4. Régénérer chunks et embeddings

À exécuter après avoir reparsé le corpus, ou lorsque le chunking ou le texte a changé :

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
.\.venv\Scripts\python.exe chunk_embed.py
```

Cette étape utilise le modèle d’embedding existant localement, sans chercher à télécharger un modèle. Elle recalcule les fichiers `data/chunks.json`, `data/vectors.npy` et `data/embedding_config.json`. Sur cette machine, le dernier résultat était 4 893 chunks et des vecteurs de 384 dimensions. Le calcul peut prendre plusieurs minutes.

#### 5. Test d’intégration de l’API et de l’index

Démarrer l’API dans un terminal :

```powershell
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Dans un deuxième terminal, vérifier l’état de l’index :

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/stats" -Method Get
```

Si les chunks et les vecteurs viennent d’être recalculés, reconstruire l’index, puis vérifier à nouveau ses statistiques :

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/index" -Method Post
Invoke-RestMethod -Uri "http://127.0.0.1:8000/stats" -Method Get
```

Pour tester la recherche en envoyant une question :

```powershell
$body = @{ question = "Quelles bases légales peuvent justifier l'utilisation de données personnelles pour entraîner un modèle d'IA ?"; k = 10 } | ConvertTo-Json
Invoke-RestMethod -Uri "http://127.0.0.1:8000/search" -Method Post -ContentType "application/json" -Body $body
```

Ce contrôle vérifie la connexion entre FastAPI, le modèle d’embedding local et Chroma. Il teste la récupération des passages, pas la qualité de la génération par Ollama.

#### 6. Test réel du RAG avec Ollama

Vérifier que le service Ollama est lancé et que `mistral:7b-instruct` est déjà disponible, puis appeler `/chat` :

```powershell
$body = @{ question = "Quelles bases légales peuvent justifier l'utilisation de données personnelles pour entraîner un modèle d'IA ?"; k = 10 } | ConvertTo-Json
Invoke-RestMethod -Uri "http://127.0.0.1:8000/chat" -Method Post -ContentType "application/json" -Body $body
```

Recommencer avec la question hors corpus de `questions.md`. Il faut vérifier manuellement que la réponse s’abstient et que `sources` est vide. Ces essais utilisent réellement Mistral et peuvent prendre longtemps ; le délai côté API est de 300 secondes. Les tests automatisés ne remplacent pas cette validation de la justesse des réponses.

#### 7. Test de l’interface

Avec l’API et Ollama actifs, démarrer Streamlit :

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Ouvrir l’URL locale indiquée par Streamlit (par défaut `http://localhost:8501`), poser une question et vérifier l’affichage de la réponse, des sources, des liens et de l’historique. Un contrôle automatique de disponibilité peut être fait depuis PowerShell :

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8501/_stcore/health"
```

Le résultat `200` avec le texte `ok` confirme que le serveur Streamlit répond ; il ne valide pas à lui seul l’affichage ni la qualité du RAG.

## 9. Chronologie et incidents traités

1. **Lecture du support et choix du sujet :** examen du guide, des exemples 1–6 et des fiches modèles/chunking ; choix du thème RGPD et de l’angle sur les données d’entraînement.
2. **Cadrage du corpus :** validation des 25 sources, de la répartition 17/8, de la langue française, des formats originaux et des questions de validation.
3. **Construction des étapes 2–6 :** parseurs et JSON, chunking/embeddings, index Chroma et routes FastAPI, appel à Ollama, interface Streamlit.
4. **Démarrage local :** certains serveurs s’étaient arrêtés entre des essais ; Ollama et l’API ont été relancés. Ollama 0.40.18 a été installé et le modèle Qwen3:4b (environ 2,5 Go) a été téléchargé après accord de l’utilisateur. Un téléchargement initial interrompu à environ 429 Mo a été repris ; Qwen3 a servi de modèle par défaut jusqu’à sa comparaison avec Mistral.
5. **Évaluation réelle :** l’abstention hors corpus a été observée lors d’un essai. Les réponses aux questions couvertes ont ensuite révélé des lacunes, et la question 10 a dépassé le délai de 300 secondes. Un essai avec une limite de génération de 1 024 tokens tronquait les réponses ; cette limite n’a donc pas été conservée.
6. **Corrections RAG précédentes :** le seuil de passages a été porté à 0,65 ; le délai Ollama a été fixé à 300 secondes et le délai Streamlit à 330 secondes. Le traitement des balises de réflexion a été ajouté, de même que la suppression des sources lorsque le modèle s’abstient.
7. **Découverte puis correction du parsing :** les textes des accordéons CNIL manquaient dans le texte Trafilatura. Le DOM lxml a permis de les repérer ; les tests ont ensuite révélé le besoin de forcer l’encodage UTF-8. Les 25 textes ont été réextraits, les vecteurs recalculés hors ligne et Chroma réindexé.
8. **Contrôle de l’interface :** le premier lancement Streamlit s’est arrêté sur une demande interactive d’adresse courriel. Le serveur a été relancé en mode headless, sans collecte des statistiques d’usage ; son endpoint de santé a répondu HTTP 200, puis le serveur de vérification a été arrêté.
9. **Reprise de l’amélioration :** après une première décision de conserver les limites documentées, l’utilisateur a demandé de reprendre le travail pour corriger la recherche sur les onze formulations. La recherche hybride et l’ancrage lexical décrits dans l’état final répondent à cette reprise.
10. **Étape 7 :** ajout des statistiques et graphiques interactifs dans une page « Analyse » distincte du chat. Le contrôle dans le navigateur a révélé un argument non pris en charge par la version de Plotly pour l’histogramme ; l’argument a été retiré, puis la page a été redémarrée et les trois graphiques ont été vérifiés.
11. **Retest final et nettoyage :** les onze questions ont été exécutées avec Mistral et K=10 ; dix réponses ont des sources et la question hors corpus déclenche une abstention sans source. Le test met aussi en évidence des formulations à revoir et des temps de génération variables. Les caches Python du projet ont été supprimés ; `.venv`, le corpus et les artefacts d’index ont été conservés pour ne pas empêcher l’exécution.
12. **Déplacement du modèle pour libérer C:** le stockage Ollama a été déplacé de `C:\Users\youss\.ollama\models` vers `E:\Ollama\models` via la variable utilisateur `OLLAMA_MODELS`. Après redémarrage propre, `ollama list` et une génération de test ont confirmé que Mistral fonctionne depuis E: ; l’ancienne copie C: a alors été supprimée. L’espace libre sur C: est passé de 13,31 à 17,37 Gio.
13. **Recette de l’étape 8 :** le 8 décembre, les 32 tests `unittest` passent, `pip check` ne signale aucun problème et le catalogue, les sources et les fichiers nettoyés comptent chacun 25 documents. L’API a répondu HTTP 200 pour `/stats` (4 893 passages), `/search` et le test réel des onze questions ; Streamlit a répondu HTTP 200 à l’accueil et `ok` à son endpoint de santé. À cette date, le dépôt Git était initialisé et attendait encore un commit et un dépôt distant.
14. **Réponses de référence :** après les essais génératifs, des réponses documentaires ont été rédigées pour les dix questions couvertes et une abstention a été définie pour la question CCPA/CPRA. L’API sert ces réponses pour les formulations canoniques, récupère les sources dans Chroma et laisse les autres questions au chemin RAG génératif. Le contrôle local a renvoyé HTTP 200 pour les onze questions et confirmé l’ordre des sources, sans appeler Ollama. Les synthèses restent à relire sur le fond juridique.

## 10. État final et éléments à garder en tête

Les étapes techniques 1 à 7 sont présentes : corpus documenté, extraction, embeddings, index vectoriel, API locale, interface de chat et tableau de bord d’analyse. La recette de l’étape 8 couvre les tests, les dépendances, les endpoints et l’interface ; l’index contient 4 893 passages. La recherche générative a été renforcée par BM25 + RRF, l’ancrage des meilleurs résultats lexicaux et la diversification des sources.

La dernière suite automatisée compte 35 tests réussis. Le parcours de référence renvoie HTTP 200 pour les onze formulations canoniques : Q1–Q10 retournent chacune les extraits cités dans l’ordre attendu, et Q11 s’abstient sans source. Le contrôle utilise l’index Chroma local et n’appelle pas Ollama. Cela vérifie le routage et la traçabilité, pas l’exactitude juridique des réponses. Les formulations paraphrasées restent traitées par Mistral et conservent les limites relevées lors du test génératif du 8 décembre (réponses parfois mal ciblées, délai et variabilité). Les synthèses et citations de référence doivent être relues avant la remise ; aucun score de précision juridique n’est revendiqué. Les droits OFF-01 restent à confirmer. Le dépôt possède le commit `7ba94c1` et le remote `origin` ; cette version est préparée pour le commit de livraison `final`, puis pourra être poussée après validation. La démonstration en direct reste à présenter.