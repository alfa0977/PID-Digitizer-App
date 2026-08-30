"""Unit tests for analyzer module."""
import pytest
import json
from analyzer import extract_json_from_response


class TestExtractJsonFromResponse:
    """Test cases for the extract_json_from_response function."""

    def test_extract_json_from_response_with_markdown(self):
        """Test extraction from markdown-formatted JSON."""
        text = '''Here's the JSON:
        ```json
        {"key": "value", "number": 42}
        ```'''
        result = extract_json_from_response(text)
        assert result == {"key": "value", "number": 42}

    def test_extract_json_from_response_plain(self):
        """Test extraction from plain JSON string."""
        text = '{"key": "value", "number": 42}'
        result = extract_json_from_response(text)
        assert result == {"key": "value", "number": 42}

    def test_extract_json_from_response_invalid(self):
        """Test handling of invalid JSON."""
        text = 'not json at all'
        result = extract_json_from_response(text)
        assert result is None

    def test_extract_json_from_response_empty(self):
        """Test handling of empty string."""
        text = ''
        result = extract_json_from_response(text)
        assert result is None

    def test_extract_json_from_response_nested(self):
        """Test extraction with nested JSON objects."""
        text = '''```json
        {
            "metadata": {"title": "Test"},
            "equipment": [
                {"tag": "P-101", "type": "Pump"}
            ]
        }
        ```'''
        result = extract_json_from_response(text)
        assert result is not None
        assert "metadata" in result
        assert "equipment" in result
        assert len(result["equipment"]) == 1

    def test_extract_json_from_response_with_text_before(self):
        """Test extraction when JSON is preceded by text."""
        text = '''Some explanatory text here...
        And more text...
        {"result": "success"}'''
        result = extract_json_from_response(text)
        assert result == {"result": "success"}

    def test_extract_json_from_response_malformed(self):
        """Test handling of malformed JSON."""
        text = '{"key": "value",}'  # trailing comma
        result = extract_json_from_response(text)
        assert result is None

    def test_extract_json_from_response_array(self):
        """Test extraction of JSON array (should return None as we expect object)."""
        text = '[{"item": 1}, {"item": 2}]'
        result = extract_json_from_response(text)
        # Function looks for {...} pattern, so array at start returns None
        assert result is None

    def test_extract_json_from_response_complex_pid_data(self):
        """Test extraction with realistic P&ID data structure."""
        pid_data = {
            "metadata": {
                "drawing_title": "Process Flow Diagram",
                "drawing_number": "PFD-001",
                "revision": "A"
            },
            "equipment": [
                {
                    "tag": "P-101",
                    "type": "Centrifugal Pump",
                    "bounding_box": [100, 200, 150, 250],
                    "label": "P-101"
                }
            ],
            "instrumentation": [
                {
                    "tag": "PI-101",
                    "type": "Pressure Indicator",
                    "measured_variable": "pressure",
                    "bounding_box": [300, 400, 350, 450],
                    "label": "PI-101"
                }
            ]
        }
        text = f"```json\n{json.dumps(pid_data, indent=2)}\n```"
        result = extract_json_from_response(text)
        assert result == pid_data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
