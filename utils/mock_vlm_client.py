"""
This module contains a mock VLM (Vision-Language Model) client.

MockVLMClient stands in for a real VLM API call. It performs no network
requests and returns a fixed, clearly-labeled placeholder summary so the
VLM observation pipeline can be exercised end-to-end before any real VLM
integration exists.
"""

class MockVLMClient:
    """A mock VLM client that returns a fixed, structured summary."""

    def summarize(self, image, text_observation, valid_actions):
        """Returns a fixed, mock visual summary.

        This does not call any external API and does not meaningfully inspect
        the content of its arguments. The summary is explicitly labeled as
        mock/uncertain and never recommends or names a specific action - the
        final action must still come from the agent's own action selection.

        Parameters:
            image (Optional[np.ndarray]):
                The rendered RGB frame, or None if unavailable.
            text_observation (str):
                The current text observation of the environment.
            valid_actions (List[str]):
                The string descriptions of currently valid actions.

        Returns:
            summary (str):
                A fixed, mock visual summary string.
        """
        image_status = "unavailable" if image is None else f"present (shape={getattr(image, 'shape', 'unknown')})"
        num_valid_actions = len(valid_actions) if valid_actions else 0
        text_obs_length = len(text_observation) if text_observation else 0
        return (
            "[MOCK VLM SUMMARY - PLACEHOLDER, UNCERTAIN, NOT VERIFIED]\n"
            f"Image status: {image_status}\n"
            f"Text observation length: {text_obs_length} characters\n"
            f"Number of valid actions: {num_valid_actions}\n"
            "This summary is a fixed placeholder and does not describe actual "
            "visual content. It does not recommend or identify any action.\n"
            "Suggested focus: treat this summary as auxiliary context only; "
            "prefer the text observation and valid actions when deciding.\n"
            "[/MOCK VLM SUMMARY]"
        )
