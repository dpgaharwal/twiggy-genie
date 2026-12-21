from app.agent.genie import trim_contents


def turn_user(text):
    return {"role": "user", "parts": [{"text": text}]}


def call(name):
    return {"role": "model", "parts": [{"functionCall": {"name": name, "args": {}}}]}


def result(name):
    return {"role": "user", "parts": [{"functionResponse": {"name": name, "response": {}}}]}


def model_text(text):
    return {"role": "model", "parts": [{"text": text}]}


def test_trim_never_starts_on_a_tool_result():
    contents = [turn_user("first"), call("search_restaurants"), result("search_restaurants")]
    trimmed = trim_contents(contents, keep=2)
    assert trimmed == [] or "text" in trimmed[0]["parts"][0]


def test_trim_keeps_a_whole_exchange():
    contents = [
        turn_user("order something spicy"),
        call("search_restaurants"),
        result("search_restaurants"),
        call("get_menu"),
        result("get_menu"),
        model_text("Try the dosa, shall I add it?"),
    ]
    trimmed = trim_contents(contents, keep=24)
    assert trimmed[0] == turn_user("order something spicy")
    assert len(trimmed) == len(contents)


def test_trim_drops_history_when_only_tools_remain():
    contents = [call("preview_order"), result("preview_order")]
    assert trim_contents(contents, keep=2) == []
