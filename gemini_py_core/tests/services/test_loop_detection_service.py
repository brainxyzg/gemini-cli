import pytest
from gemini_py_core.services.loop_detection_service import LoopDetectionService, TOOL_CALL_LOOP_THRESHOLD

class MockConfig:
    pass

@pytest.fixture
def loop_service():
    return LoopDetectionService(config=MockConfig())

def test_tool_call_loop_detection(loop_service):
    # Arrange
    tool_call = {
        "type": "tool_call_request",
        "value": {
            "name": "test_tool",
            "args": {"arg1": "value1"}
        }
    }

    # Act & Assert
    # Call it N-1 times, should not detect a loop
    for _ in range(TOOL_CALL_LOOP_THRESHOLD - 1):
        assert loop_service.add_and_check(tool_call) == False

    # The Nth call should detect a loop
    assert loop_service.add_and_check(tool_call) == True

    # It should stay in a looped state
    assert loop_service.add_and_check(tool_call) == True

def test_tool_call_loop_reset(loop_service):
    # Arrange
    tool_call_1 = {"type": "tool_call_request", "value": {"name": "tool_a"}}
    tool_call_2 = {"type": "tool_call_request", "value": {"name": "tool_b"}}

    # Act & Assert
    loop_service.add_and_check(tool_call_1)
    loop_service.add_and_check(tool_call_1)

    # Different tool call should reset the counter
    assert loop_service.add_and_check(tool_call_2) == False
    assert loop_service.tool_call_repetition_count == 1

    # Resetting should also clear the state
    loop_service.add_and_check(tool_call_1)
    loop_service.add_and_check(tool_call_1)
    loop_service.reset("new_prompt")
    assert loop_service.tool_call_repetition_count == 0
    assert loop_service.last_tool_call_key is None
    assert loop_service.add_and_check(tool_call_1) == False
