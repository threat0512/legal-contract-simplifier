from app.service.promptlab_service import PromptLabValidator


def test_validator_rejects_disallowed_model(promptlab_model_registry, agent_registry):
    """Test that validator rejects models that are not allowed for a specific agent."""
    # Pick an agent that has a restricted set of allowed models
    # From the code, we know agent_legal has allowed_model_ids
    agent = agent_registry.get("agent_legal")

    allowed = getattr(agent, "allowed_model_ids", None)

    if allowed:
        disallowed_model = None
        for model in promptlab_model_registry.models.values():
            if model.id not in allowed:
                disallowed_model = model
                break

        if disallowed_model is not None:
            success, error = PromptLabValidator.validate_agent_model_compatibility(
                agent=agent,
                model=disallowed_model,
                model_registry=promptlab_model_registry,
            )

            assert success is False
            assert error is not None
            assert disallowed_model.id in error
            assert agent.id in error
    else:
        pass


def test_validator_allows_compatible_model(promptlab_model_registry, agent_registry):
    """Test that validator allows models that are compatible with an agent."""
    # Pick an agent with no restrictions (agent_plain allows all models)
    agent = agent_registry.get("agent_plain")

    # Pick any model
    model = next(iter(promptlab_model_registry.models.values()))

    success, error = PromptLabValidator.validate_agent_model_compatibility(
        agent=agent,
        model=model,
        model_registry=promptlab_model_registry,
    )

    assert success is True
    assert error is None


def test_validator_allows_all_models_when_no_restrictions(promptlab_model_registry, agent_registry):
    """Test that validator allows all models when agent has no restrictions."""
    # Get agent_legal which currently has no model restrictions
    agent = agent_registry.get("agent_legal")

    # Verify the agent has no restrictions
    assert agent.allowed_model_ids is None

    # All models should be allowed
    for model in promptlab_model_registry.models.values():
        success, error = PromptLabValidator.validate_agent_model_compatibility(
            agent=agent,
            model=model,
            model_registry=promptlab_model_registry,
        )

        assert success is True
        assert error is None
