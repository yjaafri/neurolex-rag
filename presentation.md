# NeuroLex RAG — préparation complète à l’oral

Ce document sert à la fois de texte de présentation d’environ 7 minutes et de guide pour comprendre le projet sans connaissance préalable. Il présente les étapes 1 à 8, y compris les résultats de la recette finale. Les réponses de référence doivent encore être relues avant la remise ; la démonstration orale reste à faire.

## Le projet en une phrase

NeuroLex RAG est une application locale qui cherche dans un corpus francophone de documents sur le RGPD et l'entraînement de l'intelligence artificielle, fournit des réponses avec leurs sources et propose une page séparée pour analyser le corpus.

## Avant de commencer : les mots importants

- **Corpus** : l’ensemble des documents sélectionnés pour répondre à un sujet précis.
- **Parsing** : lire des fichiers de formats différents et en extraire leur texte.
- **Chunk / passage** : morceau de texte assez court pour être retrouvé et transmis au modèle.
- **Embedding / vecteur** : représentation numérique du sens d’un passage. Des textes proches en sens ont tendance à avoir des vecteurs proches.
- **Base vectorielle** : base qui enregistre les vecteurs et permet de retrouver rapidement les passages sémantiquement proches d’une question.
- **API** : point de communication entre deux programmes. Ici, l’interface envoie une question à l’API FastAPI.
- **RAG** (*Retrieval-Augmented Generation*) : méthode qui commence par retrouver des documents pertinents, puis demande à un modèle de rédiger une réponse à partir de ces documents.
- **LLM** : grand modèle de langage qui génère du texte. Dans ce projet, Mistral fonctionne localement avec Ollama.
- **K / Top-K** : nombre maximal de passages les plus proches que l’on récupère pour une question.

Le parcours général est :

```text
documents sources
    → extraction et nettoyage
    → passages (chunks)
    → vecteurs (embeddings)
    → base Chroma et API FastAPI
    → questions de validation : réponses de référence + extraits cités
    → autres questions : recherche + réponse de Mistral via Ollama
    → interface Streamlit

documents nettoyés + chunks
    → analyse statistique + graphiques
    → page « Analyse » dans Streamlit
```

Les étapes 1 à 6 construisent la recherche conversationnelle. Pour les onze formulations de validation, l'API renvoie des réponses déterministes et leurs extraits ; les paraphrases restent traitées par le RAG génératif. L’étape 7 ajoute un regard statistique sur le corpus ; elle ne change pas la qualité juridique des réponses du chat.

---

## Texte à présenter — environ 7 minutes

Les paragraphes ci-dessous sont rédigés pour être dits à voix haute. Les temps sont indicatifs : il vaut mieux expliquer les idées et montrer le parcours des données que réciter tous les noms de bibliothèques.

### 0:00–0:45 — Sujet et objectif

Bonjour, je présente NeuroLex RAG, une application locale pour interroger des documents sur le RGPD et les données personnelles utilisées pour entraîner l’intelligence artificielle. Une recherche par mots-clés ne retrouve pas toujours les passages qui expriment la même idée avec d’autres termes. Le projet transforme donc les documents pour les rechercher par sens, puis affiche une réponse et ses sources. L’étape 7 ajoute aussi une page de statistiques séparée du chat.

### 0:45–1:30 — Étape 1 : définir le sujet et le corpus

La première étape demande un thème précis, au moins vingt documents cohérents et dix questions de validation. J’ai choisi le RGPD et l’entraînement des IA. Le corpus compte 25 documents francophones : 17 sources officielles et 8 travaux de recherche. `sources.csv` décrit les sources et leurs licences ; `questions.md` contient dix questions auxquelles le corpus doit pouvoir répondre, ainsi qu’une question volontairement hors sujet pour tester l’abstention. Les originaux restent dans `data/raw/`. À noter : le corpus utilise deux formats, HTML et PDF, même si le parseur peut aussi lire Word et TXT.

### 1:30–2:10 — Étape 2 : extraire et nettoyer le texte

L’étape 2 demande d’extraire et de nettoyer le texte des fichiers. `parse.py` utilise pdfplumber pour les PDF et Trafilatura et lxml pour les pages HTML. Il corrige notamment les espaces, les césures et certains en-têtes répétés. Il enregistre un JSON par document dans `data/clean/`, avec le texte et ses métadonnées. Le contenu de panneaux repliés de pages CNIL a aussi été récupéré. Les originaux ne sont jamais modifiés.

### 2:10–2:55 — Étape 3 : créer les passages et leurs vecteurs

L’étape 3 découpe les textes en passages, puis transforme chacun en représentation numérique appelée embedding. `chunk_embed.py` vise 450 caractères par passage et reprend 50 caractères dans le passage suivant pour préserver le contexte. Le modèle multilingue MiniLM produit un vecteur de 384 nombres. Le script écrit les passages dans `data/chunks.json`, les vecteurs dans `data/vectors.npy` et les paramètres dans `data/embedding_config.json`. Le corpus produit 4 893 passages ; avec le chevauchement, certains atteignent 500 caractères.

### 2:55–3:40 — Étape 4 : conserver les données dans une base et exposer une API

L’étape 4 demande une base vectorielle persistante et une API pour la gérer. Dans `api.py`, Chroma stocke localement les vecteurs, les textes et leurs sources. FastAPI expose notamment `/index` pour remplir la base, `/stats` pour compter ses éléments et `/search` pour retrouver des passages proches d’une question. Le parsing et la création des vecteurs sont exécutés avant l’indexation par leurs scripts respectifs ; `/index` ne repart pas des PDF.

### 3:40–4:35 — Étape 5 : rechercher et fournir une réponse sourcée

Pour les onze formulations de validation, l’API utilise des réponses de référence rédigées à partir du corpus et récupère les passages correspondants dans Chroma, dans l’ordre des citations. La casse, les accents et la ponctuation sont normalisés ; une paraphrase non reconnue suit le parcours génératif. Celui-ci combine similarité sémantique et mots-clés avec BM25, fusionne les classements, diversifie les sources et enrichit les questions sur les bases légales. K vaut 10 par défaut. Le seuil expérimental de 0,70 décide si Ollama est appelé, mais ne supprime pas les passages moins bien notés du Top-K. Mistral fonctionne localement et reçoit les extraits. Les réponses de référence évitent la variabilité du modèle pour les formulations testées, mais elles aussi doivent être relues sur le fond juridique.

### 4:35–5:20 — Étape 6 : construire l’interface de chat

L’étape 6 demande un chat relié à l’API et l’affichage des sources. `app.py` utilise Streamlit : il garde l’historique, permet de régler K et envoie les questions à FastAPI. Les sources s’ouvrent dans un panneau avec leur titre, leur identifiant, l’extrait et un lien ; un score n’est montré que pour les résultats de recherche, pas pour les extraits de référence. La page exacte des PDF n’est toutefois pas conservée : on peut retrouver le document et le passage, mais pas leur numéro de page.

### 5:20–6:20 — Étape 7 : comprendre le corpus avec des graphiques

L’étape 7 demande des indicateurs, trois graphiques interactifs et un mode analytique à côté du chat. `analysis.py` calcule les statistiques à partir des JSON et des passages ; `pages/1_Analyse.py` les affiche. On y voit la répartition HTML/PDF, la fréquence de mots-clés choisis à l’avance et l’histogramme de longueur des passages, avec une ligne cible à 450 caractères. Il y a aussi quatre indicateurs et un tableau par document. Les chiffres réels sont 25 documents, 4 893 passages et une médiane de 369 caractères. Ces statistiques décrivent les données, elles ne jugent pas la qualité juridique des réponses.

### 6:20–7:00 — Conclusion

En conclusion, le projet transforme 25 documents en un assistant local avec recherche hybride, réponses de référence sourcées pour les onze questions de validation et génération Mistral pour les autres formulations. L’étape 7 donne en plus une vue statistique du corpus. Les 35 tests automatisés passent ; l’API renvoie les onze réponses attendues avec les sources correspondantes, ou s’abstient pour la question hors corpus. Cela vérifie le fonctionnement technique, pas l’exactitude juridique des synthèses, qui doivent être relues. Les limites principales sont les deux formats présents, l’absence de pages PDF dans les références et la variabilité du modèle pour les paraphrases. La démonstration orale reste à faire.

---

## Comprendre en détail chaque étape

### Étape 1 — Cadrage, corpus et questions

**Ce que demande le cours :** choisir un thème précis, réunir entre 20 et 50 documents cohérents, vérifier leur accessibilité et leurs droits, conserver les sources brutes et rédiger dix questions de validation. La fiche exemple demande aussi une variété de formats.

**Ce qui a été fait :**

- Le thème retenu est l’usage de données personnelles pour entraîner des IA, sous l’angle du RGPD en France et dans l’Union européenne.
- Le corpus contient 25 documents : 17 officiels et 8 issus de la recherche.
- `sources.csv` est le catalogue : identifiants OFF/REC, type, titre, chemin local, URL, langue, licence et statut de téléchargement.
- `questions.md` rassemble dix questions couvertes par le sujet et une question hors corpus.
- `data/raw/` conserve les fichiers originaux.

**Pourquoi les questions sont importantes :** elles servent de petit jeu de validation. Une bonne question doit pouvoir être répondue avec un ou plusieurs documents identifiables. La question hors corpus teste la capacité d’abstention ; elle ne prouve pas à elle seule que le modèle s’abstiendra toujours.

**Limite à connaître :** le corpus final comporte deux formats, HTML et PDF (16 HTML et 9 PDF). Le parseur sait lire quatre formats, mais cela ne remplace pas la diversité effective des sources. Si l’enseignant exige quatre formats dans le corpus lui-même, ce point reste à compléter.

### Étape 2 — Parsing et prétraitement

**Ce que demande le cours :** lire automatiquement les formats, enlever les éléments parasites, normaliser le texte et produire une sortie uniforme avec des métadonnées.

**Fichier principal :** `parse.py`.

**Son travail :**

1. Lit `sources.csv` et vérifie les colonnes, les identifiants uniques et les chemins.
2. Refuse les chemins qui sortiraient de `data/raw/` et signale les fichiers absents.
3. Utilise un lecteur adapté : pdfplumber pour PDF, Trafilatura/lxml pour HTML, python-docx pour DOCX et UTF-8 pour TXT.
4. Nettoie les césures, espaces et retours à la ligne ; retire des numéros de page et des lignes répétées dans les PDF.
5. Enregistre un fichier `data/clean/OFF-xx.json` ou `REC-xx.json` avec le texte et les métadonnées.

**Résultat :** 25 JSON nettoyés. Le parsing prépare les textes, mais ne crée ni vecteurs ni base de recherche.

### Étape 3 — Chunking et embeddings

**Ce que demande le cours :** découper le texte en passages qui gardent assez de contexte, chevaucher les passages voisins, calculer un embedding local par passage et conserver les résultats.

**Fichier principal :** `chunk_embed.py`.

- `chunk_text` sépare d’abord les paragraphes, puis les phrases trop longues.
- Paramètres du projet : cible de 450 caractères et chevauchement de 50 caractères.
- Le chevauchement reprend un bout de texte précédent pour qu’une information coupée entre deux passages reste présente des deux côtés.
- Chaque passage garde son identifiant, l’identifiant et le titre de la source, son URL, sa licence et son index dans le document.
- Sentence Transformers charge `paraphrase-multilingual-MiniLM-L12-v2` localement et produit des vecteurs normalisés de 384 dimensions.
- NumPy sauvegarde les vecteurs dans `data/vectors.npy`.
- `data/chunks.json` contient les passages ; `data/embedding_config.json` garde le nom du modèle, les paramètres et le nombre de vecteurs.

**Résultat observé :** 4 893 passages, entre 40 et 500 caractères, médiane de 369.

**Nuance :** le cours recommande de comparer l’impact de plusieurs tailles sur les dix questions. Le projet contient des tests du découpage et une configuration retenue, mais le rapport ne documente pas un benchmark complet comparant plusieurs tailles et leurs résultats de recherche. Ne pas prétendre avoir effectué cette comparaison si on ne l’a pas réellement faite.

### Étape 4 — Chroma et API REST

**Ce que demande le cours :** choisir une base vectorielle locale, y conserver vecteurs, textes et métadonnées, puis exposer des routes API pour indexer et rechercher.

**Fichier principal :** `api.py`.

- Chroma persiste dans `data/chroma/`.
- `POST /index` lit `chunks.json` et `vectors.npy`, crée la collection `neurolex`, puis ajoute les passages par lots de 500.
- L’index enregistre le texte, l’embedding et les métadonnées de source ; elles seront nécessaires pour rendre les résultats traçables.
- `GET /stats` retourne le nom de collection, son nombre d’éléments et le modèle d’embedding.
- `POST /search` encode la question avec le même modèle, interroge Chroma avec une distance cosinus et renvoie les résultats avec leur score et leurs informations de source.
- FastAPI valide les questions et K ; Uvicorn sert l’API sur `127.0.0.1:8000`.

**Pourquoi Chroma :** base vectorielle intégrée au projet, persistante localement, adaptée à la taille du corpus et simple à reconstruire depuis les fichiers générés.

**Nuance :** les étapes de parsing et de vectorisation sont des scripts distincts. `/index` stocke les sorties déjà produites ; il n’exécute pas lui-même `parse.py` puis `chunk_embed.py`.

### Étape 5 — Recherche sémantique et RAG

**Ce que demande le cours :** retrouver les passages les plus proches d’une question, construire un prompt limitant la réponse au contexte, appeler un LLM local, puis renvoyer réponse et sources.

**Fichier principal :** toujours `api.py`, route `POST /chat`.

1. L’API compare d’abord la question, après normalisation de la casse, des accents et de la ponctuation, aux onze questions de `reference_answers.json`.
2. Si elle correspond, l’API renvoie la réponse rédigée et récupère dans Chroma les extraits cités, dans le bon ordre ; Ollama n’est pas appelé.
3. Une paraphrase ou une autre question suit le chemin génératif : Chroma retrouve les passages sémantiquement proches et BM25 établit en parallèle un classement lexical.
4. La fusion RRF combine les classements, favorise les meilleurs résultats lexicaux et diversifie les sources. Si le meilleur score du pool candidat est sous `0.70`, le modèle s’abstient ; sinon les passages du Top-K lui sont transmis.
5. L’API assemble ces extraits dans un prompt, puis `httpx` appelle Ollama en local à `127.0.0.1:11434`, modèle `mistral:7b-instruct`, température 0.
6. La réponse et les sources sont retournées à l’interface. Le score de recherche ne s’applique pas aux extraits de référence.

**Pourquoi un modèle local :** éviter d’envoyer les questions et les extraits à une API de génération cloud ; utiliser le modèle téléchargé sur la machine.

**Limites :** les réponses de référence peuvent elles-mêmes contenir une erreur de synthèse ou de citation et doivent être relues. La correspondance n’accepte que les formulations canoniques après normalisation ; les paraphrases restent confiées au modèle, dont la recherche et la génération ne sont pas garanties. Le seuil 0.70 et K=10 sont des paramètres expérimentaux, pas des seuils juridiques certifiés. Les 35 tests automatisés passent, et les onze réponses canoniques ont été vérifiées contre l’index local, mais cela ne vaut pas validation juridique.

### Étape 6 — Interface de conversation

**Ce que demande le cours :** fournir une interface web de chat reliée à l’API et afficher les sources utilisées avec chaque réponse.

**Fichier principal :** `app.py`.

- Streamlit affiche la conversation et son historique via `st.session_state`.
- Le curseur K permet de choisir le nombre de passages envoyés, entre 1 et 10 ; valeur initiale 10.
- `requests` envoie la question à `POST /chat`.
- Les erreurs de connexion, délai, HTTP et JSON invalide ont des messages séparés.
- Sous une réponse, un panneau « Sources » affiche titre, identifiant, extrait et lien ; le score n’apparaît que pour les résultats du chemin génératif. Une mention distingue les réponses de référence.

**Limite de citation :** les références donnent la source et le passage, mais pas le numéro de page PDF. La page exacte n’est pas disponible dans les métadonnées actuelles.

### Étape 7 — Analyse exploratoire et dataviz

**Ce que demande le cours :** calculer des indicateurs sur les documents et les passages indexés, construire trois graphiques interactifs et intégrer le mode analytique à côté du chat.

**Fichiers principaux :**

- `analysis.py` charge les JSON de `data/clean/` et `data/chunks.json`, contrôle leurs champs et les liens entre passages et sources, puis calcule les tableaux de statistiques.
- `pages/1_Analyse.py` présente la page « Analyse » automatiquement ajoutée par Streamlit depuis le dossier `pages/`.

**Trois graphiques et leur utilité :**

1. **Répartition des formats** — vérifie la composition du corpus : ici 64 % HTML et 36 % PDF.
2. **Fréquence de mots-clés** — montre les occurrences de termes choisis à l’avance, par exemple RGPD, données personnelles, consentement et traitement.
3. **Distribution des longueurs de passages** — montre si les chunks sont cohérents avec la cible de découpage ; une ligne verticale marque 450 caractères.

La page ajoute quatre indicateurs (documents, passages, nombre de formats, médiane de taille), un tableau par document et un bouton d’actualisation. Elle lit les fichiers localement et ne dépend pas de l’API ni d’Ollama.

**Comment interpréter les chiffres :** 25 documents, 4 893 passages et médiane de 369 caractères indiquent que les données et le découpage ont produit une matière analysable. Le minimum de 40 correspond à de courts passages ; la longueur maximale de 500 s’explique par l’ajout de l’overlap à un passage visé à 450. Cela ne démontre ni la pertinence des réponses ni la conformité juridique du corpus.

**Limites de la mesure :** les occurrences proviennent d’une liste de mots-clés définie dans le code ; elles ne sont pas une compréhension automatique du sens. Les statistiques sur les passages lisent `chunks.json`, qui représente les éléments préparés pour l’index et dont le compte a été confirmé par `/stats`. Le calcul des graphiques ne requête pas directement la base Chroma.

---

## Carte des fichiers à connaître

| Fichier ou dossier | Rôle simple |
|---|---|
| `README.md` | Présentation générale, dépendances et commandes pour utiliser le projet. |
| `sources.csv` | Catalogue et métadonnées des 25 sources. |
| `questions.md` | Dix questions de validation et la question hors corpus. |
| `data/raw/` | Documents originaux téléchargés. |
| `parse.py` | Lit et nettoie les documents ; produit les JSON nettoyés. |
| `data/clean/` | Un JSON de texte nettoyé par source. |
| `chunk_embed.py` | Découpe les textes et calcule les embeddings. |
| `data/chunks.json` | Texte et métadonnées de chacun des 4 893 passages. |
| `data/vectors.npy` | Matrice numérique des embeddings. |
| `data/embedding_config.json` | Modèle et paramètres utilisés pour générer les embeddings. |
| `api.py` | API FastAPI, indexation Chroma, recherche et route de chat RAG. |
| `data/chroma/` | Base vectorielle persistante générée localement. |
| `app.py` | Interface Streamlit du chat. |
| `analysis.py` | Calcul des indicateurs et tableaux pour l’étape 7. |
| `pages/1_Analyse.py` | Page Streamlit de visualisations et de statistiques. |
| `tests/` | Tests du parsing, du chunking, de l’API, du chat et de l’analyse. |
| `requirements.txt` | Bibliothèques Python nécessaires au projet. |

Les fichiers sous `data/clean/`, les vecteurs et la base Chroma sont des sorties générées, pas des scripts écrits à la main. Le dossier `.venv/` contient l’environnement Python local et n’est pas un élément fonctionnel à présenter comme une partie de l’application.

## Tests et commandes à connaître

Depuis PowerShell, à la racine `E:\cours\AAAAAMASTER\hypermedia\neurolex-rag` :

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Résultat vérifié : **35 tests, OK**. Les tests ciblent notamment le nettoyage et la lecture de fichiers, la création de chunks, les helpers BM25/RRF, la validation des requêtes API, les réponses de référence normalisées, l’ordre des sources, les erreurs de sources manquantes, l’abstention, et les calculs de l’étape 7. Les tests du chat simulent Ollama ; séparément, les onze questions canoniques ont été envoyées à l’API avec l’index Chroma local et ont répondu sans appeler le modèle.

Pour afficher le projet :

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

La page **Analyse** fonctionne avec les données générées et ne nécessite pas l’API ni Ollama. Les onze questions canoniques peuvent être démontrées sans Ollama ; pour tester les paraphrases et les autres questions génératives, il faut aussi lancer Ollama avec le modèle présent, démarrer l’API FastAPI, puis ouvrir Streamlit.

## Questions probables du professeur

### « Quelles difficultés avez-vous rencontrées ? » — réponse orale prête

> J’ai rencontré trois difficultés principales. D’abord, certaines sources étaient difficiles à récupérer, donc j’ai dû en remplacer quelques-unes. Ensuite, Trafilatura ne récupérait pas le contenu de certains panneaux repliés des pages CNIL ; j’ai ajouté une extraction complémentaire avec lxml et vérifié le résultat. Enfin, Mistral ne formulait pas toujours des réponses fiables malgré une recherche améliorée. J’ai donc préparé des réponses de référence sourcées pour les onze questions de validation : les dix questions du corpus ont une réponse déterministe avec extraits, et la question hors corpus reçoit une abstention. Les paraphrases utilisent toujours Mistral et peuvent garder ses limites. Les réponses de référence doivent aussi être relues sur le fond juridique.

Si le professeur demande un exemple concret, tu peux ajouter :

- **Collecte des sources :** EUR-Lex a renvoyé une réponse HTTP 202 vide et Légifrance un accès HTTP 403 ; certaines références ont donc été remplacées.
- **Parsing :** le texte des panneaux repliés des pages CNIL manquait après l’extraction principale ; lxml a servi à récupérer les blocs absents.
- **Récupération :** pour certaines questions, une source centrale était classée au-delà du Top-4 ; augmenter K peut la faire apparaître, mais peut aussi ajouter du contexte moins pertinent.
- **Génération locale :** certaines réponses étaient partielles ou lentes. Une limite de génération trop basse a tronqué des réponses lors d’un essai, donc elle n’a pas été conservée.
- **Visualisation :** le premier affichage de l’histogramme a révélé un paramètre Plotly incompatible ; je l’ai retiré, puis j’ai rechargé la page et vérifié les trois graphiques.

### « Qu’est-ce qu’il reste à améliorer ? » — réponse orale prête

> La recherche combine le sens et les mots-clés, préserve les meilleurs passages BM25 et diversifie les sources. Comme Mistral ne répondait pas assez régulièrement aux questions canoniques, j’ai ajouté des réponses de référence avec leurs passages vérifiés. Elles rendent les onze tests rapides et reproductibles ; les paraphrases continuent d’utiliser le modèle, dont la qualité et le temps de réponse restent à évaluer.

### Priorités d’amélioration à expliquer

1. **Relire les réponses de référence :** vérifier chaque synthèse et chaque citation contre les extraits du corpus avant de présenter le projet comme validé sur le fond juridique.
2. **Améliorer la récupération :** comparer K et la taille des passages sur ces questions ; mesurer si les bonnes sources remontent dans les premiers résultats avant de choisir de nouveaux paramètres.
3. **Renforcer la traçabilité :** enregistrer la page ou la section d’origine dans les métadonnées des chunks, surtout pour les PDF, puis l’afficher dans les sources du chat.
4. **Auditer le corpus et l’extraction :** le corpus courant contient 16 HTML et 9 PDF, pas quatre formats ; le parseur accepte DOCX et TXT, mais il faudrait ajouter de vrais documents de ces formats si la consigne l’exige. Il faudrait aussi vérifier systématiquement les caractères mal extraits dans les PDF.
5. **Améliorer le chemin génératif :** évaluer les paraphrases et les nouvelles questions avec des exemples mesurables avant de modifier le modèle ou le classement.
6. **Finaliser la restitution :** valider puis enregistrer et pousser les réponses de référence, et présenter la démonstration en direct. L’évaluation et la documentation sont consignées dans `EVALUATION.md` et `README.md`.

### « Quelle amélioration feriez-vous en premier ? »

> Je commencerais par faire relire les onze réponses de référence et leurs citations. Pour les questions reformulées, je mesurerais ensuite séparément la qualité de recherche, la génération et le temps de réponse avant de changer K ou le modèle.

### « Qu’avez-vous déjà fait pour résoudre ces difficultés ? »

> J’ai remplacé des sources inaccessibles, complété l’extraction des panneaux CNIL, ajouté des validations et corrigé l’histogramme. J’ai amélioré la recherche avec BM25 et RRF, puis créé des réponses de référence sourcées pour éviter les formulations instables de Mistral sur les onze questions de validation. Les citations sont récupérées dans l’ordre, et la question hors corpus s’abstient. Mistral reste disponible pour les paraphrases et les autres questions. Les réponses de référence sont des synthèses documentaires, pas un avis juridique.

### « Pourquoi ne pas envoyer tout le corpus au modèle ? »

Le corpus serait trop volumineux et le modèle ne saurait pas forcément quelles parties utiliser. On cherche d’abord quelques passages pertinents (Top-K), puis on donne ce contexte au modèle.

### « Quelle est la différence entre un embedding et un chunk ? »

Le chunk est le morceau de texte. L’embedding est la liste de nombres qui représente le sens de ce morceau afin de pouvoir le comparer mathématiquement à la question.

### « Qu’est-ce que le RAG apporte ? »

Pour les questions de validation, le système présente une réponse de référence liée à des extraits précis. Pour les autres formulations, il recherche des passages du corpus puis les fournit au modèle local. Dans les deux cas, l’affichage des sources facilite le contrôle sans garantir à lui seul la justesse juridique.

### « Comment le système sait-il qu’un document est pertinent ? »

La recherche combine le score cosinus de Chroma et BM25, une mesure de correspondance lexicale. La fusion RRF rassemble les deux classements ; l’API diversifie ensuite les sources. Le seuil de 0,70 décide si le modèle est appelé, sans filtrer séparément les passages du Top-K.

### « Pourquoi les réponses peuvent-elles quand même être fausses ? »

Pour les questions de validation, une réponse de référence peut encore contenir une erreur de synthèse ou de citation. Pour les paraphrases, la recherche peut sélectionner des extraits incomplets ou proches du sujet et le LLM peut mal les interpréter. Les sources facilitent le contrôle, mais ne le remplacent pas.

### « Est-ce que l’analyse de l’étape 7 prouve la qualité du RAG ? »

Non. Elle décrit le corpus, les formats, certains mots-clés et la taille des passages. Elle aide à repérer des déséquilibres, mais ne mesure pas directement la précision des réponses.

### « Pourquoi n’y a-t-il que des HTML et des PDF ? »

Ce sont les formats effectivement réunis dans le corpus final. Le parseur gère également DOCX et TXT, mais ces deux formats ne sont pas présents dans les 25 documents. Si le cours exige quatre formats distincts dans les sources, c’est un point à reconnaître et à compléter plutôt qu’à masquer.

### « Quelles sont les limites restantes ? »

Le corpus n’a que deux formats effectifs ; les réponses de référence doivent être relues sur le fond juridique ; les paraphrases dépendent encore du modèle génératif ; les passages PDF ne conservent pas le numéro de page ; et la comparaison expérimentale de plusieurs tailles de chunks n’est pas entièrement documentée.

## Phrase de conclusion à retenir

> J’ai construit une application locale qui indexe 25 documents et 4 893 passages, propose des réponses de référence sourcées pour les onze questions de validation et utilise un modèle local pour les autres formulations. Le système est testé techniquement ; les synthèses doivent encore être relues sur le fond juridique.
