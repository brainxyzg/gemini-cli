import re
from typing import Dict

def count_occurrences(text: str, sub: str) -> int:
    """Counts non-overlapping occurrences of a substring."""
    if not sub:
        return 0
    return text.count(sub)

def unescape_string_for_gemini_bug(input_string: str) -> str:
    """
    Unescapes a string that might have been overly escaped by an LLM.
    Python's equivalent of the TS regex replacement.
    """
    def replace_func(match):
        captured_char = match.group(1)
        if captured_char == 'n': return '\n'
        if captured_char == 't': return '\t'
        if captured_char == 'r': return '\r'
        if captured_char == "'": return "'"
        if captured_char == '"': return '"'
        if captured_char == '`': return '`'
        if captured_char == '\\': return '\\'
        if captured_char == '\n': return '\n'
        return match.group(0) # Should not happen

    # This regex looks for a literal backslash `\\` followed by one of the
    # characters in the capturing group.
    return re.sub(r'\\(\\|n|t|r|\'|"|`|\n)', replace_func, input_string)

# The more complex, AI-dependent functions like ensure_correct_edit will be added here later.

# Define the expected JSON schema for the LLM response for old_string correction
OLD_STRING_CORRECTION_SCHEMA = {
  "type": "object",
  "properties": {
    "corrected_target_snippet": {
      "type": "string",
      "description": "The corrected version of the target snippet that exactly and uniquely matches a segment within the provided file content.",
    },
  },
  "required": ["corrected_target_snippet"],
}

async def correct_old_string_mismatch(
    gemini_client: "GeminiClient", # Use string hint to avoid circular import
    file_content: str,
    problematic_snippet: str,
) -> str:
    prompt = f"""
Context: A process needs to find an exact literal, unique match for a specific text snippet within a file's content. The provided snippet failed to match exactly. This is most likely because it has been overly escaped.

Task: Analyze the provided file content and the problematic target snippet. Identify the segment in the file content that the snippet was *most likely* intended to match. Output the *exact*, literal text of that segment from the file content. Focus *only* on removing extra escape characters and correcting formatting, whitespace, or minor differences to achieve a PERFECT literal match. The output must be the exact literal text as it appears in the file.

Problematic target snippet:
```
{problematic_snippet}
```

File Content:
```
{file_content}
```

Return ONLY the corrected target snippet in the specified JSON format with the key 'corrected_target_snippet'. If no clear, unique match can be found, return an empty string for 'corrected_target_snippet'.
""".strip()

    contents = [{"role": "user", "parts": [{"text": prompt}]}]

    try:
        result = await gemini_client.generate_json(
            contents,
            OLD_STRING_CORRECTION_SCHEMA
        )
        corrected = result.get("corrected_target_snippet")
        if isinstance(corrected, str) and corrected:
            return corrected
        return problematic_snippet
    except Exception:
        # If LLM fails, fall back to the original snippet
        return problematic_snippet

# Define the expected JSON schema for the new_string correction LLM response
NEW_STRING_CORRECTION_SCHEMA = {
    "type": "object",
    "properties": {
        "corrected_new_string": {
            "type": "string",
            "description": "The original_new_string adjusted to be a suitable replacement for the corrected_old_string, while maintaining the original intent of the change.",
        },
    },
    "required": ["corrected_new_string"],
}

async def correct_new_string(
    gemini_client: "GeminiClient",
    original_old_string: str,
    corrected_old_string: str,
    original_new_string: str,
) -> str:
    if original_old_string == corrected_old_string:
        return original_new_string

    prompt = f"""
Context: A text replacement operation was planned. The original text to be replaced (original_old_string) was slightly different from the actual text in the file (corrected_old_string). The original_old_string has now been corrected to match the file content.
We now need to adjust the replacement text (original_new_string) so that it makes sense as a replacement for the corrected_old_string, while preserving the original intent of the change.

original_old_string (what was initially intended to be found):
```
{original_old_string}
```

corrected_old_string (what was actually found in the file and will be replaced):
```
{corrected_old_string}
```

original_new_string (what was intended to replace original_old_string):
```
{original_new_string}
```

Task: Based on the differences between original_old_string and corrected_old_string, and the content of original_new_string, generate a corrected_new_string. This corrected_new_string should be what original_new_string would have been if it was designed to replace corrected_old_string directly, while maintaining the spirit of the original transformation.

Return ONLY the corrected string in the specified JSON format with the key 'corrected_new_string'. If no adjustment is deemed necessary or possible, return the original_new_string.
    """.strip()

    contents = [{"role": "user", "parts": [{"text": prompt}]}]

    try:
        result = await gemini_client.generate_json(
            contents,
            NEW_STRING_CORRECTION_SCHEMA
        )
        corrected = result.get("corrected_new_string")
        if isinstance(corrected, str) and corrected:
            return corrected
        return original_new_string
    except Exception:
        return original_new_string

# Schema for string escaping correction
CORRECT_STRING_ESCAPING_SCHEMA = {
    "type": "object",
    "properties": {
        "corrected_string_escaping": {
            "type": "string",
            "description": "The string with corrected escaping, ensuring it is valid.",
        },
    },
    "required": ["corrected_string_escaping"],
}

async def ensure_correct_file_content(
    content: str,
    gemini_client: "GeminiClient",
) -> str:
    """
    Uses an LLM to correct potentially problematic escaping in new file content.
    """
    # Simplified check: if it contains `\\`, assume it might be problematic
    if "\\\\" not in content:
        return content

    prompt = f"""
Context: An LLM has just generated the following file content. The text might have been improperly escaped (e.g. too many backslashes for newlines like \\n instead of \n, or for quotes like \\"Hello\\" instead of "Hello").

potentially_problematic_content:
```
{content}
```

Task: Analyze the content. If it's syntactically invalid or contains incorrect escaping, correct it. The goal is to ensure the text is a valid file content. For example, if the content is "bar\\nbaz", the corrected content should be "bar\nbaz".

Return ONLY the corrected content in the specified JSON format with the key 'corrected_string_escaping'. If no correction is needed, return the original content.
    """.strip()

    contents = [{"role": "user", "parts": [{"text": prompt}]}]

    try:
        result = await gemini_client.generate_json(
            contents,
            CORRECT_STRING_ESCAPING_SCHEMA
        )
        corrected = result.get("corrected_string_escaping")
        if isinstance(corrected, str) and corrected:
            return corrected
        return content
    except Exception:
        return content

async def ensure_correct_edit(
    file_path: str,
    current_content: str,
    original_params: Dict,
    gemini_client: "GeminiClient",
) -> Dict:
    """
    Attempts to correct edit parameters if the original old_string is not found.
    This is a port of the logic from the TypeScript version.
    """
    # Caching is omitted for this simplified port.

    final_new_string = original_params["new_string"]
    final_old_string = original_params["old_string"]
    expected_replacements = original_params.get("expected_replacements", 1)

    occurrences = count_occurrences(current_content, final_old_string)

    if occurrences == expected_replacements:
        # It worked on the first try.
        pass
    elif occurrences == 0:
        # Try unescaping first
        unescaped_old = unescape_string_for_gemini_bug(final_old_string)
        unescaped_occurrences = count_occurrences(current_content, unescaped_old)

        if unescaped_occurrences == expected_replacements:
            final_old_string = unescaped_old
        else:
            # Try LLM correction as a last resort
            llm_corrected_old = await correct_old_string_mismatch(
                gemini_client, current_content, unescaped_old
            )
            llm_occurrences = count_occurrences(current_content, llm_corrected_old)

            if llm_occurrences == expected_replacements:
                final_old_string = llm_corrected_old
                # If old string was corrected by LLM, we may need to correct new_string too
                final_new_string = await correct_new_string(
                    gemini_client,
                    original_params["old_string"],
                    final_old_string,
                    original_params["new_string"],
                )

    # If occurrences is still not what we expect, the edit will fail later,
    # which is the desired behavior.

    # Recalculate final occurrences with the potentially corrected string
    final_occurrences = count_occurrences(current_content, final_old_string)

    return {
        "params": {
            "file_path": original_params["file_path"],
            "old_string": final_old_string,
            "new_string": final_new_string,
        },
        "occurrences": final_occurrences,
    }
