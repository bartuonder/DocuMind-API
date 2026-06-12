def test_query_returns_answer_with_sources(client):
    response = client.post("/query", json={"question": "What is DocuMind?", "top_k": 3})
    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "test answer"
    assert body["cached"] is False
    assert len(body["sources"]) == 1


def test_query_second_call_hits_cache(client):
    payload = {"question": "What is DocuMind?", "top_k": 3}
    first = client.post("/query", json=payload)
    second = client.post("/query", json=payload)
    assert first.json()["cached"] is False
    assert second.json()["cached"] is True


def test_query_validates_question_length(client):
    response = client.post("/query", json={"question": "a", "top_k": 3})
    assert response.status_code == 422


def test_query_validates_top_k_bounds(client):
    response = client.post("/query", json={"question": "valid question", "top_k": 100})
    assert response.status_code == 422
