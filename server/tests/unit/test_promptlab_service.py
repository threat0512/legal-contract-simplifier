def test_evaluate_single_sentence_with_custom_prompt(
    promptlab_service, fake_ollama_client, promptlab_model_registry, agent_registry
):
    """Test that evaluate_single_sentence works with a custom prompt."""
    # Pick any model and any agent from your registries
    model = next(iter(promptlab_model_registry.models.values()))
    agent = next(iter(agent_registry.agents.values()))

    sentence = "The supplier may, at its discretion, terminate this agreement."
    custom_prompt = "Check if this sentence is ambiguous and explain in simple English."

    result = promptlab_service.evaluate_single_sentence(
        agent=agent,
        model=model,
        sentence=sentence,
        contract_name=None,
        custom_prompt=custom_prompt,
    )

    assert result == "This is a test analysis."

    assert len(fake_ollama_client.calls) == 1

    call = fake_ollama_client.calls[0]
    assert call["model"] == model.id
    assert call["temperature"] == 0.7
    assert call["max_tokens"] == 1024

    messages = call["messages"]
    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"

    assert custom_prompt in messages[1]["content"]
    assert sentence in messages[1]["content"]


def test_evaluate_single_sentence_includes_contract_name(
    promptlab_service, fake_ollama_client, promptlab_model_registry, agent_registry
):
    """Test that contract name is included in the prompt when provided."""

    model = next(iter(promptlab_model_registry.models.values()))
    agent = next(iter(agent_registry.agents.values()))

    sentence = "The payment will be made within a reasonable time."
    contract_name = "Master Services Agreement"
    custom_prompt = "Decide if this sentence is ambiguous and explain why."

    _ = promptlab_service.evaluate_single_sentence(
        agent=agent,
        model=model,
        sentence=sentence,
        contract_name=contract_name,
        custom_prompt=custom_prompt,
    )

    call = fake_ollama_client.calls[0]
    user_message = call["messages"][1]["content"]

    assert contract_name in user_message
    assert sentence in user_message
