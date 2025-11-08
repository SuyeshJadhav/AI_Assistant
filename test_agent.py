import unittest
from agent import extract_json_from_string

import json

class TestAgent(unittest.TestCase):
    def test_extract_json_with_apostrophe(self):
        # This string simulates an LLM output with single quotes and an apostrophe.
        # The current regex-based cleaning will fail on this.
        problematic_string = "{'thought': 'I'll call a tool'}"

        # The expected output is a valid JSON string with double quotes.
        expected_json = '{"thought": "I\'ll call a tool"}'

        extracted_json = extract_json_from_string(problematic_string)

        # We parse and then dump to normalize the formatting for comparison.
        self.assertEqual(json.dumps(json.loads(extracted_json)), expected_json)

if __name__ == '__main__':
    unittest.main()
