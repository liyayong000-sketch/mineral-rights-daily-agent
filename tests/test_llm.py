from mineral_rights_agent.agent.llm import _normalize_markdown


def test_normalize_markdown_removes_llm_preamble():
    content = "好的，这是简报：\n\n# 矿权日报：Pilbara 锂矿\n\n- 正文"

    assert _normalize_markdown(content) == "# 矿权日报：Pilbara 锂矿\n\n- 正文"


def test_normalize_markdown_keeps_clean_markdown():
    content = "# 矿权日报：Pilbara 锂矿\n\n- 正文"

    assert _normalize_markdown(content) == content
