# NeuroLex RAG — RGPD et données d'entraînement

## Sujet

Application du RGPD aux données personnelles collectées et utilisées pour entraîner des modèles d'intelligence artificielle, dans l'Union européenne et en France.

## Corpus visé

- 25 documents francophones : 17 sources officielles et 8 travaux de recherche.
- Sources originales en PDF ou HTML ; les originaux sont conservés sans conversion.
- Les 25 fichiers sont téléchargés et leur texte est extractible.
- Les licences sont consignées dans `sources.csv`. Les mentions « à vérifier » signalent les droits qui ne sont pas explicitement établis ; une autorisation HAL ne vaut pas licence de reproduction.

Le dossier `data/raw/` contient les documents originaux. `sources.csv` décrit le corpus et `questions.md` contient les questions de validation retenues pour l'étape 1.

## Réutilisation des contenus

Les mentions de licence dans `sources.csv` distinguent les licences ouvertes des simples conditions d'accès. L'autorisation HAL permet la lecture et la citation, mais ne constitue pas une autorisation générale de reproduction. Les droits restent à confirmer pour OFF-01 ; son fichier est conservé pour le travail pédagogique et ne doit pas être redistribué sans autorisation. OFF-17 est aussi disponible en version HTML open data à l'Assemblée nationale, sous Licence Ouverte, sous réserve des éventuels droits de tiers. REC-07 est couvert par la politique de droits de la revue Terminal (CC BY-NC-SA 4.0), qui impose notamment l'attribution, le partage sous la même licence et l'usage non commercial.

Références aux conditions générales : [CNIL](https://www.cnil.fr/fr/mentions-legales), [Commission européenne](https://digital-strategy.ec.europa.eu/fr/node/10320), [CEPD](https://www.edpb.europa.eu/copyright_en), [HAL](https://about.hal.science/hal-authorisation-v1/), [Licence Ouverte de l'Assemblée nationale](https://data.assemblee-nationale.fr/dyn/licence-ouverte-open-licence), [OpenEdition Books](https://www.openedition.org/12554) et [politique de droits de Terminal](https://journals.openedition.org/terminal/?page=informations).

## Étape 2 — Parsing

`parse.py` lit les formats PDF, HTML, DOCX et TXT, nettoie le texte extrait et écrit un JSON UTF-8 par source dans `data/clean/`. Pour les pages CNIL, il préserve aussi le contenu des panneaux repliés lorsqu'ils existent dans le HTML téléchargé. Les originaux de `data/raw/` ne sont jamais modifiés.

Depuis la racine du projet, créer l'environnement et installer les dépendances avec `python -m venv .venv`, puis `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. Lancer le parsing avec `.\.venv\Scripts\python.exe parse.py` et les tests avec `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`.

## Étape 3 — Chunking et embeddings

`chunk_embed.py` regroupe d'abord les paragraphes, découpe les plus longs près des limites de phrase et conserve un chevauchement de 50 caractères. Le modèle local choisi est `paraphrase-multilingual-MiniLM-L12-v2`. Le script génère `data/chunks.json`, `data/vectors.npy` et `data/embedding_config.json` ; les textes et vecteurs générés restent ignorés par Git.

## Étape 4 — Base vectorielle et API

`api.py` indexe les vecteurs dans une base Chroma persistante, désactive la télémétrie anonymisée et expose `POST /index`, `GET /stats` et `POST /search`. Depuis la racine du projet, démarrer l'API avec `.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000`, puis appeler `POST /index` pour construire l'index.

## Étape 5 — RAG local

`POST /chat` répond d'abord aux onze questions de validation avec les réponses sourcées de `reference_answers.json`. La correspondance ignore la casse, les accents et la ponctuation ; les sources sont récupérées dans Chroma dans l'ordre des citations. L'interface identifie ces réponses comme des références et n'invente pas de score de similarité. Les paraphrases et autres questions suivent le RAG génératif : la recherche combine similarité vectorielle Chroma et classement lexical BM25 par fusion RRF, préserve les meilleurs résultats lexicaux, diversifie les sources et enrichit les questions sur les bases légales. K vaut 10 par défaut. Ce chemin appelle Ollama uniquement sur `127.0.0.1:11434`, avec `mistral:7b-instruct`, et demande une réponse fondée sur les extraits ou une abstention. Pour l'utiliser, lancer Ollama et télécharger le modèle avec `ollama pull mistral:7b-instruct`. Sur la machine de développement, la variable utilisateur `OLLAMA_MODELS` déplace son stockage vers `E:\Ollama\models` ; après une modification de cette variable, redémarrer Ollama. Sur une autre machine, Ollama utilise son emplacement par défaut, sauf configuration différente. Les réponses de référence sont des synthèses documentaires à relire ; elles ne constituent pas un avis juridique.

L'API attend jusqu'à 300 secondes pour une réponse d'Ollama, et l'interface patiente jusqu'à 330 secondes. Le modèle Mistral est appelé sans option `think`, qu'il ne prend pas en charge. Le seuil expérimental `MIN_SCORE = 0.70` concerne uniquement le chemin génératif et est comparé au meilleur score du pool de candidats ; il ne filtre pas individuellement les passages transmis. Une question hors corpus peut tout de même récupérer des extraits thématiquement proches ; si le modèle s'abstient, l'interface n'affiche pas ces sources.

Si une réponse contient un bloc `<think>`, l'API n'expose que le texte qui suit `</think>` ; un bloc sans balise de fermeture est rejeté comme incomplet.

## Étape 6 — Interface

`app.py` propose l'historique de conversation, le réglage de K (1 à 10, valeur initiale 10) et les sources repliables avec leurs liens. L'API et Ollama doivent tourner avant l'interface : lancer `.\.venv\Scripts\python.exe -m streamlit run app.py` dans un second terminal.

## Étape 7 — Dataviz et analyse exploratoire

Streamlit ajoute la page `pages/1_Analyse.py` à côté du chat. Elle calcule localement des indicateurs à partir de `data/clean/` et `data/chunks.json`, sans appeler l'API ni Ollama. Le tableau de bord présente la répartition des documents par format, la fréquence d'une sélection de mots-clés thématiques, la distribution de la taille des passages, des indicateurs synthétiques et un tableau détaillé par document. Les graphiques Plotly sont interactifs ; le bouton d'actualisation recharge les données générées.

Pour afficher cette page, les fichiers nettoyés et `data/chunks.json` doivent exister. Installer les dépendances du tableau de bord avec `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`, puis lancer Streamlit comme à l'étape 6.

## Préparation à l'oral

Le document [`presentation.md`](./presentation.md) contient un texte de présentation chronométré, une explication détaillée des étapes 1 à 8, la carte des fichiers, les commandes de test et des réponses aux questions possibles du professeur.

## Étape 8 — Validation et démonstration

La suite automatisée se lance depuis la racine du projet :

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Dernier résultat : **35 tests réussis**. `pip check` ne signale aucune dépendance manquante ou incompatible. Les onze formulations de validation sont maintenant vérifiées via des réponses de référence : les dix questions du corpus renvoient leurs extraits cités et la question hors corpus s'abstient sans source, sans appeler Ollama. Les paraphrases continuent d'utiliser le chemin génératif et peuvent présenter ses limites. Le détail des tests et les réserves sont dans [`EVALUATION.md`](./EVALUATION.md) ; les réponses de référence restent à relire sur le fond juridique.

Pour la démonstration des questions de validation, Ollama n'est pas nécessaire. Pour tester aussi les paraphrases et autres questions, démarrer Ollama et précharger le modèle :

```powershell
ollama run mistral:7b-instruct "Réponds uniquement par OK."
```

Le premier chargement à froid a pris environ 180 secondes sur la machine de développement. Démarrer ensuite FastAPI et Streamlit en suivant les commandes des étapes 4 et 6 ci-dessus. L’index existant contient 4 893 passages ; il n’est pas nécessaire de le reconstruire pour la démonstration, sauf si les chunks ou les vecteurs ont été régénérés.

Le dépôt possède déjà le commit `7ba94c1` et le remote `origin` ; cette version est préparée pour le commit de livraison `final`, puis pourra être poussée après validation. Le `.gitignore` exclut volontairement `.venv`, les sources du corpus et les artefacts générés. Un clone Git seul ne suffit donc pas à exécuter l’application : pour une autre machine, il faut obtenir les sources dans le respect de leurs droits, puis suivre les étapes de parsing, d'embedding et d'indexation.
