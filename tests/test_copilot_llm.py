from backend.routers import copilot as copilot_router


def test_copilot_has_dynamic_llm_routing_helpers():
    assert hasattr(copilot_router, "build_copilot_system_prompt")
    assert hasattr(copilot_router, "build_db_toolkit")
    assert callable(copilot_router.build_copilot_system_prompt)
    assert callable(copilot_router.build_db_toolkit)


def test_copilot_system_prompt_mentions_real_data_and_tool_use():
    prompt = copilot_router.build_copilot_system_prompt()
    assert "SupplySense" in prompt
    assert "tool" in prompt.lower()
    assert "PostgreSQL" in prompt
    assert "never invent" in prompt.lower()
