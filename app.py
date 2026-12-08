import requests
import streamlit as st


API_URL = "http://127.0.0.1:8000/chat"

st.set_page_config(page_title="NeuroLex RAG", page_icon="📚")
st.title("NeuroLex — RGPD et IA")
st.caption("Pose une question sur les données personnelles utilisées pour entraîner l'IA.")

with st.sidebar:
    st.header("Recherche")
    k = st.number_input("Passages à consulter (K)", min_value=1, max_value=10, value=10)
    if st.button("Effacer la conversation"):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []


def display_sources(sources: list[dict[str, object]]) -> None:
    if not sources:
        return
    with st.expander(f"Sources ({len(sources)})"):
        for index, source in enumerate(sources, start=1):
            title = source["titre"]
            score = source["score"]
            source_caption = f"{source['source_id']} · {source['source']}"
            if isinstance(score, (int, float)):
                source_caption += f" · score {float(score):.3f}"
            else:
                source_caption += " · extrait de référence"
            with st.container(border=True):
                st.markdown(f"**[{index}] {title}**")
                st.caption(source_caption)
                st.write(source["texte"])
                st.link_button("Ouvrir la source", source["url"])


for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant":
            if message.get("mode") == "reference":
                st.caption("Réponse de référence — synthèse documentaire à vérifier.")
            display_sources(message["sources"])

question = st.chat_input("Écris ta question…")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Recherche dans le corpus et préparation de la réponse…"):
            try:
                response = requests.post(
                    API_URL,
                    json={"question": question, "k": int(k)},
                    timeout=330,
                )
                response.raise_for_status()
            except requests.exceptions.Timeout:
                st.error("L'API n'a pas répondu en 330 secondes.")
            except requests.exceptions.ConnectionError:
                st.error(
                    "Impossible de joindre l'API. Vérifie que FastAPI tourne "
                    "sur 127.0.0.1:8000."
                )
            except requests.exceptions.HTTPError as exc:
                status_code = exc.response.status_code if exc.response else "inconnu"
                st.error(f"L'API a retourné une erreur HTTP {status_code}.")
            except requests.exceptions.JSONDecodeError:
                st.error("L'API a retourné une réponse JSON invalide.")
            else:
                payload = response.json()
                answer = payload.get("reponse")
                sources = payload.get("sources")
                required_source_fields = {
                    "source_id",
                    "source",
                    "titre",
                    "url",
                    "score",
                    "texte",
                }
                if not isinstance(answer, str) or not isinstance(sources, list):
                    st.error("La réponse de l'API ne respecte pas le format attendu.")
                elif not all(
                    isinstance(source, dict)
                    and required_source_fields.issubset(source)
                    for source in sources
                ):
                    st.error("Les sources retournées par l'API sont incomplètes.")
                else:
                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": answer,
                            "sources": sources,
                            "mode": payload.get("mode"),
                        }
                    )
                    st.rerun()
