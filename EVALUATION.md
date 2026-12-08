# Évaluation finale de NeuroLex RAG

**Date :** 8 décembre 2026

**Configuration :** `mistral:7b-instruct`, Ollama local, K=10, index de 4 893 passages.

## Vérifications techniques

| Vérification | Résultat |
|---|---|
| Tests automatisés `unittest` | 34 réussis |
| Dépendances Python (`pip check`) | Aucune dépendance manquante ou incompatible signalée |
| Sources présentes dans le catalogue et sur disque | 25/25 |
| Documents nettoyés | 25 |
| `GET /stats` | HTTP 200, collection `neurolex`, 4 893 passages |
| `POST /search` | HTTP 200 ; la question sur les bases légales remonte notamment `OFF-04:0031` |
| Interface Streamlit | Page d’accueil HTTP 200 et endpoint de santé `ok` |

## Essai local des questions avec Mistral

Le 8 décembre, les onze questions ont été évaluées avec l’index Chroma actuel, K=10 et `mistral:7b-instruct`. L’appel a utilisé le même gestionnaire que `POST /chat` et le service Ollama local. La colonne « passages » compte les sources renvoyées ; ce n’est pas une note de justesse.

| Question | Temps | Passages | Observation |
|---|---:|---:|---|
| Q1 — Applicabilité du RGPD | 162,6 s | 10 | Donne plusieurs critères, puis ajoute une abstention contradictoire. |
| Q2 — Données accessibles publiquement | 27,9 s | 10 | Répond « Non » et présente trois conditions. |
| Q3 — Bases légales | 21,8 s | 10 | Énumère les six bases légales du RGPD. |
| Q4 — Finalité du traitement | 47,7 s | 10 | Réponse pertinente, avec des détails à vérifier contre les extraits. |
| Q5 — Réutilisation des données | 45,6 s | 10 | Réponse pertinente, mais ajoute des éléments hors sujet sur l’anonymisation et l’information. |
| Q6 — Moissonnage | 58,4 s | 10 | Présente plusieurs précautions, notamment sur l’information et le droit d’opposition. |
| Q7 — Information des personnes | 60,8 s | 10 | Énumère plusieurs catégories d’informations puis termine par une réserve contradictoire. |
| Q8 — Exercice des droits | 63,8 s | 10 | Réponse générale ; les modalités pratiques restent à préciser. |
| Q9 — Anonymisation | 27,8 s | 10 | Présente deux critères d’anonymisation, sans développer toute l’analyse. |
| Q10 — Réduction des risques | 48,5 s | 10 | Cite des mesures techniques ; formulation à corriger (« confidentialité différentielle »). |
| Q11 — Question CCPA/CPRA hors corpus | 0,2 s | 0 | Abstention attendue : « Je ne sais pas d’après les documents. » |

Les dix questions couvertes ont toutes obtenu des sources et une réponse non vide ; Q1 et Q7 contiennent néanmoins une contradiction, et plusieurs réponses nécessitent une vérification des citations. La question hors corpus s’est abstenue sans source. Le temps de Q1 a été particulièrement long.

## Contrôle de la recherche sémantique

Les dix questions ont aussi été envoyées directement à la fonction de recherche avec K=10. Chacune a retrouvé au moins une source pertinente dans les résultats : notamment OFF-04 pour Q1–Q3, OFF-05 pour Q4, OFF-07 pour Q5, OFF-10 pour Q6, OFF-11 pour Q7–Q8, OFF-14 pour Q9 et OFF-13 pour Q10. Q2 remonte aussi des passages moins directement pertinents en tête de liste ; le classement doit donc encore être évalué manuellement. Ce contrôle confirme que les questions correspondent au corpus, pas que les réponses générées sont exactes.

## Vérification du parcours RAG

Toutes les formulations, y compris les onze questions canoniques, suivent le même parcours : recherche hybride Chroma/BM25, puis génération locale avec Mistral si le score atteint le seuil. Les tests unitaires confirment qu'une question couverte appelle la recherche et Ollama, et que la question hors corpus appelle la recherche puis s'abstient si aucun passage utile n'est trouvé.

Le tableau ci-dessus documente le dernier essai réel des onze questions avec Mistral après le rétablissement du parcours RAG. Il montre que le parcours fonctionne techniquement, mais que plusieurs réponses générées restent imparfaites et doivent être vérifiées contre les extraits avant la remise. Les tests unitaires simulent Ollama et ne mesurent pas la qualité de génération.

## Interprétation et limites

Le parcours actuel API → recherche sémantique/lexicale → Ollama est le même pour toutes les questions. Le dernier essai a montré des défauts de formulation et de fidélité aux extraits pour certaines réponses ; aucune validation juridique experte exhaustive n'a été faite. Aucun score de précision sur 10 n'est revendiqué.

Pour tester le chat, démarrer Ollama et précharger le modèle :

```powershell
ollama run mistral:7b-instruct "Réponds uniquement par OK."
```

Le dépôt local est relié au remote `origin` ; pousser la branche `main` après validation. Le `.gitignore` exclut volontairement l’environnement Python et les données générées ou sources ; un clone Git seul ne contient donc pas le corpus nécessaire pour exécuter l’application. Les droits des sources doivent être vérifiés avant toute publication.
