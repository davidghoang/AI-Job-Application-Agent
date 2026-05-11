from app.llm_writer import extract_json_from_text


def test_extract_json_from_clean_json():
    result = extract_json_from_text('{"bullets": ["A", "B"]}')
    assert result["bullets"] == ["A", "B"]


def test_extract_json_from_text_with_prefix():
    raw = """
    Here are the answers:

    {
      "answers": [
        {
          "question": "Why this role?",
          "draft_answer": "Because it fits my experience."
        }
      ]
    }
    """

    result = extract_json_from_text(raw)

    assert "answers" in result
    assert result["answers"][0]["question"] == "Why this role?"