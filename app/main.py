from __future__ import annotations

from pathlib import Path

import streamlit as st

from analyzer import StyleAnalyzer
from loader import load_authors


BASE_DIR = Path(__file__).resolve().parent.parent
AUTHORS_DIR = BASE_DIR / "data" / "authors"
MIN_INPUT_CHARS = 500
TOP_N = 3


@st.cache_resource
def build_analyzer() -> StyleAnalyzer:
    authors = load_authors(AUTHORS_DIR)
    analyzer = StyleAnalyzer(authors)
    analyzer.fit()
    return analyzer


def main() -> None:
    st.set_page_config(page_title="文体類似分析", page_icon="📚", layout="centered")
    st.title("文体類似分析 (ローカルMVP)")
    st.caption("日本語文体の類似作家を上位3件で表示します。データはローカルのみで利用されます。")

    try:
        analyzer = build_analyzer()
    except Exception as exc:
        st.error(f"初期化に失敗しました: {exc}")
        st.stop()

    input_text = st.text_area(
        "分析したい文章を入力してください",
        height=240,
        placeholder="500文字以上の日本語文章を入力",
    )

    char_count = len(input_text.strip())
    st.write(f"文字数: {char_count}")

    if st.button("文体を分析する", type="primary"):
        if char_count < MIN_INPUT_CHARS:
            st.warning(f"入力は{MIN_INPUT_CHARS}文字以上にしてください。")
            st.stop()

        results = analyzer.predict_top_n(input_text, top_n=TOP_N)
        st.subheader("類似作家 Top 3")
        for rank, result in enumerate(results, start=1):
            st.markdown(
                f"{rank}. **{result.display_name}**  "
                f"(類似度: {result.score:.3f})"
            )

        st.subheader("入力文の参考指標")
        st.write(f"- 平均文長: {results[0].avg_sentence_length:.1f}")
        st.write(f"- 句読点比率: {results[0].punctuation_ratio:.3f}")


if __name__ == "__main__":
    main()
