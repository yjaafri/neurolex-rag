# Évaluation finale de NeuroLex RAG

**Date :** 8 décembre 2026

**Configuration :** `mistral:7b-instruct`, Ollama local, K=10, index de 4 893 passages.

## Vérifications techniques

| Vérification | Résultat |
|---|---|
| Tests automatisés `unittest` | 35 réussis |
| Dépendances Python (`pip check`) | Aucune dépendance manquante ou incompatible signalée |
| Sources présentes dans le catalogue et sur disque | 25/25 |
| Documents nettoyés | 25 |
| `GET /stats` | HTTP 200, collection `neurolex`, 4 893 passages |
| `POST /search` | HTTP 200 ; la question sur les bases légales remonte notamment `OFF-04:0031` |
| Interface Streamlit | Page d’accueil HTTP 200 et endpoint de santé `ok` |

## Essai réel des questions

Les onze questions de `questions.md` ont été envoyées à `POST /chat` sur l’API locale avant l’ajout des réponses de référence. La colonne « passages » compte les éléments renvoyés par la recherche ; ce n’est pas une note de justesse.

| Question | Temps | Passages | Observation |
|---|---:|---:|---|
| Q1 — Applicabilité du RGPD | 61,6 s | 10 | Réponse détaillée, puis réserve « Je ne sais pas » qui la contredit partiellement. |
| Q2 — Données accessibles publiquement | 26,8 s | 10 | Réponse directe « Non » et trois critères. |
| Q3 — Bases légales | 19,5 s | 10 | Énumère les six bases légales. |
| Q4 — Finalité du traitement | 40,7 s | 10 | Répond sur la finalité et sa documentation. |
| Q5 — Réutilisation des données | 60,4 s | 10 | Donne des critères de compatibilité et d’information. |
| Q6 — Moissonnage | 59,0 s | 10 | Donne plusieurs précautions attribuées à la CNIL. |
| Q7 — Information des personnes | 38,8 s | 10 | Réponse utile, suivie d’une réserve qui ne correspond pas clairement à la question. |
| Q8 — Exercice des droits | 54,5 s | 10 | Réponse sur les droits, mais une phrase est grammaticalement corrompue. |
| Q9 — Anonymisation | 20,3 s | 10 | Présente les critères d’identification et d’extraction. |
| Q10 — Réduction des risques | 45,3 s | 10 | Présente plusieurs mesures ; contient la faute « différencielle ». |
| Q11 — Question CCPA/CPRA hors corpus | 0,4 s | 0 | Abstention exacte : « Je ne sais pas d’après les documents. » |

Le premier chargement à froid du modèle a pris environ 180 secondes sur cette machine ; les temps du tableau commencent après ce chargement.

## Vérification des réponses de référence

Après l'ajout de `reference_answers.json`, les onze formulations de validation ont été envoyées à `POST /chat` et comparées à leurs réponses attendues. Résultat : **11/11 réponses HTTP 200**, avec les sources Chroma dans l'ordre des citations pour Q1–Q10 et l'abstention sans source pour Q11. Ce parcours n'a pas appelé Ollama. La correspondance normalise la casse, les accents et la ponctuation, mais ne couvre pas les paraphrases ; celles-ci passent toujours par le RAG génératif décrit ci-dessus.

Cette vérification valide le routage, la récupération des extraits cités et l'abstention attendue, pas l'exactitude juridique des synthèses. Les réponses doivent être relues avant une remise ou une présentation.

## Interprétation et limites

Le précédent parcours API → recherche → Ollama répondait aux dix questions du corpus avec des passages, mais présentait des défauts de formulation décrits dans le tableau. Les réponses de référence évitent cette variabilité pour les onze formulations canoniques ; elles ne corrigent pas les réponses du modèle pour les paraphrases et n'ont pas fait l'objet d'une validation juridique experte exhaustive. Aucun score de précision sur 10 n'est revendiqué.

Pour tester les réponses de référence, Ollama n'est pas nécessaire. Pour démontrer aussi le chemin génératif, démarrer Ollama et précharger le modèle :

```powershell
ollama run mistral:7b-instruct "Réponds uniquement par OK."
```

Le dépôt possède déjà le commit `7ba94c1` et le remote `origin` ; cette version est préparée pour le commit de livraison `final`, puis pourra être poussée après validation. Le `.gitignore` exclut volontairement l’environnement Python et les données générées ou sources ; un clone Git seul ne contient donc pas le corpus nécessaire pour exécuter l’application. Les droits des sources doivent être vérifiés avant toute publication.
