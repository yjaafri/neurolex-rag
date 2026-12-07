from pathlib import Path

import plotly.express as px
import streamlit as st

from analysis import analyze_corpus


ROOT = Path(__file__).resolve().parents[1]

st.set_page_config(page_title="Analyse du corpus — NeuroLex", page_icon="📊", layout="wide")
st.title("Analyse du corpus")
st.caption(
    "Vue descriptive des documents et des passages indexés. "
    "Les graphiques sont calculés localement à partir des fichiers du projet."
)

if st.button("Actualiser les données"):
    st.cache_data.clear()
    st.rerun()


@st.cache_data(show_spinner=False)
def load_analysis():
    return analyze_corpus(
        ROOT / "data" / "clean",
        ROOT / "data" / "chunks.json",
    )


try:
    documents, chunks, keywords = load_analysis()
except (OSError, ValueError) as exc:
    st.error(f"Impossible de charger les données d’analyse : {exc}")
    st.stop()

format_counts = (
    documents.groupby("format", as_index=False)
    .size()
    .rename(columns={"size": "documents"})
    .sort_values("documents", ascending=False)
)
chunk_lengths = chunks["texte_caracteres"]
source_chunk_counts = (
    chunks.groupby("source_id", as_index=False)
    .size()
    .rename(columns={"size": "nombre_passages"})
)
document_table = documents.merge(source_chunk_counts, on="source_id", how="left")
document_table["nombre_passages"] = document_table["nombre_passages"].fillna(0).astype(int)
document_table = document_table.sort_values("texte_caracteres", ascending=False)

metric_columns = st.columns(4)
metric_columns[0].metric("Documents", f"{len(documents):,}".replace(",", " "))
metric_columns[1].metric("Passages indexés", f"{len(chunks):,}".replace(",", " "))
metric_columns[2].metric(
    "Formats",
    str(documents["format"].nunique()),
    help=", ".join(format_counts["format"].tolist()),
)
metric_columns[3].metric(
    "Taille médiane d’un passage",
    f"{int(chunk_lengths.median())} caractères",
    help=f"Minimum : {int(chunk_lengths.min())} ; maximum : {int(chunk_lengths.max())}.",
)

left, right = st.columns(2)
with left:
    st.subheader("Répartition des documents par format")
    format_figure = px.pie(
        format_counts,
        names="format",
        values="documents",
        hole=0.45,
        color_discrete_sequence=["#009d97", "#173760", "#f5b942", "#8db7d6"],
        labels={"format": "Format", "documents": "Documents"},
    )
    format_figure.update_traces(
        textposition="inside",
        textinfo="label+percent",
        hovertemplate="%{label}<br>%{value} document(s)<br>%{percent}<extra></extra>",
    )
    format_figure.update_layout(showlegend=True, margin=dict(t=20, b=20, l=20, r=20))
    st.plotly_chart(format_figure, use_container_width=True)

with right:
    st.subheader("Fréquence des mots-clés du thème")
    visible_keywords = keywords[keywords["occurrences"] > 0].head(15).sort_values(
        "occurrences", ascending=True
    )
    keyword_figure = px.bar(
        visible_keywords,
        x="occurrences",
        y="mot_cle",
        orientation="h",
        labels={"occurrences": "Occurrences dans le corpus", "mot_cle": "Mot-clé"},
        color_discrete_sequence=["#009d97"],
    )
    keyword_figure.update_layout(
        yaxis_title=None,
        xaxis_title="Nombre d’occurrences",
        margin=dict(t=20, b=20, l=20, r=20),
    )
    st.plotly_chart(keyword_figure, use_container_width=True)
    st.caption(
        "Comptage de mots-clés thématiques prédéfinis, avec variantes singulier/pluriel "
        "et accents normalisés ; il s’agit d’occurrences, pas d’une analyse juridique."
    )

st.subheader("Distribution de la taille des passages")
histogram = px.histogram(
    chunks,
    x="texte_caracteres",
    nbins=30,
    labels={"texte_caracteres": "Caractères par passage", "count": "Nombre de passages"},
    color_discrete_sequence=["#173760"],
)
histogram.add_vline(
    x=450,
    line_dash="dash",
    line_color="#e6a51a",
    annotation_text="Cible : 450 caractères",
    annotation_position="top",
)
histogram.update_traces(
    hovertemplate=(
        "Taille : %{x} caractères<br>Passages dans la tranche : %{y}"
        "<extra></extra>"
    )
)
histogram.update_layout(
    xaxis_title="Longueur du passage (caractères)",
    yaxis_title="Nombre de passages",
    bargap=0.08,
    margin=dict(t=40, b=30, l=30, r=20),
)
st.plotly_chart(histogram, use_container_width=True)
st.caption(
    "La ligne pointillée indique la taille cible du découpage ; le chevauchement "
    "peut rendre certains passages plus longs que cette cible."
)

with st.expander("Détail des documents"):
    st.dataframe(
        document_table[
            [
                "source_id",
                "titre",
                "format",
                "texte_caracteres",
                "mots",
                "nombre_passages",
            ]
        ],
        hide_index=True,
        use_container_width=True,
        column_config={
            "source_id": "ID",
            "titre": "Titre",
            "format": "Format",
            "texte_caracteres": st.column_config.NumberColumn("Caractères", format="%d"),
            "mots": st.column_config.NumberColumn("Mots", format="%d"),
            "nombre_passages": st.column_config.NumberColumn("Passages", format="%d"),
        },
    )
