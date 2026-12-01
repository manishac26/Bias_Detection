from __future__ import annotations


def test_health_reports_model_and_database(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "BiasLens"
    assert data["database"] == "ok"
    assert data["model_available"] is True


def test_biases_are_available_with_sources(client):
    response = client.get("/api/biases")
    assert response.status_code == 200
    data = response.json()
    assert len(data["biases"]) == 8
    labels = {item["label"] for item in data["biases"]}
    assert "confirmation_bias" in labels
    assert "insufficient_context" in labels
    assert data["note"]


def test_model_status_has_labels_and_threshold(client):
    response = client.get("/api/model/status")
    assert response.status_code == 200
    data = response.json()
    assert data["available"] is True
    assert data["demonstration_mode"] is True
    assert len(data["labels"]) == 6
    assert "no_clear_bias" not in data["labels"]
    assert 0.0 < data["threshold"] < 1.0


def test_evaluation_is_real_and_labeled_synthetic(client):
    response = client.get("/api/evaluation")
    assert response.status_code == 200
    data = response.json()
    if not data["available"]:
        assert data["notice"]
        return
    assert data["synthetic"] is True
    assert data["macro"]["f1"] is not None
    assert data["per_class"]
    assert data["n_excluded_insufficient_context"] >= 1
    assert set(data["outcome_labels"]) == {"no_clear_bias", "insufficient_context"}
    assert data["outcome"]["f1"] is not None
    assert data["records_sha256"]
    assert any("synthetic" in warning.lower() for warning in data["warnings"])


def test_analyze_returns_explanations_and_exact_evidence_offsets(client):
    scenario = "Choosing a customer feedback tool."
    reasoning = (
        "I only looked at the reviews that praised the product because I already "
        "knew it was the right choice. The negative reviews must be from people "
        "who used it wrong."
    )
    response = client.post(
        "/api/analyze", json={"scenario": scenario, "reasoning": reasoning}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"]
    assert data["outcome"] in {"bias_detected", "no_clear_bias"}
    assert data["predictions"]
    assert data["disclaimer"]
    assert data["scores"]

    fields = {"scenario": scenario, "reasoning": reasoning}
    for prediction in data["predictions"]:
        assert prediction["explanation"]["summary"]
        assert prediction["explanation"]["recommendation"]
        if prediction["label"] in {"no_clear_bias", "insufficient_context"}:
            assert prediction["probability"] is None
            assert prediction["raw_score"] is None
        else:
            assert 0.0 <= prediction["probability"] <= 1.0
        for span in prediction["evidence"]:
            field_text = fields[span["field"]]
            assert field_text[span["start"] : span["end"]] == span["quote"]


def test_no_clear_outcome_has_no_fabricated_probability(client):
    response = client.post(
        "/api/analyze",
        json={
            "scenario": "Choosing a supplier.",
            "reasoning": (
                "We compared three suppliers on cost, reliability, support, and risk. "
                "We documented the assumptions, asked a colleague to review the "
                "comparison, and agreed to revisit the decision if new information arrived."
            ),
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "no_clear_bias"
    prediction = data["predictions"][0]
    assert prediction["label"] == "no_clear_bias"
    assert prediction["probability"] is None
    assert prediction["raw_score"] is None
    assert prediction["confidence"] is None
    assert any("not proof" in warning.lower() for warning in data["warnings"])


def test_short_input_abstains_instead_of_guessing(client):
    response = client.post(
        "/api/analyze", json={"scenario": "Approving.", "reasoning": "Yes."}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["outcome"] == "insufficient_context"
    assert data["labels"] == ["insufficient_context"]
    assert data["predictions"][0]["explanation"]["generated_by"] == "rule"
    assert data["predictions"][0]["probability"] is None
    assert data["predictions"][0]["raw_score"] is None


def test_empty_input_is_rejected(client):
    response = client.post("/api/analyze", json={"scenario": "", "reasoning": ""})
    assert response.status_code == 422


def test_history_round_trip_and_delete(client):
    response = client.post(
        "/api/analyze",
        json={
            "scenario": "History round trip.",
            "reasoning": (
                "We compared both options on the same criteria and documented the "
                "uncertainties before deciding."
            ),
        },
    )
    assert response.status_code == 200
    analysis_id = response.json()["id"]

    listing = client.get("/api/analyses", params={"page": 1, "page_size": 5})
    assert listing.status_code == 200
    payload = listing.json()
    assert payload["total"] >= 1
    assert any(item["id"] == analysis_id for item in payload["items"])

    detail = client.get(f"/api/analyses/{analysis_id}")
    assert detail.status_code == 200
    stored = detail.json()
    assert stored["id"] == analysis_id
    assert stored["scenario"] == "History round trip."
    assert stored["predictions"]

    deleted = client.delete(f"/api/analyses/{analysis_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/analyses/{analysis_id}").status_code == 404


def test_history_rejects_unknown_label(client):
    response = client.get("/api/analyses", params={"label": "not_a_label"})
    assert response.status_code == 400


def test_dataset_validation_accepts_valid_csv(client):
    csv_text = (
        "scenario,reasoning,labels\n"
        "Choosing a supplier.,We compared three suppliers on cost and risk.,confirmation_bias\n"
        "Setting a budget.,The first quote became the reference for every estimate.,anchoring_bias\n"
        "Planning a launch.,The last launch I remember failed so this one will too.,availability_heuristic\n"
        "Estimating returns.,I am certain the return will be 30 percent.,overconfidence_bias\n"
        "Hiring a candidate.,I prefer the candidate from my alumni network.,in_group_bias\n"
        "Reviewing a project.,We have already spent two million so we must continue.,sunk_cost_fallacy\n"
    )
    response = client.post(
        "/api/dataset/validate",
        files={"file": ("sample.csv", csv_text.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is True
    assert data["rows"] == 6
    assert data["upload_token"]
    assert len(data["upload_token"]) == 32
    assert data["split_counts"]


def test_dataset_validation_rejects_unknown_label(client):
    csv_text = "scenario,reasoning,labels\nX.,This is a test sentence with reasons.,made_up_bias\n"
    response = client.post(
        "/api/dataset/validate",
        files={"file": ("bad.csv", csv_text.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is False
    assert data["upload_token"] is None
    assert any("unknown label" in error["message"].lower() for error in data["errors"])


def test_dataset_validation_rejects_unsupported_type(client):
    response = client.post(
        "/api/dataset/validate",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is False
    assert any("unsupported file type" in error["message"].lower() for error in data["errors"])


def test_training_endpoint_rejects_missing_upload_token(client):
    response = client.post("/api/model/train", json={"source": "upload"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "rejected"
    assert "upload_token" in data["message"]


def test_training_endpoint_can_use_validated_upload(training_client):
    rows = ["scenario,reasoning,labels"]
    for index in range(10):
        rows.append(
            f"Confirmation scenario {index}.,"
            f"I only looked at evidence that supported my existing view number {index} "
            "and ignored the contrary report.,confirmation_bias"
        )
    for index in range(10):
        rows.append(
            f"Anchoring scenario {index}.,"
            f"The first estimate of {100 + index} became the reference and all later "
            "figures stayed close to it.,anchoring_bias"
        )
    csv_text = "\n".join(rows) + "\n"

    validation = training_client.post(
        "/api/dataset/validate",
        files={"file": ("training.csv", csv_text.encode("utf-8"), "text/csv")},
    )
    assert validation.status_code == 200
    validated = validation.json()
    assert validated["valid"] is True

    response = training_client.post(
        "/api/model/train",
        json={"source": "upload", "upload_token": validated["upload_token"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "trained"
    assert data["model_version"]
    assert "confirmation_bias" in data["labels"]
    status = training_client.get("/api/model/status")
    assert status.status_code == 200
    assert status.json()["available"] is True


def test_training_can_be_disabled(disabled_training_client):
    response = disabled_training_client.post(
        "/api/model/train", json={"source": "development"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "disabled"
